"""Per-amplifier adapters; HA native entities are preferred over supplemental I/O."""
import asyncio
import time
from homeassistant.core import callback
from .model import Capability, Invalid, same, UNKNOWN
from . import protocol, setup_api, speaker_setup, supplemental
from .entities import FAB, build_entity, media_caps, native_action, role, resolve_ref, stable_id, SENSITIVE, OVERVIEW, READONLY_ACTIONS
from .device_profiles import lookup, profile, duration_minutes, max_safe_percent, detent_percent
from .mqtt_profile import decode as mqtt_decode, encode as mqtt_encode

REMOTE={"up":("Up","async_cursor_up"),"down":("Down","async_cursor_down"),"left":("Left","async_cursor_left"),"right":("Right","async_cursor_right"),"enter":("Enter","async_cursor_enter"),"back":("Back","async_back"),"setup":("Setup","async_settings_menu"),"info":("Information","async_info"),"options":("Option","async_options")}

class Adapter:
    def __init__(self,runtime,config):
        self.runtime=runtime; self.hass=runtime.hass; self.config=config
        self.lock=asyncio.Lock(); self.last_command=0; self.last_refresh=0; self.results={}
        self.targets={}; self.latency=None;self.snapshots={};self.feedback={};self.refresh_report={}
    def entities(self):
        return self.runtime.device_entities(self.config)
    def caps(self): return []
    async def start(self): pass
    async def stop(self): pass
    async def refresh(self,page=None,channel=None): pass
    async def send(self,c,value,context): raise Invalid("Not supported.")
    def awaiting(self,c):
        self.runtime.phase(self.config["id"],c.id,"awaiting") if hasattr(self.runtime,"phase") and "id" in self.config else None
    async def native_send(self,c,value,context):
        old=self.targets.get(c.id)
        if old is None: raise Invalid("Missing target.")
        # Re-resolve the stable registry identity at execution, not a remembered entity ID.
        live=next((e for e in self.entities() if stable_id(e)==stable_id(old)),None)
        if not live or live.entity_id!=old.entity_id: raise Invalid("Target changed. Refresh first.")
        d,s,p=native_action(live,c,value)
        if not self.hass.services.has_service(d,s): raise Invalid("Home Assistant action is unavailable.")
        feedback=self.feedback.get(c.id,live)
        before=self.hass.states.get(feedback.entity_id)
        await self.hass.services.async_call(d,s,p,blocking=True,context=context)
        if c.kind=="button":return "sent — one-shot action, no independent readback"
        self.awaiting(c)
        expected=detent_percent(value) if c.semantic in ("volume","startup_volume") and isinstance(self,EntityAdapter) and getattr(self,"mc331",False) else value
        end=time.monotonic()+(35 if c.semantic=="power" and getattr(self,"mc331",False) else 18 if c.semantic=="power" else 10)
        while time.monotonic()<end:
            current=self.hass.states.get(feedback.entity_id)
            fresh=current is not None and (before is None or current.last_updated>before.last_updated)
            cap=next((x for x in self.caps() if x.id==c.id),None)
            if fresh and cap and same(cap.value,expected,c.step):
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
        self.targets={};self.feedback={};result=[]
        entries=self.entities()
        device=self.runtime.device(self.config)
        mc=bool(device and profile(device,entries));self.mc331=mc
        roles=lookup(entries) if mc else {}
        def state_for(role):
            e=roles.get(role)
            return self.hass.states.get(e.entity_id) if e else None
        def state_value(role):
            state=state_for(role);return state.state if state else None
        confidence=next((self.hass.states.get(e.entity_id) for e in entries if e.domain=="binary_sensor" and e.unique_id.endswith("_remote_enabled")),None) if mc else None
        for row in self.config.get("entities",[]):
            e=resolve_ref(entries,row["ref"])
            if not e: continue
            pages=[row["page"]]
            semantic=row.get("semantic","")
            if semantic in ("source","power","mute","volume") and "Overview" in pages:pages.append("Remote")
            if e.domain=="media_player":
                caps=media_caps(e,self.hass.states.get(e.entity_id),"Main",self.config["volume_limit"])
                for c in caps: self.targets[c.id]=e
                result.extend(caps);continue
            c=build_entity(e,self.hass.states.get(e.entity_id),row["label"],pages,
               risk="sensitive" if e.domain in ("switch","number","select","button","text") and row.get("risk")!="routine" else "routine",
               consequence=row.get("consequence","May change amplifier operation."),key=row.get("label","").lower(),max_volume=self.config["volume_limit"])
            if c.kind=="number" and "volume" in row["label"].lower() and c.maximum is not None:
                # Explicitly configured controls with non-percent ranges cannot use a guessed limit.
                if c.minimum==0 and c.maximum==100 and ("volume"==semantic or "volume"==row["label"].casefold() or c.unit=="%"):c.maximum=min(c.maximum,self.config["volume_limit"])
                else: c.risk="sensitive";c.consequence="Changes the amplifier output level; verify its safe range."
            c.semantic=semantic or ("volume" if c.kind=="number" and row["label"].casefold() in ("volume","master volume","amp volume") else "source" if c.kind=="select" and row["label"].casefold() in ("source","input source") else row["label"].casefold() if c.kind=="toggle" and row["label"].casefold() in ("power","mute") else "")
            if c.semantic in ("source","power","volume","mute") and "Overview" in c.pages and "Remote" not in c.pages:c.pages.append("Remote")
            if mc and semantic:
                c.detail=row["consequence"];c.evidence="MC331 profile + HA state"
                if semantic in ("power","volume","mute","source","next_input","mode_correction") and (not confidence or confidence.state!="on"):
                    c.writable=False;c.detail="Controller remote controls disabled or confidence unavailable."
                verified_power=state_value("power_evidence")
                if semantic=="power":
                    # The switch intentionally reflects pending intent, not necessarily physical power.
                    actual=True if verified_power=="On" else False if verified_power in ("Off (standby)","Off (unpowered)") else None
                    c.writable=c.writable and actual is not None and c.value==actual and verified_power!="Off (unpowered)"
                    c.value=actual
                    if roles.get("power_evidence"):self.feedback[c.id]=roles["power_evidence"]
                if semantic in ("volume","mute","source","next_input") and verified_power!="On":
                    c.writable=False
                if semantic=="volume":
                    c.unit="%";c.maximum=min(c.maximum,max_safe_percent(self.config["volume_limit"])) if c.maximum is not None else None
                    # Unknown live volume must never become an invented slider value.
                    if c.value is None:c.writable=False
                if semantic=="source":
                    # MQTT select may report the requested destination; show detected input only.
                    reported=state_value("audio_input")
                    c.value=reported if reported in c.options else None
                    if c.value is None:c.writable=False
                    if roles.get("audio_input"):self.feedback[c.id]=roles["audio_input"]
                if semantic=="startup_volume":
                    c.maximum=min(c.maximum,max_safe_percent(self.config["volume_limit"])) if c.maximum is not None else None
                    c.writable=c.writable and state_value("startup_behavior")=="Choose"
                if semantic=="wrap_timer":
                    state=self.hass.states.get(e.entity_id)
                    c.kind="number";c.value=duration_minutes(state.state if state else None);c.minimum=15;c.maximum=10080;c.step=15;c.unit="min"
                    c.writable=c.value is not None;c.status="available" if c.writable else "unavailable"
            if row.get("state_ref") and not (mc and semantic in ("power","source")):
                feedback=resolve_ref(entries,row["state_ref"])
                if feedback:
                    self.feedback[c.id]=feedback
                    state=self.hass.states.get(feedback.entity_id)
                    value=state.state if state and state.state not in UNKNOWN else None
                    if c.kind=="toggle":value=value=="on" if value in ("on","off") else None
                    elif c.kind=="number":
                        try:value=float(value)
                        except (TypeError,ValueError):value=None
                    c.value=value;c.writable=c.writable and value is not None
            self.targets[c.id]=e;result.append(c)
        return self.enrich(result)
    async def send(self,c,value,context): return await self.native_send(c,value,context)

class FabAdapter(Adapter):
    """Version-aware shared receiver access. Never opens a connection."""
    def __init__(self,runtime,config):
        super().__init__(runtime,config)
        self.receiver=None; self.coordinator=None;self.advertised={};self.values={};self.events={};self.blocks={};self.pending=None
        self.bridge_version=None;self.context_signature=None; self.advertised_zones=None
        self.setup_docs={};self.setup_at={};self.setup_targets={};self.block_at={};self.speaker_targets={};self.eq_channel=None;self.eq_choices={};self.last_http=0;self.snapshots={}
        self.sound=supplemental.SupplementalSound()
        self.sound_model="";self.sound_native=set();self.context_entities=set()
        self.sound_task=None;self.sound_wake=asyncio.Event();self.sound_running=False
        self.advertisement_attempts=0;self.advertisement_due=0
        self.sound_guard={}
        self.sound_diagnostics=[]
    def entry(self): return self.runtime.fab_entry(self.config)
    def attach(self):
        entry=self.entry()
        data=getattr(entry,"runtime_data",None) if entry else None
        receiver=getattr(data,"receiver",None);coord=getattr(data,"controls",None)
        # The exact 1.12.0 runtime contract was reviewed. Other versions retain entity actions.
        if self.runtime.fab_version!="1.12.0" or not receiver or not coord or not all(callable(getattr(receiver,x,None)) for x in ("register_callback","unregister_callback","async_send_telnet_commands","async_get_command")) or not hasattr(coord,"command_lock"):
            receiver=coord=None
        if receiver is self.receiver and coord is self.coordinator: return
        self.detach()
        self.receiver=receiver;self.coordinator=coord
        if receiver:
            try: receiver.register_callback("ALL",self.on_telnet)
            except Exception:self.receiver=self.coordinator=None
        self.advertised={};self.values={};self.blocks={};self.events={};self.block_at.clear();self.setup_docs.clear();self.setup_at.clear();self.setup_targets.clear();self.eq_choices={};self.snapshots.clear()
        # A new bridge cannot inherit current-context values. Historical support
        # evidence belongs to the explicitly enrolled stable receiver identity.
        self.sound.context=None
        self.advertisement_attempts=0;self.advertisement_due=0
        self.sound_wake.set()
    def detach(self):
        if self.receiver:
            try:self.receiver.unregister_callback("ALL",self.on_telnet)
            except Exception:pass
        self.receiver=self.coordinator=None
    async def start(self):
        self.sound_running=True
        try:self.observe_sound()
        except Exception as exc:
            for key in supplemental.KEYS:self.sound.note(key,"initial observation failure",type(exc).__name__)
        self.sound_task=asyncio.create_task(self.auto_sound(),name="amp_advocate_supplemental")
    async def stop(self):
        self.sound_running=False
        if self.sound_task:
            self.sound_task.cancel()
            await asyncio.gather(self.sound_task,return_exceptions=True)
            self.sound_task=None
        self.detach()
    def observe_sound(self):
        # Called by relevant HA state events and the low-frequency health timer.
        # Never make network calls from the HA event callback or snapshot.
        self.attach()
        result,main,mode=self.native_caps()
        self.sync_sound(result,main,mode)
    def sync_sound(self,result,main,mode):
        before=self.sound.context
        now=time.monotonic()
        online=bool(main and main.state not in (*UNKNOWN,"off","standby"))
        power="on" if online else "off" if main and main.state in ("off","standby") else "unknown"
        connected=bool(online and self.receiver and getattr(self.receiver,"telnet_healthy",False))
        source=supplemental.normalized(main.attributes.get("source")) if main else None
        if main and "source" not in main.attributes and before and before.power==power:
            source=before.source # omission (not an explicit unknown/unavailable report)
        mode=supplemental.mode_name(mode)
        # An omitted sensor field in a partial snapshot is distinct from an explicit
        # unknown/unavailable sensor. Never carry a format across source/mode/power changes.
        stable=before and (before.power,before.source,before.mode)==(power,source,mode)
        values={c.semantic:c.value for c in result if c.zone=="Main" and c.semantic in ("audio_format","input_signal","speaker_preset")}
        def context_value(key,previous):
            return supplemental.normalized(values[key]) if key in values else previous if stable else None
        ctx=supplemental.Context(power,source,mode,
            context_value("audio_format",before.signal if before else None),
            context_value("input_signal",before.channels if before else None),
            context_value("speaker_preset",before.preset if before else None),connected)
        device=self.runtime.device(self.config) if hasattr(self.runtime,"device") else None
        self.sound_model=getattr(device,"model","") or ""
        entry=self.entry()
        self.sound_native={role(e,entry.unique_id or entry.entry_id)[0] for e in self.targets.values()} if entry else set()
        self.context_entities={e.entity_id for e in self.targets.values() if e.domain=="media_player" or role(e,entry.unique_id or entry.entry_id)[0] in ("sound_mode","audio_format","input_signal","speaker_preset")} if entry else set()
        if self.sound.observe(ctx,now):
            if self.pending and len(self.pending)>2 and self.pending[0] in supplemental.KEYS:
                f=self.pending[1]
                self.sound_guard[self.pending[0]]=now+2
                if not f.done():f.set_result(None)
            if connected and (not before or not before.connected):
                self.advertisement_attempts=0;self.advertisement_due=now
            self.sound_wake.set()
    def sound_duplicate(self,s):
        return s.key in self.sound_native or (s.key=="restorer" and "audio_restorer" in self.sound_native)
    def sound_report(self,s,now=None):
        c,d=self.sound.report(s,self.advertised,self.sound_model,time.monotonic() if now is None else now)
        if self.sound_duplicate(s):
            d["visible"]=False;d["writable"]=False;d["retry"]="skipped — existing HA control preferred"
        return c,d
    async def auto_sound(self):
        """One supervised, cancellable read worker per enrolled receiver.
        A low-frequency health check performs no I/O unless a read is due.
        Release the upstream command lock between reads so optional I/O cannot
        monopolize ordinary commands. No second connection, no setters.
        """
        while self.sound_running:
            try:
                self.sound_wake.clear()
                self.observe_sound()
                await self.auto_sound_step()
            except asyncio.CancelledError:raise
            except Exception as exc:
                # Record bounded, sanitized worker failures; no global banner.
                for key in supplemental.KEYS:self.sound.note(key,"worker failure",type(exc).__name__)
                self.sound_wake.clear()
            # Timed health check handles missed events, reconnects and freshness.
            # Wake promptly for due retries without continually rescanning registries.
            now=time.monotonic()
            delay=10
            ctx=self.sound.context
            if ctx and ctx.connected:
                if now<self.sound.settle_at:delay=min(delay,max(.15,self.sound.settle_at-now))
                else:
                    due=[max(r.due,self.sound_guard.get(k,0)) for k,r in self.sound.records.items()
                         if self.sound.evidence(protocol.BY_KEY[k],self.advertised,self.sound_model)
                         and not self.sound_duplicate(protocol.BY_KEY[k])
                         and supplemental.applicability(protocol.BY_KEY[k],ctx,self.sound_model)[0] is True]
                    if not self.advertised and self.advertisement_attempts<2:due.append(self.advertisement_due)
                    if due:delay=min(delay,max(1,min(due)-now))
            try:await asyncio.wait_for(self.sound_wake.wait(),delay)
            except TimeoutError:pass
    async def auto_sound_step(self):
        ctx=self.sound.context
        now=time.monotonic()
        if not ctx or not ctx.connected or now<self.sound.settle_at or self.lock.locked() or not self.coordinator or self.coordinator.command_lock.locked():return
        receiver=self.receiver;coord=self.coordinator;generation=self.sound.generation
        # Obtain model advertisement once on demand; two bounded attempts on
        # failure, then wait for reconnect or an explicit refresh.
        if not self.advertised and self.advertisement_attempts<2 and now>=self.advertisement_due:
            async with coord.command_lock:
                if self.receiver is not receiver or self.lock.locked():return
                self.advertisement_attempts+=1;self.advertisement_due=now+10
                try:
                    xml=await asyncio.wait_for(receiver.async_get_command("/goform/Deviceinfo.xml"),5)
                    if self.receiver is receiver:self.advertised.update(protocol.parse_advertisement(xml))
                except Exception:pass
            self.runtime.emit()
        for s in supplemental.SOUND:
            # ask_sound rechecks context immediately before and after each real query.
            if self.receiver is not receiver or self.sound.generation!=generation or not self.sound.context.connected or self.lock.locked():break
            if self.sound_duplicate(s) or not self.sound.evidence(s,self.advertised,self.sound_model) or supplemental.applicability(s,self.sound.context,self.sound_model)[0] is not True or not self.sound.due(s,time.monotonic()) or time.monotonic()<self.sound_guard.get(s.key,0):continue
            if coord.command_lock.locked():break
            async with coord.command_lock:
                if self.lock.locked() or self.receiver is not receiver:break
                await self.ask(s)
            await asyncio.sleep(.12)
        # Re-evaluate immediately on any transition that arrived during this batch.
        if self.sound.generation!=generation:self.sound_wake.set()

    def on_telnet(self,zone,event,param):
        if not all(isinstance(x,str) for x in (zone,event,param)): return
        prefix="Z2" if zone=="Zone2" else "Z3" if zone=="Zone3" else ""
        raw=(prefix if prefix and not event.startswith(prefix) else "")+event+param
        now=time.monotonic();changed=False
        for s in protocol.SPECS:
            if s.zone=="Main" and zone in ("Zone2","Zone3"): continue
            if s.zone!="Main" and zone!=s.zone: continue
            value=protocol.decode(s,raw)
            if s.key in supplemental.KEYS:
                if value is not None:
                    record=self.sound.records[s.key]
                    if not record.evidence:
                        record.evidence=True;self.sound_wake.set();changed=True
                    # PS events have no transaction identifier; only a matching
                    # active query in the confirmed generation can verify a value.
                    if self.pending and self.pending[0]==s.key and len(self.pending)>2:
                        pending=self.pending;generation=pending[2]
                        self.observe_sound()
                        if generation==self.sound.generation and self.receiver is pending[3] and not pending[1].done():
                            pending[1].set_result(value)
                        else:self.sound.note(s.key,"rejected","Obsolete or duplicate response")
                    else:
                        self.sound.note(s.key,"skipped","Unsolicited/late response outside query window")
                        # External parameter changes must be re-read, not copied
                        # from a possibly obsolete unsolicited event.
                        if record.phase=="verified" and not same(record.value,value):
                            record.phase="unverified";record.value=None;record.at=None;record.due=now+supplemental.DEBOUNCE
                            self.sound_wake.set();changed=True
                elif self.pending and self.pending[0]==s.key and raw.startswith(s.prefix):
                    self.sound.note(s.key,"rejected","Unrecognized or out-of-range response")
                continue
            if value is not None:
                self.values[s.key]=(value,now);self.events[s.key]=now;changed=True
                if self.pending and self.pending[0]==s.key and not self.pending[1].done():self.pending[1].set_result(value)
        if self.pending and self.pending[0] in protocol.BLOCKS:
            prefix=protocol.BLOCKS[self.pending[0]][3]
            if raw.startswith(prefix) and raw[len(prefix):].strip()!="END" and len(raw)<100 and len(self.blocks.get(self.pending[0],[]))<80:
                self.blocks.setdefault(self.pending[0],[]).append(raw[len(prefix):].strip());changed=True
        if changed:self.runtime.emit()
    def native_caps(self):
        self.targets={};result=[];main=None;mode="";selected_mode=None
        entry=self.entry()
        if not entry:return [],None,""
        base=entry.unique_id or entry.entry_id
        rows=self.entities()
        have_mode=any(e.config_entry_id==entry.entry_id and e.translation_key=="sound_mode" and not e.unique_id.startswith((base+"_zone2",base+"_zone3")) for e in rows)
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
            if key in ("sound_category","sleep_timer"):pages=list(dict.fromkeys(pages+["Remote"]))
            # Per-channel controls associated with exact upstream unique IDs, never infer enabled speakers.
            zone="Zone2" if e.unique_id.startswith(base+"_zone2") else "Zone3" if e.unique_id.startswith(base+"_zone3") else "Main"
            if zone!="Main":pages=["Zones"]
            elif key=="sound_mode" and state and state.state not in UNKNOWN:selected_mode=state.state
            c=build_entity(e,state,label,pages,zone=zone,key=key,risk="sensitive" if key in SENSITIVE else "routine",consequence=SENSITIVE.get(key,""),max_volume=self.config["volume_limit"])
            c.semantic=key
            if e.domain=="number" and e.unique_id.endswith("_volume"):c.group="Source-dependent channel trims"
            # Upstream quick/smart preset state is optimistic and may unexpectedly recall volume.
            if key in ("quick_select","smart_select"):
                c.writable=False;c.detail="Preset recall may change volume; safe verification is not established.";c.pages=list(dict.fromkeys(c.pages+["Remote"]))
            self.targets[c.id]=e;result.append(c)
        return result,main,selected_mode if selected_mode is not None else mode
    def caps(self):
        self.attach()
        result,main,mode=self.native_caps()
        self.sync_sound(result,main,mode)
        # Context invalidation: neither stale mode nor old replies can enable commands.
        signature=(main.state,main.attributes.get("source"),mode,tuple((c.semantic,c.value) for c in result if c.semantic in ("input_signal","audio_format","speaker_preset"))) if main else None
        if signature!=self.context_signature:
            prior=self.context_signature
            # Global monitor/limit are independent of listening mode/source. Drop on power/connection change.
            global_values={k:v for k,v in self.values.items() if k in ("monitor","hardware_limit")} if prior and signature and prior[0] not in (*UNKNOWN,"off","standby") and signature[0] not in (*UNKNOWN,"off","standby") else {}
            self.context_signature=signature;self.values.clear();self.values.update(global_values);self.blocks.clear();self.block_at.clear();self.setup_docs.clear();self.setup_at.clear();self.eq_choices={}
        online=bool(main and main.state not in UNKNOWN and main.state not in ("off","standby"))
        connected=bool(self.receiver and getattr(self.receiver,"telnet_healthy",False) and online)
        now=time.monotonic()
        hardware,at=self.values.get("hardware_limit",(None,0))
        if connected and now-at<120 and hardware in {"-20 dB","-10 dB","0 dB"}:
            for cap in result:
                if cap.zone=="Main" and cap.semantic=="volume":cap.maximum=min(cap.maximum,{"-20 dB":60,"-10 dB":70,"0 dB":80}[hardware])
        native_keys={role(e,self.entry().unique_id or self.entry().entry_id)[0] for e in self.targets.values()} if self.entry() else set()
        self.sound_diagnostics=[]
        for s in protocol.SPECS:
            if s.key in supplemental.KEYS:
                c,diagnostic=self.sound_report(s,now)
                self.sound_diagnostics.append(diagnostic)
                if diagnostic["visible"]:result.append(c)
                continue
            if s.zone!="Main" and not any(c.zone==s.zone for c in result):continue
            if s.key in native_keys and s.key!="quick_recall" or (s.key=="drc" and "drc" in native_keys) or (s.key=="restorer" and "audio_restorer" in native_keys) or (s.key=="dialog_enhancer" and "dialog_enhancer" in native_keys):continue
            value,at=self.values.get(s.key,(None,0))
            c=protocol.describe(s,value,self.advertised,mode,now-at<120,connected)
            # Hide unknown candidates from control pages; Diagnostics still lists them.
            if value is not None or s.key in ("monitor","quick_recall") and s.xml in self.advertised:
                if s.key=="quick_recall":
                    # Recalled presets can contain their own volume; no way to inspect stored volume.
                    c.writable=c.writable and self.config["volume_limit"]==100
                    c.detail="Recall only; saved source, sound mode and possibly volume may change. Disabled when an application limit below 100% is set."
                result.append(c)
                if s.key=="input_mode":
                    result.append(Capability("input_detected","Reported audio input mode",["Overview"],"readout",value,status=c.status,transport=c.transport,evidence=c.evidence,detail="ARC/eARC indicates the receiver’s reported connection, not a separate source."))
        for key,lines in self.blocks.items():
            label,page,_,_=protocol.BLOCKS[key]
            if lines and key not in ("speaker_config","speaker_distances","calibration","crossovers"):result.append(Capability(key,label,[page],"readout"," · ".join(lines),status="available" if connected and now-self.block_at.get(key,0)<120 else "unavailable",evidence="receiver report",transport="Shared Telnet",detail="Read-only receiver report."))
        # Zone advertisements are not an authorization to create another zone entity.
        zones=self.advertised.get("__zones__",{}).get("count",0)
        for z in range(2,min(zones,3)+1):
            name=f"Zone{z}"
            if not any(c.zone==name for c in result):
                result.append(Capability("unconfigured:"+name,name,["Zones","Amplifier settings"],"readout","Not configured in TheFab21",status="unavailable",zone=name,transport="Deviceinfo.xml",evidence="receiver advertised zone count",detail="Enable the supported zone in the underlying integration options, then refresh discovery."))
        result.extend(self.setup_caps(connected))
        scaps,self.speaker_targets=speaker_setup.settings(self.blocks,self.setup_docs,connected and self.config.get("advanced",False))
        for c in scaps:
            target=self.speaker_targets.get(c.id)
            if target and (now-self.block_at.get("speaker_config",0)>120 or now-self.block_at.get(target.block,0)>120 or (target.block in ("crossovers","speaker_distances") and now-self.setup_at.get(("speakers",6 if target.block=="crossovers" else 4),0)>120)):
                c.writable=False;c.detail="Refresh speaker configuration before editing."
            if not connected:c.status="unavailable";c.writable=False
        result.extend(scaps)
        if connected:
            for key,(label,method) in REMOTE.items():
                if callable(getattr(self.receiver,method,None)):
                    result.append(Capability("remote:"+key,label,["Remote"],"button",readable=False,writable=True,status="available",transport="Shared receiver",evidence="upstream API",detail="One-shot action; no hardware acknowledgment."))
        return self.enrich(result)
    def discovery_pages(self):
        pages={s.page for s in protocol.SPECS if s.xml in self.advertised}
        if "HdmiSetup" in self.advertised:pages.add("Video")
        if "GraphicEQ" in self.advertised:pages.add("Equalization")
        if "SpeakerPreset" in self.advertised or "SpeakerAB" in self.advertised:pages.add("Speakers")
        if "Zone2Setup" in self.advertised and any(e.unique_id.endswith("-Zone2") for e in self.targets.values()):pages.add("Zones")
        return pages
    async def ask(self,s):
        if s.key in supplemental.KEYS:
            return await self.ask_sound(s)
        loop=asyncio.get_running_loop();f=loop.create_future();self.pending=(s.key,f)
        try:
            await self.receiver.async_send_telnet_commands(s.query)
            return await asyncio.wait_for(f,1.2)
        except (TimeoutError,OSError):return None
        finally:self.pending=None
    async def ask_sound(self,s):
        self.observe_sound()
        generation=self.sound.generation
        ctx=self.sound.context
        receiver=self.receiver
        if not receiver or not ctx.connected or not self.sound.evidence(s,self.advertised,self.sound_model) or supplemental.applicability(s,ctx,self.sound_model)[0] is not True or self.sound_duplicate(s):
            self.sound.note(s.key,"skipped","Context or connection unavailable; existing HA control preferred when present")
            return None
        # No query issued within transition debounce, even for manually requested reads.
        delay=max(self.sound.settle_at,self.sound_guard.get(s.key,0))-time.monotonic()
        if delay>0:
            await asyncio.sleep(delay)
            self.observe_sound()
            if generation!=self.sound.generation or receiver is not self.receiver:
                self.sound.note(s.key,"rejected","Context changed before dispatch")
                return None
        f=asyncio.get_running_loop().create_future()
        pending=(s.key,f,generation,receiver)
        self.pending=pending;self.sound.sent(s.key);self.runtime.emit()
        try:
            await asyncio.wait_for(receiver.async_send_telnet_commands(s.query),3.5)
            value=await asyncio.wait_for(f,1.2)
            self.observe_sound()
            if receiver is not self.receiver or generation!=self.sound.generation or value is None:
                self.sound.note(s.key,"rejected","Obsolete context response")
                return None
            self.sound.answered(s.key,value,generation,time.monotonic())
            return value
        except asyncio.CancelledError:
            self.sound.failed(s.key,generation,"cancelled",time.monotonic())
            raise
        except Exception as exc:
            self.sound_guard[s.key]=time.monotonic()+2
            self.sound.failed(s.key,generation,"timeout" if isinstance(exc,TimeoutError) else type(exc).__name__,time.monotonic())
            return None
        finally:
            if self.pending is pending:self.pending=None
            if not f.done():f.cancel()
            self.runtime.emit()
    async def ask_block(self,key):
        self.blocks[key]=[];self.block_at.pop(key,None)
        _,_,query,_=protocol.BLOCKS[key]
        self.pending=(key,asyncio.get_running_loop().create_future())
        try:
            await self.receiver.async_send_telnet_commands(query)
            await asyncio.sleep(.9)
            if self.blocks[key]:self.block_at[key]=time.monotonic()
        finally:self.pending=None
    async def refresh(self,page=None,channel=None):
        self.caps()
        if not self.receiver or not getattr(self.receiver,"telnet_healthy",False):
            self.refresh_report={"connection":"Shared receiver connection unavailable; Home Assistant entity state remains usable."}
            return
        if time.monotonic()-self.last_refresh<3:raise Invalid("Please wait before refreshing receiver capabilities again.")
        self.last_refresh=time.monotonic()
        start=time.monotonic();receiver=self.receiver;coord=self.coordinator
        self.refresh_report={"connection":"Shared connection available","optional_missing":[],"responded":[],"errors":[],"timestamp":time.time()}
        async with coord.command_lock:
            if not self.advertised or page in (None,"Overview","Amplifier settings"):
                try:
                    xml=await asyncio.wait_for(receiver.async_get_command("/goform/Deviceinfo.xml"),5)
                    self.advertised.update(protocol.parse_advertisement(xml))
                except Exception as exc:self.refresh_report["errors"].append({"operation":"Deviceinfo","error":type(exc).__name__,"timestamp":time.time(),"retry":"on explicit refresh"})
            # Only query advertised or known sibling-response scalar capabilities, sequentially.
            _,main,mode=self.native_caps()
            if not main or main.state in (*UNKNOWN,"off","standby"):return
            for s in protocol.SPECS:
                if page not in (None,"Amplifier settings") and s.page!=page and not (page=="Remote" and s.key=="monitor") and not (page=="Overview" and s.key=="hardware_limit"):continue
                if s.zone!="Main" and not any(c.zone==s.zone for c in self.native_caps()[0]):continue
                if s.key in supplemental.KEYS:
                    self.observe_sound()
                    if self.sound_duplicate(s) or supplemental.applicability(s,self.sound.context,self.sound_model)[0] is not True:
                        self.sound.note(s.key,"skipped","Not applicable or existing HA control preferred");continue
                elif s.context and not any(x in mode.upper() for x in s.context):continue
                if s.xml not in self.advertised and not (s.key in supplemental.KEYS and self.sound.evidence(s,self.advertised,self.sound_model)) and s.key not in {"input_mode","dimmer","center_spread","neural","virtualizer","cinema_eq","loudness","lfc","monitor","hdmi_audio","quick_recall","hardware_limit"}:continue
                if self.receiver is not receiver:break
                try:
                    if s.key in supplemental.KEYS:self.sound.records[s.key].attempts=0
                    value=await self.ask(s)
                    self.refresh_report["responded" if value is not None else "optional_missing"].append(s.key)
                    if value is None:self.refresh_report["errors"].append({"operation":s.key,"error":"No response","timestamp":time.time(),"retry":"on explicit refresh"})
                except Exception as exc:
                    self.refresh_report["optional_missing"].append(s.key);self.refresh_report["errors"].append({"operation":s.key,"error":type(exc).__name__,"timestamp":time.time(),"retry":"on explicit refresh"})
                    if not getattr(receiver,"telnet_healthy",False):break
                await asyncio.sleep(.12)
            # bounded multiline read-only reports, only on explicit refresh
            for key,(_,block_page,query,_) in protocol.BLOCKS.items():
                if page not in (None,"Amplifier settings",block_page):continue
                if self.receiver is not receiver:break
                try:await self.ask_block(key)
                except Exception:break
            if page in ("Video","Equalization","Speakers","Overview","Amplifier settings","Sound"):
                await self.setup_refresh(page,channel)
        self.latency=round(time.monotonic()-start,2)
    async def setup_request(self,section,index,*,channel=None,payload=None):
        """Reuse HA HTTP client; only fixed endpoints on the enrolled local IP.
        No extra polling, redirects, retries, credentials or arbitrary paths.
        """
        from homeassistant.helpers.httpx_client import get_async_client
        if section not in setup_api.READS or index not in setup_api.READS[section]:raise Invalid("Unsupported setup request.")
        if payload is not None and (index not in setup_api.WRITES.get(section,set()) or len(payload)>8192):raise Invalid("Unsupported setup write.")
        if channel is not None and (section,index)!=("audio",10):raise Invalid("Invalid channel query.")
        r=self.receiver
        if not r or not getattr(r,"telnet_healthy",False):raise Invalid("Receiver unavailable.")
        host=setup_api.local_host(r.host)
        params={"type":index}
        if channel is not None:
            if type(channel) is not int or not 0<=channel<32:raise Invalid("Invalid equalizer channel.")
            params.update(opt1=channel,opt2=0)
        if payload is not None:params["data"]=payload
        delay=.65-(time.monotonic()-self.last_http)
        if delay>0:await asyncio.sleep(delay)
        if self.receiver is not r or not self.entry():raise Invalid("Receiver binding changed.")
        self.last_http=time.monotonic()
        client=get_async_client(self.hass)
        action="set_config" if payload is not None else "get_config"
        url=f"http://{host}:11080/ajax/{section}/{action}"
        async with client.stream("GET",url,params=params,timeout=3.0,follow_redirects=False) as response:
            response.raise_for_status()
            data=bytearray()
            async for chunk in response.aiter_bytes():
                data.extend(chunk)
                if len(data)>setup_api.MAX_XML:raise Invalid("Setup response too large.")
        if payload is not None:return
        doc=setup_api.document(data.decode("utf-8"))
        self.setup_docs[(section,index)]=doc;self.setup_at[(section,index)]=time.monotonic()
        return doc

    async def setup_refresh(self,page,channel=None):
        groups={"Video":[("video",i) for i in (1,3,4,7,11,14)],"Equalization":[("audio",i) for i in (1,9,10)],
                "Speakers":[("speakers",i) for i in (1,4,6,15,17)],"Overview":[("globals",7)],
                "Amplifier settings":[("general",12),("globals",7)]}
        for section,index in groups.get(page,[]):
            try:
                if (section,index)==("audio",10):
                    root=await self.setup_request(section,index,channel=channel)
                    curve=setup_api.eq_curve(root)
                    self.eq_choices=curve.channels if curve else {}
                    self.eq_channel=curve.channel if curve else None
                    if channel is not None and self.eq_channel!=channel:raise Invalid("Receiver did not report requested EQ channel.")
                else:await self.setup_request(section,index)
            except Exception:
                self.setup_at.pop((section,index),None)
                if (section,index)==("audio",10):self.eq_choices={};self.eq_channel=None

    def setup_caps(self,connected):
        now=time.monotonic()
        # Keep previous readouts visible after a timeout; never enable stale writes.
        allow=bool(connected and self.config.get("advanced",False))
        docs=self.setup_docs
        targets=setup_api.video_settings(docs,allow and now-self.setup_at.get(("video",1),0)<120)
        self.setup_targets=targets
        result=[]
        for s in targets.values():
            c=s.capability
            if now-self.setup_at.get((s.section,s.index),0)>120:
                c.writable=False;c.detail="Refresh required before editing."
            result.append(c)
        curve,eq=setup_api.eq_settings(docs,allow and all(now-self.setup_at.get(("audio",i),0)<120 for i in (1,9,10)))
        result.extend(eq)
        result.extend(setup_api.speaker_reports(docs))
        for c in setup_api.reported_source_rows(docs):
            # Skip zone source lists unless the integration has that zone enrolled.
            if c.zone=="Main" or any(e.unique_id.endswith("-"+c.zone) for e in self.targets.values()):result.append(c)
        doc=docs.get(("general",12))
        if doc is not None and doc.tag=="Information":
            for tag,label in (("Version","Receiver firmware"),("DTSVersion","DTS firmware")):
                v=doc.findtext("Firmware/"+tag)
                if v:result.append(Capability("web:firmware:"+tag,label,["Amplifier settings"],"readout",v[:80],status="available",transport="Local setup API",evidence="receiver setup report"))
        for c in result:
            if not connected:
                c.status="unavailable";c.writable=False
            elif not self.config.get("advanced") and c.kind!="readout":c.detail="Enable advanced controls in Amplifier settings, then refresh."
        return result

    async def setup_send(self,c,value):
        if not self.config.get("advanced"):raise Invalid("Advanced controls are disabled.")
        if c.id.startswith("eq:"):
            _,channel,tag=c.id.split(":")
            if not channel.isdecimal() or tag not in setup_api.EQ_TAGS:raise Invalid("Invalid EQ band.")
            ch=int(channel)
            await self.setup_request("audio",1)
            await self.setup_request("audio",9)
            await self.setup_request("audio",10,channel=ch)
            old,controls=setup_api.eq_settings(self.setup_docs,True)
            current=next((x for x in controls if x.id==c.id),None)
            if not current or not old or old.channel!=ch or not same(current.value,c.value):raise Invalid("Equalizer context changed; refresh again.")
            current.validate(value)
            bands=dict(old.bands);bands[tag]=value
            self.snapshots[c.id]=c.value
            await self.setup_request("audio",10,payload=old.payload(bands))
            await asyncio.sleep(.8)
            doc=await self.setup_request("audio",10,channel=ch);after=setup_api.eq_curve(doc)
            return "receiver reported complete EQ curve" if after and after.channel==ch and after.bands==bands else "unconfirmed — EQ readback differs"
        s=self.setup_targets.get(c.id)
        if not s:raise Invalid("Setting is no longer available.")
        await self.setup_request(s.section,1)
        await self.setup_request(s.section,s.index)
        current=setup_api.video_settings(self.setup_docs,True).get(c.id)
        if not current or not same(current.capability.value,c.value):raise Invalid("Setting changed; refresh and review again.")
        payload=current.payload(value)
        self.snapshots[c.id]=c.value
        await self.setup_request(s.section,s.index,payload=payload)
        await asyncio.sleep(.8)
        await self.setup_request(s.section,s.index)
        after=setup_api.video_settings(self.setup_docs,True).get(c.id)
        return "receiver reported requested value" if after and same(after.capability.value,value) else "unconfirmed — setup readback differs"

    async def send(self,c,value,context):
        if c.id in self.targets:
            if c.risk=="sensitive":self.snapshots[c.id]=c.value
            return await self.native_send(c,value,context)
        self.attach()
        r=self.receiver
        if not r or not getattr(r,"telnet_healthy",False):raise Invalid("Shared receiver connection is unavailable.")
        async with self.coordinator.command_lock:
            if c.id.startswith("speaker:"):
                target=self.speaker_targets.get(c.id)
                if not target or not self.config.get("advanced"):raise Invalid("Speaker setting is unavailable.")
                await self.ask_block("speaker_config")
                if target.block=="crossovers":await self.setup_request("speakers",6)
                elif target.block=="speaker_distances":await self.setup_request("speakers",4)
                await self.ask_block(target.block)
                _,targets=speaker_setup.settings(self.blocks,self.setup_docs,True)
                actual=targets.get(c.id)
                if not actual or not same(actual.cap.value,c.value):raise Invalid("Speaker configuration changed; refresh and review again.")
                command=actual.wire(value)
                self.snapshots[c.id]=c.value
                await r.async_send_telnet_commands(command)
                self.awaiting(c)
                await asyncio.sleep(.25)
                await self.ask_block(target.block)
                _,targets=speaker_setup.settings(self.blocks,self.setup_docs,True)
                reported=targets.get(c.id)
                return "receiver reported requested calibration value" if reported and same(reported.cap.value,value,c.step) else "unconfirmed — calibration readback differs"
            if c.id.startswith(("web:","eq:")):
                return await self.setup_send(c,value)
            if c.id.startswith("remote:"):
                method=REMOTE.get(c.id.split(":")[1])
                if not method:raise Invalid("Unknown remote action.")
                await getattr(r,method[1])()
                return "sent — one-shot action, no readback"
            s=protocol.BY_KEY.get(c.id)
            if not s:raise Invalid("Unknown control.")
            actual=next((x for x in self.caps() if x.id==c.id),None)
            if actual is None or not same(actual.value,c.value):raise Invalid("Capability changed. Refresh and review again.")
            generation=self.sound.generation if s.key in supplemental.KEYS else None
            reported_before=await self.ask(s)
            if generation is not None and generation!=self.sound.generation:raise Invalid("Receiver context changed; refresh again.")
            if not same(reported_before,actual.value,actual.step):raise Invalid("Receiver state changed or is unconfirmed. Refresh again.")
            actual=next((x for x in self.caps() if x.id==c.id),None)
            if not actual or not actual.writable or not same(actual.value,c.value):raise Invalid("Receiver context changed; refresh again.")
            command=protocol.encode(s,actual,value)
            if c.risk=="sensitive":self.snapshots[c.id]=c.value
            await r.async_send_telnet_commands(command)
            self.awaiting(c)
            await asyncio.sleep(.25)
            reported=await self.ask(s)
            return "receiver reported requested value" if (generation is None or generation==self.sound.generation) and same(reported,value,c.step) else "unconfirmed — receiver did not report requested value"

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
    async def refresh(self,page=None,channel=None):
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
            result.append(Capability(c["id"],c["label"],[c["page"]]+(["Remote"] if c["page"]=="Overview" and c["id"] in ("power","volume","mute","source") else []),c["kind"],value,writable=bool(online and dep_ok and c.get("command_topic") and not retained),status="available" if online and dep_ok else "unavailable",evidence="MQTT state report",transport="HA MQTT subscription",options=c.get("options",[]),minimum=c.get("minimum"),maximum=maximum,step=c.get("step"),unit=c.get("unit",""),risk=c["risk"],consequence=c.get("consequence",""),semantic=c["id"] if c["id"] in ("power","volume","mute","source","sound_mode","sound_category") else "",detail="Retained value; waiting for fresh report." if retained else ""))
        return self.enrich(result)
    async def send(self,c,value,context):
        from homeassistant.components import mqtt
        spec=next(x for x in self.config["profile"]["controls"] if x["id"]==c.id)
        at=time.monotonic()
        await mqtt.async_publish(self.hass,spec["command_topic"],mqtt_encode(spec,value),qos=1,retain=False)
        self.awaiting(c)
        end=at+6
        while time.monotonic()<end:
            v,t,retained=self.values.get(c.id,(None,0,True))
            if t>at and not retained and same(v,value,c.step):return "matching fresh MQTT state"
            await asyncio.sleep(.2)
        return "unconfirmed — no matching fresh MQTT state"
