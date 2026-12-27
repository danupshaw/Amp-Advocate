"""HA registry-backed controls; never use entity-name matching for device identity."""
import hashlib
import json
from .model import Capability, UNKNOWN, Invalid
FAB="denon_marantz_avr"
def fingerprint(device, domain):
    ids=sorted([list(x) for x in device.identifiers if x[0]==domain])
    if not ids: return None
    return hashlib.sha256(json.dumps(ids,sort_keys=True).encode()).hexdigest()
def entity_ref(e):
    return {"platform":e.platform,"unique_id":e.unique_id,"domain":e.domain}
def stable_id(e):
    return hashlib.sha256(json.dumps(entity_ref(e),sort_keys=True).encode()).hexdigest()[:24]
def resolve_ref(entries, ref):
    matches=[e for e in entries if entity_ref(e)==ref and not e.disabled_by]
    return matches[0] if len(matches)==1 else None

# Keys are upstream translation keys, not display names or local entity IDs.
EQ={"dynamic_eq","dynamic_volume","reference_level_offset","multi_eq","graphic_eq","dirac_live","refresh_audyssey"}
SOUND={"dialog_enhancer","mdax","audio_restorer","drc","sound_category","sound_mode"}
VIDEO={"audio_delay","video_input","video_signal","hdr","allm","qft"}
SPEAK={"speaker_preset"}
OVERVIEW={"sound_category","sound_mode","speaker_preset","quick_select","smart_select","audio_format","input_signal","active_speakers","decoded_mode"}
READONLY_ACTIONS={"recover_audio","refresh_audyssey"}  # no power-cycling action or unverified momentary result
SENSITIVE={"speaker_preset":"Switching speaker presets can change calibration and routing.",
           "quick_select":"Recalls a saved configuration, potentially including volume and source.",
           "smart_select":"Recalls a saved configuration, potentially including volume and source.",
           "bt_output_mode":"Changes amplifier speaker output routing.",
           "bt_transmitter":"May change audio output routing."}
def role(e, base=""):
    key=e.translation_key or ""
    suffix=e.unique_id[len(base):].lstrip("_") if base and e.unique_id.startswith(base) else ""
    key=key or suffix
    if key in EQ: page="Equalization"
    elif key in SOUND: page="Sound"
    elif key in VIDEO: page="Video"
    elif key in SPEAK or (e.domain=="number" and suffix.endswith("_volume")): page="Speakers"
    elif key in {"sleep_timer"}: page="Overview"
    elif e.domain in {"sensor","binary_sensor"}: page="Amplifier settings"
    else: page="Overview"
    return key,page
def build_entity(e,state,label,pages,*,zone="Main",risk="routine",consequence="",key=None,max_volume=100):
    kind={"switch":"toggle","binary_sensor":"readout","select":"select","number":"number","button":"button"}.get(e.domain,"readout")
    attrs=state.attributes if state else {}
    value=state.state if state and state.state not in UNKNOWN else None
    if kind=="button": value=None
    if kind=="toggle": value=value=="on" if value in ("on","off") else None
    if kind=="number":
        try: value=float(value)
        except (TypeError,ValueError): value=None
    opts=list(attrs.get("options",[])) if kind=="select" else []
    lo=attrs.get("min");hi=attrs.get("max");step=attrs.get("step")
    if kind=="number" and any(x is None for x in (lo,hi,step)): value=None
    if kind=="number" and key and "volume" in key and attrs.get("unit_of_measurement")=="%": hi=min(hi,max_volume) if hi is not None else None
    online=state is not None and state.state!="unavailable"
    return Capability(stable_id(e),label,pages,kind,value,readable=kind!="button",writable=online and (value is not None or kind=="button") and kind!="readout" and (kind!="select" or bool(opts)),status="available" if online and (value is not None or kind=="button") else "unavailable",
      options=opts,minimum=lo,maximum=hi,step=step,unit=attrs.get("unit_of_measurement","") or "",zone=zone,
      risk=risk,consequence=consequence,detail="Home Assistant reported state; not independent hardware verification.")
def hardware_volume_limit(state):
    attrs=state.attributes if state else {}
    # HA media_player volume-level attributes are normalized to 0..1.
    v=attrs.get("max_volume_level")
    return v*100 if type(v) in (int,float) and 0<=v<=1 else 100

def media_caps(e,state,zone,max_volume):
    a=state.attributes if state else {}; online=state is not None and state.state not in UNKNOWN; features=a.get("supported_features",0)
    from homeassistant.components.media_player import MediaPlayerEntityFeature as F
    eid=stable_id(e)
    p=["Overview"] if zone=="Main" else ["Zones"]
    def c(k,label,kind,value,flag,**kwargs):
        return Capability(eid+":"+k,label,p,kind,value,writable=bool(online and features&flag),status="available" if online else "unavailable",zone=zone,semantic=k,**kwargs)
    v=a.get("volume_level")
    result=[c("power","Power","toggle",state.state not in ("off","standby") if online else None,F.TURN_ON|F.TURN_OFF),
            c("volume","Master volume" if zone=="Main" else "Volume","number",round(v*100,2) if isinstance(v,(float,int)) else None,F.VOLUME_SET,minimum=0,maximum=min(max_volume,hardware_volume_limit(state)),step=.5,unit="%"),
            c("mute","Mute","toggle",a.get("is_volume_muted"),F.VOLUME_MUTE),
            c("source","Input Source","select",a.get("source"),F.SELECT_SOURCE,options=list(a.get("source_list") or []))]
    if zone=="Main":
        for cap in result:cap.pages=["Overview","Remote"]
        result[-1].pages=["Overview","Remote"]
        # Prefer the upstream context-sensitive select entity when available.
        result.append(c("sound","Sound Mode","select",a.get("sound_mode"),F.SELECT_SOUND_MODE,options=list(a.get("sound_mode_list") or [])))
        result[-1].pages=["Overview","Sound"]
    for x in result:
        if x.kind=="select" and not x.options: x.writable=False
        if x.value is None and x.id.split(":")[-1]!="source": x.writable=False
    if not (features&F.TURN_ON and features&F.TURN_OFF): result[0].writable=False
    return result

def native_action(e,cap,value):
    d=e.domain
    key=cap.id.split(":")[-1]
    if d=="media_player":
        service,params={"power":("turn_on" if value else "turn_off",{}),"volume":("volume_set",{"volume_level":value/100 if key=="volume" else 0}),
          "mute":("volume_mute",{"is_volume_muted":value}),"source":("select_source",{"source":value}),"sound":("select_sound_mode",{"sound_mode":value})}[key]
    elif d=="switch": service,params=("turn_on" if value else "turn_off"),{}
    elif d=="number": service,params="set_value",{"value":value}
    elif d=="select": service,params="select_option",{"option":value}
    elif d=="button": service,params="press",{}
    elif d=="text" and cap.semantic=="wrap_timer" and type(value) in (int,float) and 15<=value<=10080 and value%15==0:service,params="set_value",{"value":f"{int(value)} minutes"}
    else: raise Invalid("Entity is read-only.")
    return d,service,{"entity_id":e.entity_id,**params}
