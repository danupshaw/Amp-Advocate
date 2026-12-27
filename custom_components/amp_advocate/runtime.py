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
from .model import Capability, Invalid, PAGES, available_pages, same, text_value
from .entities import FAB, fingerprint, entity_ref, resolve_ref
from .adapters import FabAdapter, EntityAdapter, TopicAdapter
from .mqtt_profile import validate_profile, ID
from .protocol import SPECS, BLOCKS
from .nav_host import defaults as nav_defaults, validate_navigation

ADAPTERS={"denon":FabAdapter,"entity":EntityAdapter,"mqtt":TopicAdapter}
def defaults():
    return {"schema":1,"revision":0,"amplifiers":[],"theme":"auto","default":None,"navigation":nav_defaults()}
class Runtime:
    def __init__(self,hass,entry):
        self.hass=hass;self.entry=entry;self.config=defaults()
        self.store=Store(hass,1,"amp_advocate.config");self.adapters={};self.config_lock=asyncio.Lock()
        self.tokens={};self.listeners=set();self.fab_version=None;self.unsub=None;self.emit_handle=None
    async def start(self):
        self.config=await self.store.async_load() or defaults()
        if self.config.get("schema")!=1:raise Invalid("Unsupported stored configuration schema.")
        await self.load_version()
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
        # No receiver queries; the UI can fetch snapshot after relevant registry state updates.
        eid=event.data.get("entity_id","")
        if any(e.entity_id==eid for a in self.adapters.values() for e in a.targets.values()): self.emit()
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
        self.adapters={};self.listeners.clear();self.tokens.clear()
        if self.emit_handle:self.emit_handle.cancel();self.emit_handle=None
    async def rebuild(self):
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
    def fab_entry(self,c):
        d=self.device(c)
        if not d:return None
        e=self.hass.config_entries.async_get_entry(c.get("entry_id",""))
        return e if e and e.entry_id in d.config_entries and e.domain==FAB and e.state==ConfigEntryState.LOADED else None
    def discover(self):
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
                fab=[e for e in config_entries if e.entry_id in d.config_entries]
                if adapter=="denon" and len(fab)!=1:continue
                out.append({"device_id":d.id,"adapter":adapter,"name":d.name_by_user or d.name or "Unnamed device","manufacturer":d.manufacturer or "","model":d.model or "",
                            "entry_id":fab[0].entry_id if adapter=="denon" else None,
                            "entities":[{"ref":entity_ref(e),"label":e.name or e.original_name or e.entity_id,"domain":e.domain} for e in entries if e.domain in ("media_player","switch","number","select","sensor","binary_sensor")] if adapter=="entity" else []})
        return out
    def validate(self,p):
        if not isinstance(p,dict) or set(p)-{"schema","revision","amplifiers","theme","default","navigation"} or p.get("schema")!=1:raise Invalid("Invalid configuration schema.")
        if p.get("theme") not in ("auto","light","dark"):raise Invalid("Invalid appearance.")
        rows=p.get("amplifiers")
        if not isinstance(rows,list) or len(rows)>40:raise Invalid("Maximum 40 amplifier profiles.")
        candidates={(x["device_id"],x["adapter"]):x for x in self.discover()}
        prior={c["id"]:c for c in self.config["amplifiers"]}
        used_ids=set();used_devices=set();prefixes=[];clean=[]
        for c in rows:
            if not isinstance(c,dict) or set(c)-{"id","name","adapter","device_id","entry_id","fingerprint","entities","profile","hidden","default_page","volume_limit","advanced","icon"}:raise Invalid("Invalid amplifier fields.")
            aid=c.get("id");adapter=c.get("adapter")
            if not isinstance(aid,str) or not ID.fullmatch(aid) or aid in used_ids or adapter not in ADAPTERS:raise Invalid("Invalid amplifier identity.")
            used_ids.add(aid)
            limit=c.get("volume_limit",65)
            if type(limit) not in (int,float) or not 0<=limit<=100:raise Invalid("Invalid maximum volume.")
            if c.get("default_page","Overview") not in PAGES or type(c.get("hidden",False)) is not bool or type(c.get("advanced",False)) is not bool:raise Invalid("Invalid amplifier preference.")
            row={"id":aid,"adapter":adapter,"name":text_value(c.get("name"),80),"hidden":c.get("hidden",False),"default_page":c.get("default_page","Overview"),"volume_limit":limit,"advanced":c.get("advanced",False),"icon":text_value(c.get("icon","amplifier"),60)}
            if adapter=="mqtt":
                profile=validate_profile(c.get("profile"));ns=profile["namespace"]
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
                if adapter=="entity":
                    entries=self.device_entities(row);mapping=c.get("entities",[])
                    if not isinstance(mapping,list) or len(mapping)>100:raise Invalid("Invalid entity mappings.")
                    refs=set();result=[]
                    for m in mapping:
                        if not isinstance(m,dict) or set(m)-{"ref","label","page","risk","consequence"}:raise Invalid("Invalid entity mapping.")
                        ref=m.get("ref");e=resolve_ref(entries,ref)
                        if not e and not (previous and any(x["ref"]==ref for x in previous.get("entities",[]))):raise Invalid("Entity is not part of selected MQTT device.")
                        ident=json.dumps(ref,sort_keys=True)
                        if ident in refs:raise Invalid("Duplicate entity mapping.")
                        refs.add(ident)
                        if m.get("page") not in PAGES[:-1] or m.get("risk","sensitive") not in ("routine","sensitive"):raise Invalid("Invalid entity control.")
                        result.append({"ref":ref,"label":text_value(m.get("label")),"page":m["page"],"risk":m.get("risk","sensitive"),"consequence":text_value(m.get("consequence","May change amplifier operation."),200)})
                    row["entities"]=result
            clean.append(row)
        if p.get("default") is not None and p["default"] not in used_ids:raise Invalid("Default amplifier is not enrolled.")
        return {"schema":1,"revision":self.config["revision"]+1,"amplifiers":clean,"theme":p["theme"],"default":p.get("default"),"navigation":validate_navigation(p.get("navigation"))}
    async def save(self,p):
        async with self.config_lock:
            if p.get("revision")!=self.config["revision"]:raise Invalid("Settings changed elsewhere. Reload and try again.")
            if any(a.lock.locked() for a in self.adapters.values()):raise Invalid("Wait for pending commands before saving.")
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
    def snapshot(self):
        amps=[]
        for aid,a in self.adapters.items():
            caps=a.caps();d=self.device(a.config)
            amps.append({"id":aid,"name":a.config["name"],"icon":a.config.get("icon","amplifier"),"adapter":a.config["adapter"],"manufacturer":d.manufacturer if d else "","model":d.model if d else "",
                          "firmware":d.sw_version if d else None,"available":any(c.status=="available" for c in caps),"pages":[p for p in PAGES if p in set(available_pages(caps))|set(getattr(a,"discovery_pages",lambda:set())())],"hidden":a.config["hidden"],"default_page":a.config["default_page"],"advanced":a.config["advanced"],
                          "capabilities":[c.public() for c in caps],"eq_channels":getattr(a,"eq_choices",{}),"eq_channel":getattr(a,"eq_channel",None),"restore_values":getattr(a,"snapshots",{}),"refresh_seconds":a.latency,"busy":a.lock.locked(),
                          "candidates":[{"label":s.label,"page":s.page,"status":"unknown / not exposed" if not any(c.id==s.key for c in caps) else "reported"} for s in SPECS] if a.config["adapter"]=="denon" else []})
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
        async with self.config_lock:
            a=self.adapter(aid)
            if a.lock.locked():raise Invalid("Amplifier is busy; wait for the current command.")
            await a.lock.acquire()
        try:
            c=self.cap(a,key);c.validate(value)
            if c.risk=="sensitive":
                t=self.tokens.pop(token,None) if isinstance(token,str) else None
                if not t or t[0]<time.monotonic() or t[1:4]!=(user,aid,key) or not same(t[4],value) or not same(t[5],c.value) or t[6]!=self.config["revision"]:raise Invalid("Setting changed or confirmation expired. Review again.")
            elif c.kind!="button" and same(c.value,value,c.step):return {"verification":"already reported — no command sent"}
            delay=.25-(time.monotonic()-a.last_command)
            if delay>0:await asyncio.sleep(delay)
            # Recheck fresh state after waiting.
            actual=self.cap(a,key);actual.validate(value)
            if not same(c.value,actual.value):raise Invalid("Current state changed. Try again.")
            a.last_command=time.monotonic()
            try:result=await asyncio.wait_for(a.send(actual,value,context),20)
            except (TimeoutError,OSError):result="unconfirmed — connection or command timeout"
            a.results[key]=result;self.emit()
            return {"verification":result}
        finally:a.lock.release()
    async def refresh(self,aid,page=None,channel=None):
        if page is not None and page not in PAGES:raise Invalid("Invalid refresh page.")
        if channel is not None and (page!="Equalization" or type(channel) is not int or not 0<=channel<32):raise Invalid("Invalid refresh channel.")
        async with self.config_lock:
            a=self.adapter(aid)
            if a.lock.locked():raise Invalid("Amplifier is busy.")
            await a.lock.acquire()
        try:await asyncio.wait_for(a.refresh(page,channel),75)
        finally:a.lock.release();self.emit()
    def diagnostic(self,aid):
        a=self.adapter(aid);caps=a.caps()
        # Explicit allowlist: no names, serials, IDs, topic strings, URLs or arbitrary reported values.
        return {"version":self.runtime_version,"adapter":a.config["adapter"],"upstream_version":self.fab_version if a.config["adapter"]=="denon" else None,"capabilities":[{"type":c.kind,"page":c.pages,"status":c.status,"writable":c.writable,"transport":c.transport,"evidence":c.evidence,"verification":c.verification,"risk":c.risk} for c in caps]}
    def portable(self):
        # Export preferences and abstract profile schemas; connection bindings must be re-entered locally.
        rows=[]
        for c in self.config["amplifiers"]:
            row={k:c[k] for k in ("adapter","name","hidden","default_page","volume_limit","advanced","icon")}
            if c["adapter"]=="mqtt":
                row["profile_schema"]=[{**{k:v for k,v in x.items() if k not in ("state_topic","command_topic","true_payload","false_payload","state_key","command_key")},"writable_requested":bool(x.get("command_topic")),"state_json":bool(x.get("state_key")),"command_json":bool(x.get("command_key"))} for x in c["profile"]["controls"]]
                row["availability_requested"]=bool(c["profile"].get("availability_topic"))
                row["stale_after"]=c["profile"]["stale_after"]
            elif c["adapter"]=="entity":row["entity_schema"]=[{**{k:v for k,v in x.items() if k!="ref"},"domain":x["ref"]["domain"]} for x in c["entities"]]
            rows.append(row)
        return {"schema":1,"theme":self.config["theme"],"amplifiers":rows,"default_index":next((i for i,c in enumerate(self.config["amplifiers"]) if c["id"]==self.config["default"]),None)}
