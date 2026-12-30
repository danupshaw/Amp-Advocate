"""Authenticated manager, stable enrollment, serialized commands and explicit confirmation."""
import asyncio
import copy
import hashlib
import json
import secrets
import time
from uuid import uuid4
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import callback
from .model import Capability, Invalid, PAGES, available_pages, same, text_value, migrate_page
from .entities import FAB, fingerprint, entity_ref, resolve_ref, hardware_volume_limit
from .device_profiles import classify, automatic_mappings
from .adapters import FabAdapter, EntityAdapter, TopicAdapter
from .mqtt_profile import validate_profile, ID
from .protocol import SPECS, BLOCKS
from .nav_host import defaults as nav_defaults, validate_navigation
from .players import inventory, presentation, action_plan, identity_tokens, is_group
from .artwork import artwork_sources, artwork_key

ADAPTERS={"denon":FabAdapter,"entity":EntityAdapter,"mqtt":TopicAdapter}
def defaults():
    return {"schema":1,"revision":0,"amplifiers":[],"theme":"auto","default":None,"navigation":nav_defaults()}
class Runtime:
    def __init__(self,hass,entry):
        self.hass=hass;self.entry=entry;self.config=defaults()
        self.store=Store(hass,1,"amp_advocate.config");self.adapters={};self.config_lock=asyncio.Lock()
        self.tokens={};self.listeners=set();self.fab_version=None;self.unsub=None;self.emit_handle=None
        self.operations={};self.media_busy=set();self.priority_off=set();self.snapshot_cache={};self.snapshot_faults={}
    async def start(self):
        self.config=await self.store.async_load() or defaults()
        if self.config.get("schema")!=1:raise Invalid("Unsupported stored configuration schema.")
        await self.load_version()
        # Preserve explicit (including legacy 65%) application limits; only fill absent defaults.
        changed=False
        for c in self.config["amplifiers"]:
            old=copy.deepcopy(c)
            c["default_page"]=migrate_page(c.get("default_page","Overview"))
            c.setdefault("volume_limit",self.initial_limit(c))
            for m in c.get("entities",[]):m["page"]=migrate_page(m["page"])
            for m in c.get("profile",{}).get("controls",[]):m["page"]=migrate_page(m["page"])
            if c["adapter"]=="entity" and not c.get("entities") and self.device(c):
                c["entities"]=automatic_mappings(self.device(c),self.device_entities(c))
            changed |= c!=old
        if changed:
            self.config["revision"]+=1
            await self.store.async_save(self.config)
        await self.rebuild()
        self.unsub=self.hass.bus.async_listen("state_changed",self.changed)
    async def load_version(self):
        try:
            from homeassistant.loader import async_get_integration
            i=await async_get_integration(self.hass,FAB)
            self.fab_version=str(i.version)
        except Exception:self.fab_version=None
    @callback
    def changed(self,event):
        # Reconcile confirmed context immediately; the adapter schedules bounded reads separately.
        eid=event.data.get("entity_id","")
        for a in self.adapters.values():
            if eid in getattr(a,"context_entities",()):
                try:a.observe_sound()
                except Exception:pass  # supervised worker retries; no I/O on bus callback
        if any(e.entity_id==eid for a in self.adapters.values() for e in [*a.targets.values(),*getattr(a,"feedback",{}).values()]) or (eid.startswith("media_player.") and any((e:=self.player_entity(c.get("paired_player"))) is not None and e.entity_id==eid for c in self.config["amplifiers"] if c.get("paired_player"))): self.emit()
    def emit(self):
        if self.emit_handle is None:
            self.emit_handle=asyncio.get_running_loop().call_later(.15,self.flush)
    def flush(self):
        self.emit_handle=None
        for fn in list(self.listeners):
            try:fn()
            except Exception:self.listeners.discard(fn)
    async def stop(self):
        if self.unsub:self.unsub();self.unsub=None
        for a in self.adapters.values():await a.stop()
        self.adapters={};self.listeners.clear();self.tokens.clear();self.operations.clear();self.snapshot_cache.clear();self.snapshot_faults.clear()
        if self.emit_handle:self.emit_handle.cancel();self.emit_handle=None
    async def rebuild(self):
        self.snapshot_cache.clear();self.snapshot_faults.clear()
        for a in self.adapters.values():await a.stop()
        self.adapters={}
        for c in self.config["amplifiers"]:
            a=ADAPTERS[c["adapter"]](self,c);self.adapters[c["id"]]=a;await a.start()
    def mqtt_loaded(self):
        return any(e.state==ConfigEntryState.LOADED for e in self.hass.config_entries.async_entries("mqtt"))
    def device(self,c):
        if not c.get("device_id"):return None
        d=dr.async_get(self.hass).async_get(c["device_id"])
        domain=FAB if c["adapter"]=="denon" else "mqtt"
        if d and not d.disabled_by and fingerprint(d,domain)==c.get("fingerprint"):return d
        # Identity never silently rebinds a reused ID or ambiguous device.
        return None
    def device_entities(self,c):
        d=self.device(c)
        if not d:return []
        domain=FAB if c["adapter"]=="denon" else "mqtt"
        return [e for e in er.async_entries_for_device(er.async_get(self.hass),d.id,include_disabled_entities=False) if e.platform==domain and not e.disabled_by]
    def device_has_entry(self,d,entry_id):
        # DeviceEntry.config_entries is deprecated on newer HA; use registry lookup.
        current=getattr(d,"config_entry_id",None)
        if current is not None:return current==entry_id
        registry=dr.async_get(self.hass)
        return any(row.id==d.id for row in dr.async_entries_for_config_entry(registry,entry_id))
    def fab_entry(self,c):
        d=self.device(c)
        if not d:return None
        e=self.hass.config_entries.async_get_entry(c.get("entry_id",""))
        return e if e and self.device_has_entry(d,e.entry_id) and e.domain==FAB and e.state==ConfigEntryState.LOADED else None
    def initial_limit(self,c):
        if c.get("adapter")=="mqtt":return 100
        for e in self.device_entities(c):
            if e.domain=="media_player" and (c.get("adapter")!="denon" or e.unique_id.endswith(("-Main","-MainZone"))):
                return hardware_volume_limit(self.hass.states.get(e.entity_id)) if hasattr(self.hass,"states") else 100
        return 100
    def discover(self,tier="confirmed",include_existing=False):
        if tier not in ("confirmed","potential","advanced"):raise Invalid("Invalid discovery filter.")
        enrolled={x.get("device_id") for x in self.config["amplifiers"]}
        out=[]
        registry=dr.async_get(self.hass)
        entities=er.async_get(self.hass)
        for domain,adapter in ((FAB,"denon"),("mqtt","entity")):
            config_entries=self.hass.config_entries.async_entries(domain)
            devices={d.id:d for entry in config_entries for d in dr.async_entries_for_config_entry(registry,entry.entry_id)}
            for d in devices.values():
                if d.disabled_by:continue
                fp=fingerprint(d,domain)
                if not fp:continue
                entries=[e for e in er.async_entries_for_device(entities,d.id,include_disabled_entities=False) if e.platform==domain and not e.disabled_by]
                if not entries:continue
                fab=[e for e in config_entries if self.device_has_entry(d,e.entry_id)]
                if adapter=="denon" and len(fab)!=1:continue
                level,reason,profile=classify(d,entries,adapter)
                if d.id in enrolled and not include_existing:continue
                if not include_existing and (tier=="confirmed" and level!="confirmed" or tier=="potential" and level=="advanced"):continue
                if include_existing and d.id not in enrolled and (tier=="confirmed" and level!="confirmed" or tier=="potential" and level=="advanced"):continue
                initial=next((hardware_volume_limit(self.hass.states.get(e.entity_id)) for e in entries if e.domain=="media_player" and (adapter!="denon" or e.unique_id.endswith(("-Main","-MainZone")))),100) if hasattr(self.hass,"states") else 100
                out.append({"device_id":d.id,"adapter":adapter,"name":d.name_by_user or d.name or "Unnamed device","manufacturer":d.manufacturer or "","model":d.model or "",
                            "entry_id":fab[0].entry_id if adapter=="denon" else None,"classification":level,"reason":reason,"profile_id":profile,"volume_limit":initial,"enrolled":d.id in enrolled,
                            "automatic_mappings":automatic_mappings(d,entries) if adapter=="entity" else [],
                            "entities":[{"ref":entity_ref(e),"label":e.name or e.original_name or e.entity_id,"domain":e.domain} for e in entries if e.domain in ("media_player","switch","number","select","sensor","binary_sensor","button","text")] if adapter=="entity" else []})
        return out
    def validate(self,p):
        if not isinstance(p,dict) or set(p)-{"schema","revision","amplifiers","theme","default","navigation"} or p.get("schema")!=1:raise Invalid("Invalid configuration schema.")
        if p.get("theme") not in ("auto","light","dark"):raise Invalid("Invalid appearance.")
        rows=p.get("amplifiers")
        if not isinstance(rows,list) or len(rows)>40:raise Invalid("Maximum 40 amplifier profiles.")
        candidates={(x["device_id"],x["adapter"]):x for x in self.discover("advanced",True)}
        prior={c["id"]:c for c in self.config["amplifiers"]}
        used_ids=set();used_devices=set();prefixes=[];clean=[]
        for c in rows:
            if not isinstance(c,dict) or set(c)-{"id","name","adapter","device_id","entry_id","fingerprint","entities","profile","hidden","default_page","volume_limit","advanced","icon","paired_player","media_appearance"}:raise Invalid("Invalid amplifier fields.")
            aid=c.get("id");adapter=c.get("adapter")
            if not isinstance(aid,str) or not ID.fullmatch(aid) or aid in used_ids or adapter not in ADAPTERS:raise Invalid("Invalid amplifier identity.")
            used_ids.add(aid)
            limit=c.get("volume_limit",100)
            if type(limit) not in (int,float) or not 0<=limit<=100:raise Invalid("Invalid maximum volume.")
            if migrate_page(c.get("default_page","Overview")) not in PAGES or type(c.get("hidden",False)) is not bool or type(c.get("advanced",False)) is not bool:raise Invalid("Invalid amplifier preference.")
            row={"id":aid,"adapter":adapter,"name":text_value(c.get("name"),80),"hidden":c.get("hidden",False),"default_page":migrate_page(c.get("default_page","Overview")),"volume_limit":limit,"advanced":c.get("advanced",False),"icon":text_value(c.get("icon","amplifier"),60)}
            if c.get("media_appearance","classic") not in ("classic","gradient","artwork","blur"):raise Invalid("Invalid media card appearance.")
            row["media_appearance"]=c.get("media_appearance","classic")
            if c.get("paired_player") is not None:
                ref=c["paired_player"]
                if not self.player_entity(ref) and not (aid in prior and prior[aid].get("paired_player")==ref):raise Invalid("Choose an available media player.")
                row["paired_player"]=ref
            if adapter=="mqtt":
                raw_profile=copy.deepcopy(c.get("profile"))
                if isinstance(raw_profile,dict):
                    for control in raw_profile.get("controls",[]):
                        if isinstance(control,dict):control["page"]=migrate_page(control.get("page"))
                profile=validate_profile(raw_profile);ns=profile["namespace"]
                if any(ns==x or ns.startswith(x+"/") or x.startswith(ns+"/") for x in prefixes):raise Invalid("Amplifier MQTT namespaces must not overlap.")
                prefixes.append(ns);row["profile"]=profile
            else:
                did=c.get("device_id");candidate=candidates.get((did,adapter))
                if did in used_devices:raise Invalid("Device already enrolled.")
                used_devices.add(did)
                d=dr.async_get(self.hass).async_get(did) if isinstance(did,str) else None
                fp=fingerprint(d,FAB if adapter=="denon" else "mqtt") if d else None
                previous=prior.get(aid)
                if previous and previous["adapter"]==adapter and previous.get("device_id")==did and previous.get("fingerprint")!=fp:
                    if not d:fp=previous.get("fingerprint")
                    else:raise Invalid("Device identity changed. Remove and explicitly re-enroll.")
                if not candidate and not (previous and previous.get("device_id")==did and previous.get("fingerprint")==fp):raise Invalid("Select a compatible discovered device.")
                row.update(device_id=did,fingerprint=fp,entry_id=candidate["entry_id"] if candidate else previous.get("entry_id"))
                if "volume_limit" not in c:row["volume_limit"]=self.initial_limit(row)
                if adapter=="entity":
                    entries=self.device_entities(row);mapping=c.get("entities",[])
                    generated=automatic_mappings(d,entries) if d else []
                    if not mapping and not previous: mapping=generated
                    known={json.dumps(m["ref"],sort_keys=True):m for m in generated}
                    if not isinstance(mapping,list) or len(mapping)>100:raise Invalid("Invalid entity mappings.")
                    refs=set();result=[]
                    for m in mapping:
                        if not isinstance(m,dict) or set(m)-{"ref","label","page","risk","consequence","semantic","state_ref"}:raise Invalid("Invalid entity mapping.")
                        ref=m.get("ref");e=resolve_ref(entries,ref)
                        if not e and not (previous and any(x["ref"]==ref for x in previous.get("entities",[]))):raise Invalid("Entity is not part of selected MQTT device.")
                        ident=json.dumps(ref,sort_keys=True)
                        if ident in refs:raise Invalid("Duplicate entity mapping.")
                        refs.add(ident)
                        if migrate_page(m.get("page")) not in PAGES or m.get("risk","sensitive") not in ("routine","sensitive"):raise Invalid("Invalid entity control.")
                        semantic=known.get(ident,{}).get("semantic","")
                        item={"ref":ref,"label":text_value(m.get("label")),"page":migrate_page(m["page"]),"risk":m.get("risk","sensitive"),"consequence":text_value(m.get("consequence","May change amplifier operation."),240),"semantic":semantic}
                        if semantic and known[ident]["risk"]=="sensitive":item["risk"]="sensitive"
                        # Optional separate feedback entity (same device, compatible state domain).
                        if m.get("state_ref") is not None:
                            if semantic in ("power","source"):raise Invalid("The recognized amplifier profile already defines physical state feedback.")
                            feedback=resolve_ref(entries,m["state_ref"])
                            if not feedback or feedback.domain not in ("sensor","binary_sensor","switch","select","number") or feedback==e:raise Invalid("Invalid same-device feedback mapping.")
                            item["state_ref"]=m["state_ref"]
                        result.append(item)
                    row["entities"]=result
            if row.get("paired_player"):
                ref=row["paired_player"]
                # Do not discard legacy or temporarily unavailable references.
                # A newly selected alternative must not be the amplifier itself.
                if not (aid in prior and prior[aid].get("paired_player")==ref) and self.is_own_player(row,ref):
                    raise Invalid("Choose a secondary player other than the amplifier itself.")
            clean.append(row)
        if p.get("default") is not None and p["default"] not in used_ids:raise Invalid("Default amplifier is not enrolled.")
        return {"schema":1,"revision":self.config["revision"]+1,"amplifiers":clean,"theme":p["theme"],"default":p.get("default"),"navigation":validate_navigation(p.get("navigation"))}
    async def save(self,p):
        async with self.config_lock:
            if p.get("revision")!=self.config["revision"]:raise Invalid("Settings changed elsewhere. Reload and try again.")
            if self.media_busy or self.priority_off or any(a.lock.locked() for a in self.adapters.values()):raise Invalid("Wait for pending commands before saving.")
            cfg=self.validate(p)
            previous=self.config
            self.config=cfg;self.tokens.clear()
            try:
                await self.rebuild()
                await self.store.async_save(cfg)
            except Exception:
                self.config=previous
                await self.rebuild()
                raise
            self.emit()
            return copy.deepcopy(self.config)
    def cap(self,a,key):
        c=next((x for x in a.caps() if x.id==key),None)
        if not c:raise Invalid("Capability is no longer available.")
        return c
    def adapter(self,aid):
        a=self.adapters.get(aid)
        if not a:raise Invalid("Amplifier is not enrolled.")
        return a
    def player_entity(self,ref):
        if not isinstance(ref,dict) or set(ref)!={"domain","platform","unique_id"} or ref.get("domain")!="media_player" or not all(isinstance(x,str) and 0<len(x)<=1000 for x in ref.values()):return None
        registry=er.async_get(self.hass)
        eid=registry.async_get_entity_id("media_player",ref["platform"],ref["unique_id"])
        e=registry.async_get(eid) if eid else None
        return e if e and not e.disabled_by and entity_ref(e)==ref else None
    def player_device(self,e):
        return dr.async_get(self.hass).async_get(e.device_id) if getattr(e,"device_id",None) else None
    def players(self):
        if not hasattr(self.hass,"states"):return []
        registry=er.async_get(self.hass)
        rows=registry.entities.values()
        return inventory(rows,dr.async_get(self.hass).async_get,self.hass.states.get)
    def integrated_entity(self,a,caps=None):
        # Adapter's exact Main-zone entity binding is the authoritative source.
        if caps is None:caps=a.caps()
        matches={e.entity_id:e for c in caps if c.zone=="Main" and c.semantic in ("power","volume","mute","source","sound")
                 and (e:=a.targets.get(c.id)) and e.domain=="media_player"}
        return next(iter(matches.values())) if len(matches)==1 else None
    def is_own_player(self,c,ref):
        e=self.player_entity(ref)
        own=self.device_entities(c)
        if not e:return False
        if any(entity_ref(x)==ref for x in own) or (getattr(e,"device_id",None) and e.device_id==c.get("device_id")):return True
        # Exact identity evidence may reveal another integration bound to the
        # same physical receiver; all alternate sources remain separately listed.
        d=self.player_device(e);state=self.hass.states.get(e.entity_id)
        tokens=identity_tokens(e,d,is_group(e,d,state.attributes if state else {}))
        for x in own:
            if x.domain!="media_player":continue
            device=self.player_device(x);state=self.hass.states.get(x.entity_id)
            if tokens & identity_tokens(x,device,is_group(x,device,state.attributes if state else {})):return True
        return False
    def integrated(self,a,caps):
        e=self.integrated_entity(a,caps)
        if not e:return None
        p=presentation(e,self.player_device(e),self.hass.states.get(e.entity_id))
        if p["artwork_sources"] or p["state"] not in ("playing","paused","buffering") or not p.get("title") or not p.get("artist"):return p
        if not e.device_id:return p
        matches=[]
        for alt in er.async_entries_for_device(er.async_get(self.hass),e.device_id,include_disabled_entities=False):
            if alt.entity_id==e.entity_id or alt.domain!="media_player" or alt.disabled_by:continue
            state=self.hass.states.get(alt.entity_id)
            if not state or state.state not in ("playing","paused","buffering"):continue
            attrs=state.attributes
            if attrs.get("media_title")!=p["title"] or attrs.get("media_artist")!=p["artist"]:continue
            if p.get("album") and attrs.get("media_album_name")!=p["album"]:continue
            sources=artwork_sources(attrs)
            if sources:matches.append((alt,attrs,sources))
        if len(matches)==1:
            alt,attrs,sources=matches[0];p.update(artwork=sources[0],artwork_sources=sources,artwork_key=artwork_key(alt.entity_id,attrs,sources))
        return p
    def paired(self,c):
        ref=c.get("paired_player")
        if not ref:return None
        e=self.player_entity(ref)
        if not e:return {"available":False,"ref":ref,"name":"Missing or disabled media player","state":"unavailable","caps":[]}
        # Avoid expensive registry enumeration on every snapshot. Direct same-device
        # references are checked here; alternate identities are rejected on new save.
        if self.is_own_player(c,ref):
            return {"ref":ref,"own":True,"name":"Amplifier itself","state":"unavailable","caps":[]}
        return presentation(e,self.player_device(e),self.hass.states.get(e.entity_id))
    def phase(self,aid,key,phase,**extra):
        row=self.operations.get(aid,{}).get(key)
        if row is not None:
            row.update(phase=phase,**extra);self.emit()
    def begin(self,aid,key,value):
        rows=self.operations.setdefault(aid,{})
        if len(rows)>150:
            for k in list(rows):
                if rows[k]["phase"] not in ("submitted","awaiting"):rows.pop(k)
        rows[key]={"phase":"submitted","requested":value,"started":time.time()}
        self.emit()
    def finish(self,aid,key,result):
        lower=result.lower()
        phase="unverified" if ("unconfirmed" in lower or "timeout" in lower or "unverified" in lower) else "dispatched" if ("one-shot" in lower or "dispatch" in lower) else "confirmed"
        self.phase(aid,key,phase,message=result,finished=time.time())
    async def playback(self,aid,action,context,value=None,target="secondary"):
        if target not in ("primary","secondary"):raise Invalid("Invalid player target.")
        a=self.adapter(aid);key="media:"+target+":"+action
        # Backward-compatible old client action forms, not arbitrary service names.
        action={"media_next_track":"next","media_previous_track":"previous"}.get(action,action)
        async with self.config_lock:
            if target=="primary":
                e=self.integrated_entity(a)
                if action in ("volume","mute","on","off"):raise Invalid("Use the amplifier control for power, mute and volume.")
            else:
                ref=a.config.get("paired_player")
                e=self.player_entity(ref)
                if e and self.is_own_player(a.config,ref):raise Invalid("Secondary player is the amplifier itself.")
            if not e:raise Invalid("Media player is no longer available.")
            p=presentation(e,self.player_device(e),self.hass.states.get(e.entity_id))
            if action=="play_pause":action="pause" if p["state"] in ("playing","buffering") else "play"
            key="media:"+target+":"+action
            if target=="secondary" and action=="volume":
                for other in self.adapters.values():
                    bound=self.integrated_entity(other)
                    if bound and bound.entity_id==e.entity_id:
                        p["maximum"]=min(p["maximum"],other.config.get("volume_limit",100))
            service,params,proof=action_plan(p,action,value)
            eid=e.entity_id;ref=entity_ref(e)
            if eid in self.media_busy:raise Invalid("Wait for this player's pending command.")
            if target=="primary" and a.lock.locked():raise Invalid("Wait for the amplifier's pending operation.")
            if not self.hass.services.has_service("media_player",service):raise Invalid("Playback action is unavailable.")
            self.media_busy.add(eid)
            self.begin(aid,key,value)
        try:
            before=self.hass.states.get(eid)
            if proof and proof(p):
                result="already reported — no command sent"
            else:
                live=self.player_entity(ref)
                if not live or live.entity_id!=eid:raise Invalid("Media player binding changed.")
                await asyncio.wait_for(self.hass.services.async_call("media_player",service,{"entity_id":eid,**params},blocking=True,context=context),15)
                if proof is None:result="sent — one-shot action, no independent readback"
                else:
                    self.phase(aid,key,"awaiting")
                    end=time.monotonic()+(30 if action in ("on","off") else 12)
                    result="unconfirmed — media player did not report requested state"
                    while time.monotonic()<end:
                        current=self.hass.states.get(eid)
                        if current and (before is None or current.last_updated>before.last_updated) and proof(presentation(e,self.player_device(e),current)):
                            result="reported by Home Assistant";break
                        await asyncio.sleep(.2)
            self.finish(aid,key,result)
            return {"verification":result}
        except TimeoutError:
            result="unconfirmed — media player service timed out";self.finish(aid,key,result);return {"verification":result}
        except Exception:
            self.phase(aid,key,"failed",message="Player command failed.",finished=time.time());raise
        finally:self.media_busy.discard(eid)
    def snapshot(self):
        amps=[]
        for aid,a in self.adapters.items():
            prior=self.snapshot_cache.get(aid,{})
            faults=self.snapshot_faults.setdefault(aid,{})
            def component(name,fn,fallback):
                try:
                    value=fn()
                    faults.pop(name,None)
                    return value
                except Exception as exc:
                    old=faults.get(name,{})
                    faults[name]={"operation":name,"error":type(exc).__name__,"timestamp":time.time(),"count":old.get("count",0)+1,"retry":"next snapshot"}
                    return prior.get(name,fallback)
            caps=component("caps",a.caps,[])
            d=component("device",lambda:self.device(a.config),None)
            # Each media player has independent error handling, never falls back to another player.
            integrated=component("integrated_player",lambda:self.integrated(a,caps),None)
            paired=component("paired_player",lambda:self.paired(a.config),None)
            pages=component("pages",lambda:[p for p in PAGES if p in set(available_pages(caps))|set(getattr(a,"discovery_pages",lambda:set())())],["Overview","Amplifier settings"])
            sound=component("supplemental_diagnostics",lambda:getattr(a,"sound_diagnostics",[]),[])
            sound_status={x["key"]:x["hardware_capability"]+" / "+x["applicability"]+" / "+x["availability"] for x in sound}
            candidates=component("candidates",lambda:[{"label":s.label,"page":s.page,"status":sound_status.get(s.key,"unknown / not exposed" if not any(c.id==s.key for c in caps) else "reported")} for s in SPECS] if a.config["adapter"]=="denon" else [],[])
            self.snapshot_cache[aid]={"caps":caps,"device":d,"integrated_player":integrated,"paired_player":paired,"pages":pages,"candidates":candidates,"supplemental_diagnostics":sound}
            public=component("capabilities",lambda:[c.public() for c in caps],[])
            if "caps" in faults or "capabilities" in faults:
                public=copy.deepcopy(public)
                for c in public:c["status"]="unavailable";c["writable"]=False;c["availability"]="communication failure";c["value"]=None if c.get("hardware_capability") else c["value"]
            def player(p,name):
                if p and name in faults:return {**p,"state":"unavailable","available":False,"caps":[],"artwork":None,"artwork_sources":[]}
                return p
            amps.append({"id":aid,"name":a.config["name"],"icon":a.config.get("icon","amplifier"),"adapter":a.config["adapter"],"manufacturer":d.manufacturer if d else "","model":d.model if d else "",
                          "media_appearance":a.config.get("media_appearance","classic"),"firmware":d.sw_version if d else None,"available":any(c.get("status")=="available" for c in public),"pages":pages,"hidden":a.config["hidden"],"default_page":a.config["default_page"],"advanced":a.config["advanced"],
                          "capabilities":public,"integrated_player":player(integrated,"integrated_player"),"operations":self.operations.get(aid,{}),"eq_channels":getattr(a,"eq_choices",{}),"eq_channel":getattr(a,"eq_channel",None),"restore_values":getattr(a,"snapshots",{}),"refresh_seconds":a.latency,"paired_player":player(paired,"paired_player"),"last_refresh":getattr(a,"last_refresh",0),"refresh_report":getattr(a,"refresh_report",{}),"busy":a.lock.locked(),
                          "candidates":candidates,"supplemental_diagnostics":sound,"snapshot_health":{"degraded":any(x["count"]>=3 for x in faults.values()),"issues":list(faults.values())}})
            if "capabilities" not in faults:self.snapshot_cache[aid]["capabilities"]=public
        return {"version":self.runtime_version,"amplifiers":amps,"theme":self.config["theme"],"default":self.config["default"],"navigation":self.config["navigation"],"fab_version":self.fab_version}
    def prepare(self,aid,key,value,user):
        a=self.adapter(aid);c=self.cap(a,key);c.validate(value)
        if c.risk!="sensitive":raise Invalid("Confirmation not required.")
        now=time.monotonic();self.tokens={k:v for k,v in self.tokens.items() if v[0]>now}
        if len(self.tokens)>100:raise Invalid("Too many outstanding confirmations.")
        token=secrets.token_urlsafe(24)
        self.tokens[token]=(now+45,user,aid,key,value,c.value,self.config["revision"])
        return {"token":token,"old":c.value,"new":value,"consequence":c.consequence}
    async def command(self,aid,key,value,user,context,token=None):
        priority=False
        async with self.config_lock:
            a=self.adapter(aid);c=self.cap(a,key);c.validate(value)
            # A reported ON state may be switched off even while an unrelated
            # native operation is awaiting confirmation. Never bypass firmware
            # safety, send during unknown state, or cancel an in-flight write.
            if a.lock.locked():
                power_off=(value is False and c.semantic=="power" and c.value is True and c.risk=="routine"
                           and key in a.targets and isinstance(a,(EntityAdapter,FabAdapter)))
                current=self.operations.get(aid,{}).get(key)
                if not power_off or aid in self.priority_off or (current and current["phase"] in ("submitted","awaiting")):
                    raise Invalid("Amplifier is busy; wait for the current command.")
                self.priority_off.add(aid);priority=True
            else:
                if aid in self.priority_off:raise Invalid("Power-off is pending.")
                await a.lock.acquire()
        try:
            c=self.cap(a,key);c.validate(value)
            if c.risk=="sensitive":
                t=self.tokens.pop(token,None) if isinstance(token,str) else None
                if not t or t[0]<time.monotonic() or t[1:4]!=(user,aid,key) or not same(t[4],value) or not same(t[5],c.value) or t[6]!=self.config["revision"]:raise Invalid("Setting changed or confirmation expired. Review again.")
            elif c.kind!="button" and same(c.value,value,c.step):return {"verification":"already reported — no command sent"}
            delay=.25-(time.monotonic()-a.last_command)
            if delay>0:await asyncio.sleep(delay)
            actual=self.cap(a,key);actual.validate(value)
            if not same(c.value,actual.value):raise Invalid("Current state changed. Try again.")
            a.last_command=time.monotonic()
            self.begin(aid,key,value)
            timeout=45 if actual.semantic=="power" and getattr(a,"mc331",False) else 24 if actual.semantic=="power" else 20
            try:result=await asyncio.wait_for(a.send(actual,value,context),timeout)
            except (TimeoutError,OSError):result="unconfirmed — connection or command timeout"
            except Exception:
                self.phase(aid,key,"failed",message="Amplifier command failed.",finished=time.time());raise
            self.finish(aid,key,result)
            a.results[key]=result;self.emit()
            return {"verification":result}
        finally:
            if priority:self.priority_off.discard(aid)
            else:a.lock.release()
            self.emit()
    async def refresh(self,aid,page=None,channel=None):
        if page is not None and page not in PAGES:raise Invalid("Invalid refresh page.")
        if channel is not None and (page!="Equalization" or type(channel) is not int or not 0<=channel<32):raise Invalid("Invalid refresh channel.")
        async with self.config_lock:
            a=self.adapter(aid)
            if a.lock.locked() or aid in self.priority_off:raise Invalid("Amplifier is busy.")
            await a.lock.acquire()
        try:await asyncio.wait_for(a.refresh(page,channel),75)
        finally:a.lock.release();self.emit()
    def diagnostic(self,aid):
        a=self.adapter(aid);caps=a.caps()
        # Explicit allowlist: no names, serials, IDs, topic strings, URLs or arbitrary reported values.
        return {"version":self.runtime_version,"adapter":a.config["adapter"],"upstream_version":self.fab_version if a.config["adapter"]=="denon" else None,"supplemental_diagnostics":getattr(a,"sound_diagnostics",[]),"capabilities":[{"type":c.kind,"page":c.pages,"status":c.status,"writable":c.writable,"transport":c.transport,"evidence":c.evidence,"verification":c.verification,"risk":c.risk} for c in caps]}
    def portable(self):
        # Export preferences and abstract profile schemas; connection bindings must be re-entered locally.
        rows=[]
        for c in self.config["amplifiers"]:
            row={k:c[k] for k in ("adapter","name","hidden","default_page","volume_limit","advanced","icon")}
            row["media_appearance"]=c.get("media_appearance","classic")
            if c["adapter"]=="mqtt":
                row["profile_schema"]=[{**{k:v for k,v in x.items() if k not in ("state_topic","command_topic","true_payload","false_payload","state_key","command_key")},"writable_requested":bool(x.get("command_topic")),"state_json":bool(x.get("state_key")),"command_json":bool(x.get("command_key"))} for x in c["profile"]["controls"]]
                row["availability_requested"]=bool(c["profile"].get("availability_topic"))
                row["stale_after"]=c["profile"]["stale_after"]
            elif c["adapter"]=="entity":row["entity_schema"]=[{**{k:v for k,v in x.items() if k not in ("ref","state_ref")},"domain":x["ref"]["domain"]} for x in c["entities"]]
            rows.append(row)
        return {"schema":1,"theme":self.config["theme"],"amplifiers":rows,"default_index":next((i for i,c in enumerate(self.config["amplifiers"]) if c["id"]==self.config["default"]),None)}
