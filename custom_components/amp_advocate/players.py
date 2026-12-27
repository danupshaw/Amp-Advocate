"""Registry-backed player identity and presentation, independent of Crescendo.

Only exact registry references can be commanded. Device grouping is presentation
metadata, never an instruction to route an action to another entity.
"""
import hashlib
import json
import math
import re
from datetime import datetime
from .entities import entity_ref, stable_id, hardware_volume_limit
from .model import Invalid, UNKNOWN
from .artwork import artwork_sources, artwork_key

PLATFORMS={"wiim":"WiiM","music_assistant":"Music Assistant","apple_tv":"Apple TV",
           "alexa_media":"Alexa Media Player","alexa_devices":"Alexa Devices",
           "denon_marantz_avr":"Denon / Marantz","linkplay":"Linkplay","cast":"Google Cast",
           "group":"Home Assistant Group","mqtt":"MQTT","universal":"Universal"}
def finite(value,lo=0,hi=1e12):
    return float(value) if type(value) in (int,float) and math.isfinite(value) and lo<=value<=hi else None

def is_group(e,d,attrs):
    model=str(getattr(d,"model","") or "").casefold()
    return bool(e.platform=="group" or re.search(r"\b(?:speaker|media|multiroom|multi-room) group\b",model) or model=="group" or attrs.get("is_group") is True)

def identity_tokens(e,d,group):
    # Cross-platform aliases are restricted to recognized provider namespaces
    # and verified MAC/UUID syntax; never use the friendly name as identity.
    tokens=set()
    if d:
        tokens.add("device:"+d.id)
        for kind,value in getattr(d,"connections",()) or ():
            clean=re.sub("[^0-9a-f]","",str(value).lower())
            if kind=="mac" and len(clean)==12:tokens.add("mac:"+clean)
        for platform,value in getattr(d,"identifiers",()) or ():
            value=str(value)
            if platform=="wiim" and re.fullmatch(r"uuid:[0-9a-fA-F-]{36}",value):tokens.add("wiim:"+value.lower())
            elif platform=="music_assistant":
                if re.fullmatch(r"wiim_uuid:[0-9a-fA-F-]{36}",value):tokens.add("wiim:"+value[5:].lower())
                if (str(getattr(d,"manufacturer","")).casefold()=="airplay" and re.fullmatch(r"ap[0-9a-fA-F]{12}",value)):
                    tokens.add("mac:"+value[2:].lower())
            tokens.add("identifier:"+str(platform)+":"+value)
    if not tokens:tokens.add("entity:"+stable_id(e))
    return {("group:" if group else "individual:")+token for token in tokens}

def name_for(e,d,state):
    return str((state.attributes.get("friendly_name") if state else None) or getattr(e,"name",None) or getattr(d,"name_by_user",None) or getattr(d,"name",None) or getattr(e,"original_name",None) or e.entity_id)

def inventory(entries,device_for,state_for):
    rows=[]
    for e in entries:
        if e.domain!="media_player" or e.disabled_by:continue
        d=device_for(e.device_id) if e.device_id else None
        if d and getattr(d,"disabled_by",None):continue
        s=state_for(e.entity_id);attrs=s.attributes if s else {}
        group=is_group(e,d,attrs);name=name_for(e,d,s)
        rows.append({"ref":entity_ref(e),"id":stable_id(e),"name":name,"platform":e.platform,
                     "integration":PLATFORMS.get(e.platform,e.platform.replace("_"," ").title()),
                     "model":str(getattr(d,"model","") or ""),"entity":e.entity_id,"device_id":e.device_id,
                     "group":group,"available":bool(s and s.state not in UNKNOWN),
                     "tokens":identity_tokens(e,d,group)})
    # Union only when stable, typed identity evidence overlaps. Group entities
    # never union with individual members, including via a shared device row.
    for i,row in enumerate(rows):
        for j in range(i):
            if row["tokens"] & rows[j]["tokens"]:
                merged=row["tokens"] | rows[j]["tokens"]
                # Transitive closure for devices with several representations.
                for other in rows[:i+1]:
                    if other["tokens"] & merged:merged|=other["tokens"]
                for other in rows[:i+1]:
                    if other["tokens"] & merged:other["tokens"]=merged
    for row in rows:
        row["identity"]=hashlib.sha256(json.dumps(sorted(row.pop("tokens"))).encode()).hexdigest()[:20]
    counts={}
    for row in rows:counts[row["identity"]]=counts.get(row["identity"],0)+1
    for row in rows:row["alternatives"]=counts[row["identity"]]
    return sorted(rows,key=lambda r:(r["name"].casefold(),r["integration"],r["entity"]))

def presentation(e,d,state):
    from homeassistant.components.media_player import MediaPlayerEntityFeature as F
    a=state.attributes if state else {};status=state.state if state else "unavailable"
    available=status not in UNKNOWN
    features=a.get("supported_features",0)
    if not isinstance(features,int) or isinstance(features,bool):features=0
    mapping={"play":"PLAY","pause":"PAUSE","next":"NEXT_TRACK","previous":"PREVIOUS_TRACK","stop":"STOP",
             "shuffle":"SHUFFLE_SET","repeat":"REPEAT_SET","seek":"SEEK","volume":"VOLUME_SET","mute":"VOLUME_MUTE",
             "on":"TURN_ON","off":"TURN_OFF"}
    caps=[k for k,v in mapping.items() if available and features & getattr(F,v,0)]
    volume=finite(a.get("volume_level"),0,1);muted=a.get("is_volume_muted")
    if type(muted) is not bool:muted=None
    if volume is None:caps=[k for k in caps if k!="volume"]
    if muted is None:caps=[k for k in caps if k!="mute"]
    shuffle=a.get("shuffle");repeat=a.get("repeat")
    if type(shuffle) is not bool:caps=[k for k in caps if k!="shuffle"]
    if repeat not in ("off","all","one"):caps=[k for k in caps if k!="repeat"]
    position=finite(a.get("media_position"));duration=finite(a.get("media_duration"))
    if position is None or duration is None or duration<=0:caps=[k for k in caps if k!="seek"]
    updated=a.get("media_position_updated_at");position_at=None
    try:
        if isinstance(updated,str):updated=datetime.fromisoformat(updated.replace("Z","+00:00"))
        if isinstance(updated,datetime) and updated.tzinfo:position_at=updated.timestamp()
    except (ValueError,OverflowError,OSError):pass
    inactive=status in ("off","standby","unavailable","unknown")
    if inactive:
        caps=[k for k in caps if k=="on"]
        volume=muted=shuffle=repeat=position=duration=position_at=None
    sources=[] if inactive else artwork_sources(a)
    art=sources[0] if sources else None
    group=is_group(e,d,a)
    return {"id":stable_id(e),"ref":entity_ref(e),"name":name_for(e,d,state),"state":status,"available":available,
            "icon":"speakers" if group else "tv" if (a.get("device_class")=="tv" or e.platform=="apple_tv") else "speaker",
            "group":group,"groupType":"Speaker group" if group else None,
            "integration":PLATFORMS.get(e.platform,e.platform.replace("_"," ").title()),
            "title":None if inactive else a.get("media_title"),"artist":None if inactive else a.get("media_artist"),"album":None if inactive else a.get("media_album_name"),
            "source":None if inactive else a.get("source"),"artwork":art,"artwork_sources":sources,"artwork_key":artwork_key(e.entity_id,a,sources),"position":position,"duration":duration,"position_at":position_at,
            "volume":volume,"maximum":hardware_volume_limit(state),"volume_status":"known" if volume is not None and available else "unavailable" if not available else "unknown",
            "muted":muted,"shuffle":shuffle,"repeat":repeat,"caps":caps}

def action_plan(p,action,value):
    """Validate typed, explicit commands and return HA service, payload, proof predicate."""
    if not p.get("available") or action not in p.get("caps",[]):raise Invalid("Playback control is unavailable.")
    if action=="volume":
        if finite(value,0,p["maximum"]) is None:raise Invalid("Volume exceeds the player limit.")
        return "volume_set",{"volume_level":value/100},lambda q:q.get("volume") is not None and abs(q["volume"]-value/100)<=.011
    if action=="mute" and type(value) is bool:return "volume_mute",{"is_volume_muted":value},lambda q:q.get("muted") is value
    if action=="shuffle" and type(value) is bool:return "shuffle_set",{"shuffle":value},lambda q:q.get("shuffle") is value
    if action=="repeat" and value in ("off","all","one"):return "repeat_set",{"repeat":value},lambda q:q.get("repeat")==value
    if action=="seek" and p.get("duration") is not None and finite(value,0,p["duration"]) is not None:
        return "media_seek",{"seek_position":value},lambda q:q.get("position") is not None and abs(q["position"]-value)<=3
    if action in ("next","previous"):return "media_"+action+"_track",{},None
    if action in ("play","pause","stop","on","off"):
        svc={"play":"media_play","pause":"media_pause","stop":"media_stop","on":"turn_on","off":"turn_off"}[action]
        states={"play":("playing",),"pause":("paused",),"stop":("idle","off","standby"),"on":("on","idle","playing","paused","buffering"),"off":("off","standby")}[action]
        return svc,{},lambda q:q["state"] in states
    raise Invalid("Invalid player action or value.")
