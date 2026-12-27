"""Per-amplifier adapters; HA native entities are preferred over supplemental I/O."""
import asyncio
import time
from homeassistant.core import callback
from .model import Capability, Invalid, same, UNKNOWN
from . import protocol
from .entities import FAB, build_entity, media_caps, native_action, role, resolve_ref, stable_id, SENSITIVE, OVERVIEW, READONLY_ACTIONS
from .mqtt_profile import decode as mqtt_decode, encode as mqtt_encode

REMOTE={"up":("Up","async_cursor_up"),"down":("Down","async_cursor_down"),"left":("Left","async_cursor_left"),"right":("Right","async_cursor_right"),"enter":("Enter","async_cursor_enter"),"back":("Back","async_back"),"setup":("Setup","async_settings_menu"),"info":("Information","async_info"),"options":("Option","async_options"),"channel":("Channel level","async_channel_level_adjust")}

class Adapter:
    def __init__(self,runtime,config):
        self.runtime=runtime; self.hass=runtime.hass; self.config=config
        self.lock=asyncio.Lock(); self.last_command=0; self.last_refresh=0; self.results={}
        self.targets={}; self.latency=None
    def entities(self):
        return self.runtime.device_entities(self.config)
    def caps(self): return []
    async def start(self): pass
    async def stop(self): pass
    async def refresh(self): pass
    async def send(self,c,value,context): raise Invalid("Not supported.")
    async def native_send(self,c,value,context):
        old=self.targets.get(c.id)
        if old is None: raise Invalid("Missing target.")
        # Re-resolve the stable registry identity at execution, not a remembered entity ID.
        live=next((e for e in self.entities() if stable_id(e)==stable_id(old)),None)
        if not live or live.entity_id!=old.entity_id: raise Invalid("Target changed. Refresh first.")
        d,s,p=native_action(live,c,value)
        if not self.hass.services.has_service(d,s): raise Invalid("Home Assistant action is unavailable.")
        before=self.hass.states.get(live.entity_id)
        await self.hass.services.async_call(d,s,p,blocking=True,context=context)
        end=time.monotonic()+5
        while time.monotonic()<end:
            current=self.hass.states.get(live.entity_id)
            fresh=current is not None and (before is None or current.last_updated>before.last_updated)
            cap=next((x for x in self.caps() if x.id==c.id),None)
            if fresh and cap and same(cap.value,value,c.step):
                return "reported by Home Assistant"
            await asyncio.sleep(.2)
        return "unconfirmed — no matching new state"
    def status(self): return any(c.status=="available" for c in self.caps())
    def enrich(self,caps):
        for c in caps: c.verification=self.results.get(c.id,"not tested")
        return caps

class EntityAdapter(Adapter):
    """Explicitly enrolled MQTT-discovered HA device and selected native controls."""
    def caps(self):
        self.targets={};result=[]
        entries=self.entities()
        for row in self.config.get("entities",[]):
            e=resolve_ref(entries,row["ref"])
            if not e: continue
            pages=[row["page"]]
            if e.domain=="media_player":
                caps=media_caps(e,self.hass.states.get(e.entity_id),"Main",self.config["volume_limit"])
                for c in caps: self.targets[c.id]=e
                result.extend(caps);continue
            c=build_entity(e,self.hass.states.get(e.entity_id),row["label"],pages,
               risk="sensitive" if e.domain in ("switch","number","select") and row.get("risk")!="routine" else "routine",
               consequence=row.get("consequence","May change amplifier operation."),key=row.get("label","").lower(),max_volume=self.config["volume_limit"])
            if c.kind=="number" and "volume" in row["label"].lower() and c.maximum is not None:
                # Explicitly configured controls with non-percent ranges cannot use a guessed limit.
                if c.minimum==0 and c.maximum==100:c.maximum=min(c.maximum,self.config["volume_limit"])
                else: c.risk="sensitive";c.consequence="Changes the amplifier output level; verify its safe range."
            self.targets[c.id]=e;result.append(c)
        return self.enrich(result)
    async def send(self,c,value,context): return await self.native_send(c,value,context)

class FabAdapter(Adapter):
    """Version-aware shared receiver access. Never opens a connection."""
    def __init__(self,runtime,config):
        super().__init__(runtime,config)
        self.receiver=None; self.coordinator=None;self.advertised={};self.values={};self.events={};self.blocks={};self.pending=None
        self.bridge_version=None;self.context_signature=None; self.advertised_zones=None
    def entry(self): return self.runtime.fab_entry(self.config)
    def attach(self):
        entry=self.entry()
        data=getattr(entry,"runtime_data",None) if entry else None
        receiver=getattr(data,"receiver",None);coord=getattr(data,"controls",None)
        # The exact 1.12.0 runtime contract was reviewed. Other versions retain entity actions.
        if self.runtime.fab_version!="1.12.0" or not receiver or not coord or not all(callable(getattr(receiver,x,None)) for x in ("register_callback","unregister_callback","async_send_telnet_commands","async_get_command")) or not hasattr(coord,"command_lock"):
            receiver=coord=None
        if receiver is self.receiver: return
        self.detach()
        self.receiver=receiver;self.coordinator=coord
        if receiver:
            try: receiver.register_callback("ALL",self.on_telnet)
            except Exception:self.receiver=self.coordinator=None
        self.advertised={};self.values={};self.blocks={};self.events={}
    def detach(self):
        if self.receiver:
            try:self.receiver.unregister_callback("ALL",self.on_telnet)
            except Exception:pass
        self.receiver=self.coordinator=None
    async def stop(self): self.detach()
    def on_telnet(self,zone,event,param):
        if not all(isinstance(x,str) for x in (zone,event,param)): return
        raw=(("Z2" if zone=="Zone2" else "Z3" if zone=="Zone3" else "")+event+param)
        now=time.monotonic()
        for s in protocol.SPECS:
            if s.zone=="Main" and zone in ("Zone2","Zone3"): continue
            if s.zone!="Main" and zone!=s.zone: continue
            value=protocol.decode(s,raw)
            if value is not None:
                self.values[s.key]=(value,now);self.events[s.key]=now
                if self.pending and self.pending[0]==s.key and not self.pending[1].done():self.pending[1].set_result(value)
        if self.pending and self.pending[0] in protocol.BLOCKS:
            prefix=protocol.BLOCKS[self.pending[0]][3]
            if raw.startswith(prefix) and len(raw)<100 and len(self.blocks.get(self.pending[0],[]))<80:
                self.blocks.setdefault(self.pending[0],[]).append(raw[len(prefix):].strip())
        self.runtime.emit()
    def native_caps(self):
        self.targets={};result=[];main=None;mode=""
        entry=self.entry()
        if not entry:return [],None,""
        base=entry.unique_id or entry.entry_id
        rows=self.entities()
        have_mode=any(e.translation_key=="sound_mode" for e in rows)
        for e in rows:
            if e.config_entry_id!=entry.entry_id:continue
            state=self.hass.states.get(e.entity_id)
            if e.domain=="media_player":
                # Exact upstream zone unique ID; excludes optional HEOS and other integrations.
                zone=next((z for z in ("Main","MainZone","Zone2","Zone3") if e.unique_id in (f"{base}-{z}",f"{entry.entry_id}-{z}")),None)
                if not zone:continue
                zone="Main" if zone in ("Main","MainZone") else zone
                caps=media_caps(e,state,zone,self.config["volume_limit"])
                if zone=="Main":
                    main=state;mode=str(state.attributes.get("sound_mode","")) if state else ""
                    if have_mode:caps=[c for c in caps if not c.id.endswith(":sound")]
                for c in caps:self.targets[c.id]=e
                result.extend(caps);continue
            key,page=role(e,base)
            if e.domain=="button" or e.domain not in ("sensor","binary_sensor","number","switch","select"):continue
            label=e.name or e.original_name or key.replace("_"," ").title()
            if key in OVERVIEW and page!="Overview":pages=["Overview",page]
            else:pages=[page]
            if key in ("input_signal","active_speakers"):pages=list(dict.fromkeys(pages+["Speakers","Overview"]))
            if key=="sound_mode" and state and state.state not in UNKNOWN:mode=state.state
            # Per-channel controls associated with exact upstream unique IDs, never infer enabled speakers.
            zone="Zone2" if e.unique_id.startswith(base+"_zone2") else "Zone3" if e.unique_id.startswith(base+"_zone3") else "Main"
            if zone!="Main":pages=["Zones"]
            c=build_entity(e,state,label,pages,zone=zone,key=key,risk="sensitive" if key in SENSITIVE else "routine",consequence=SENSITIVE.get(key,""))
            # Upstream quick/smart preset state is optimistic and may unexpectedly recall volume.
            if key in ("quick_select","smart_select"):
                c.writable=False;c.detail="Preset recall may change volume; safe verification is not established."
            self.targets[c.id]=e;result.append(c)
        return result,main,mode
    def caps(self):
        self.attach()
        result,main,mode=self.native_caps()
        # Context invalidation: neither stale mode nor old replies can enable commands.
        signature=(main.state,main.attributes.get("source"),mode) if main else None
        if signature!=self.context_signature:
            self.context_signature=signature;self.values.clear();self.blocks.clear()
        online=bool(main and main.state not in UNKNOWN and main.state not in ("off","standby"))
        connected=bool(self.receiver and getattr(self.receiver,"telnet_healthy",False) and online)
        now=time.monotonic()
        native_keys={role(e,self.entry().unique_id or self.entry().entry_id)[0] for e in self.targets.values()} if self.entry() else set()
        for s in protocol.SPECS:
            if s.zone!="Main" and not any(c.zone==s.zone for c in result):continue
            if s.key in native_keys:continue
            value,at=self.values.get(s.key,(None,0))
            c=protocol.describe(s,value,self.advertised,mode,now-at<120,connected)
            # Hide unknown candidates from control pages; Diagnostics still lists them.
            if value is not None:
                result.append(c)
        for key,lines in self.blocks.items():
            label,page,_,_=protocol.BLOCKS[key]
            if lines:result.append(Capability(key,label,[page],"readout"," · ".join(lines),status="available" if connected else "unavailable",evidence="receiver report",transport="Shared Telnet",detail="Read-only configuration report."))
        if connected:
            for key,(label,method) in REMOTE.items():
                if callable(getattr(self.receiver,method,None)):
                    result.append(Capability("remote:"+key,label,["Remote"],"button",readable=False,writable=True,status="available",transport="Shared receiver",evidence="upstream API",detail="One-shot action; no hardware acknowledgment."))
        return self.enrich(result)
    async def ask(self,s):
        loop=asyncio.get_running_loop();f=loop.create_future();self.pending=(s.key,f)
        try:
            await self.receiver.async_send_telnet_commands(s.query)
            return await asyncio.wait_for(f,1.2)
        except (TimeoutError,OSError):return None
        finally:self.pending=None
    async def refresh(self):
        self.caps()
        if not self.receiver or not getattr(self.receiver,"telnet_healthy",False):return
        if time.monotonic()-self.last_refresh<25:raise Invalid("Please wait before refreshing receiver capabilities again.")
        self.last_refresh=time.monotonic()
        start=time.monotonic();receiver=self.receiver;coord=self.coordinator
        async with coord.command_lock:
            try:
                xml=await asyncio.wait_for(receiver.async_get_command("/goform/Deviceinfo.xml"),5)
                self.advertised=protocol.parse_advertisement(xml)
            except Exception:pass
            # Only query advertised or known sibling-response scalar capabilities, sequentially.
            _,main,mode=self.native_caps()
            if not main or main.state in (*UNKNOWN,"off","standby"):return
            for s in protocol.SPECS:
                if s.zone!="Main" and s.zone not in getattr(receiver,"zones",{}):continue
                if s.context and not any(x in mode.upper() for x in s.context):continue
                if s.xml not in self.advertised and s.key not in {"input_mode","dimmer","center_spread","neural","virtualizer","cinema_eq","loudness","lfc","monitor","hdmi_audio"}:continue
                if self.receiver is not receiver:break
                try:await self.ask(s)
                except Exception:break
                await asyncio.sleep(.12)
            # bounded multiline read-only reports, only on explicit refresh
            for key,(_,_,query,_) in protocol.BLOCKS.items():
                if self.receiver is not receiver:break
                self.blocks[key]=[];self.pending=(key,asyncio.get_running_loop().create_future())
                try:
                    await receiver.async_send_telnet_commands(query)
                    await asyncio.sleep(.45)
                except Exception:break
                finally:self.pending=None
        self.latency=round(time.monotonic()-start,2)
    async def send(self,c,value,context):
        if c.id in self.targets:return await self.native_send(c,value,context)
        self.attach()
        r=self.receiver
        if not r or not getattr(r,"telnet_healthy",False):raise Invalid("Shared receiver connection is unavailable.")
        async with self.coordinator.command_lock:
            if c.id.startswith("remote:"):
                method=REMOTE.get(c.id.split(":")[1])
                if not method:raise Invalid("Unknown remote action.")
                await getattr(r,method[1])()
                return "sent — one-shot action, no readback"
            s=protocol.BY_KEY.get(c.id)
            if not s:raise Invalid("Unknown control.")
            actual=next((x for x in self.caps() if x.id==c.id),None)
            if actual is None:raise Invalid("Capability changed.")
            command=protocol.encode(s,actual,value)
            await r.async_send_telnet_commands(command)
            await asyncio.sleep(.25)
            reported=await self.ask(s)
            return "receiver reported requested value" if same(reported,value,c.step) else "unconfirmed — receiver did not report requested value"

class TopicAdapter(Adapter):
    def __init__(self,runtime,config):
        super().__init__(runtime,config);self.values={};self.availability=None;self.subscriptions=[];self.bound=False
    async def start(self):
        if not self.runtime.mqtt_loaded():return
        from homeassistant.components import mqtt
        p=self.config["profile"]
        try:
            for c in p["controls"]:
                @callback
                def receive(msg,c=c):
                    self.values[c["id"]]=(mqtt_decode(c,msg.payload),time.monotonic(),bool(getattr(msg,"retain",False)))
                    self.runtime.emit()
                self.subscriptions.append(await mqtt.async_subscribe(self.hass,c["state_topic"],receive,0))
            if p.get("availability_topic"):
                @callback
                def receive_available(msg):
                    self.availability=msg.payload==p["available_payload"]
                    self.runtime.emit()
                self.subscriptions.append(await mqtt.async_subscribe(self.hass,p["availability_topic"],receive_available,0))
            self.bound=True
        except Exception:await self.stop()
    async def stop(self):
        for fn in self.subscriptions:
            try:fn()
            except Exception:pass
        self.subscriptions=[];self.bound=False
    async def refresh(self):
        if not self.bound:await self.start()
    def caps(self):
        p=self.config["profile"];result=[];now=time.monotonic()
        for c in p["controls"]:
            value,at,retained=self.values.get(c["id"],(None,0,False))
            w=c.get("when"); dep_ok=not w or (same(self.values.get(w["id"],(None,))[0],w["equals"]) and now-self.values.get(w["id"],(None,0))[1]<p["stale_after"])
            online=self.bound and self.runtime.mqtt_loaded() and (not p.get("availability_topic") or self.availability is True) and value is not None and now-at<p["stale_after"]
            maximum=c.get("maximum")
            if c["kind"]=="number" and ("volume" in c["id"].lower() or "volume" in c["label"].lower()) and c.get("minimum")==0 and c.get("unit")=="%":
                maximum=min(maximum,self.config["volume_limit"])
            result.append(Capability(c["id"],c["label"],[c["page"]],c["kind"],value,writable=bool(online and dep_ok and c.get("command_topic") and not retained),status="available" if online and dep_ok else "unavailable",evidence="MQTT state report",transport="HA MQTT subscription",options=c.get("options",[]),minimum=c.get("minimum"),maximum=maximum,step=c.get("step"),unit=c.get("unit",""),risk=c["risk"],consequence=c.get("consequence",""),detail="Retained value; waiting for fresh report." if retained else ""))
        return self.enrich(result)
    async def send(self,c,value,context):
        from homeassistant.components import mqtt
        spec=next(x for x in self.config["profile"]["controls"] if x["id"]==c.id)
        at=time.monotonic()
        await mqtt.async_publish(self.hass,spec["command_topic"],mqtt_encode(spec,value),qos=1,retain=False)
        end=at+6
        while time.monotonic()<end:
            v,t,retained=self.values.get(c.id,(None,0,True))
            if t>at and not retained and same(v,value,c.step):return "matching fresh MQTT state"
            await asyncio.sleep(.2)
        return "unconfirmed — no matching fresh MQTT state"
