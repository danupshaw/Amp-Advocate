"""Bounded declarative profiles. No Jinja, dynamic topics, scripts or retain writes."""
import json
import math
import re
from .model import Invalid, PAGES, text_value
ID=re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
TOPIC=re.compile(r"^[a-zA-Z0-9_./-]{1,200}$")
def topic(value,prefix):
    if not isinstance(value,str) or not TOPIC.fullmatch(value) or not value.startswith(prefix+"/") or "//" in value or any(x in (".","..") for x in value.split("/")):
        raise Invalid("Topic must be an exact topic inside the amplifier namespace.")
    return value
def validate_profile(profile):
    if not isinstance(profile,dict) or set(profile)-{"namespace","controls","availability_topic","available_payload","stale_after"}: raise Invalid("Invalid MQTT profile fields.")
    prefix=profile.get("namespace","")
    if not isinstance(prefix,str) or not TOPIC.fullmatch(prefix) or prefix.split("/",1)[0] in ("homeassistant","zigbee2mqtt") or prefix.startswith(("/","$")) or prefix.endswith("/") or "//" in prefix or any(x in (".","..") for x in prefix.split("/")):
        raise Invalid("Use a dedicated amplifier namespace, such as audio/amplifier.")
    controls=profile.get("controls")
    if not isinstance(controls,list) or not 1<=len(controls)<=80: raise Invalid("Provide 1–80 controls.")
    seen=set();commands=set(); states=set(); clean=[]
    for c in controls:
        if not isinstance(c,dict) or set(c)-{"id","label","page","kind","state_topic","command_topic","state_key","command_key","options","minimum","maximum","step","unit","risk","consequence","true_payload","false_payload","scale","offset","when"}: raise Invalid("Invalid control mapping.")
        i=c.get("id")
        if not isinstance(i,str) or not ID.fullmatch(i) or i in seen: raise Invalid("Control IDs must be unique.")
        seen.add(i); kind=c.get("kind")
        if kind not in ("number","select","toggle","readout"): raise Invalid("Invalid control type.")
        if c.get("page") not in PAGES[:-1]: raise Invalid("Invalid page.")
        label=text_value(c.get("label")); st=topic(c.get("state_topic"),prefix); states.add(st)
        cmd=c.get("command_topic")
        if cmd is not None:
            cmd=topic(cmd,prefix)
            if cmd in commands or cmd==st or kind=="readout": raise Invalid("Command topics must be separate and unique.")
            commands.add(cmd)
        for k in ("state_key","command_key"):
            if k in c and (not isinstance(c[k],str) or not ID.fullmatch(c[k])): raise Invalid("JSON key must be a simple key.")
        if kind=="number":
            for k in ("minimum","maximum","step"):
                if type(c.get(k)) not in (int,float) or not math.isfinite(c[k]): raise Invalid("Invalid number bounds.")
            if not c["minimum"]<c["maximum"] or c["step"]<=0 or not math.isfinite(c["maximum"]-c["minimum"]) or not math.isfinite((c["maximum"]-c["minimum"])/c["step"]): raise Invalid("Invalid number bounds.")
        if kind=="select":
            o=c.get("options")
            if not isinstance(o,list) or not 1<=len(o)<=60 or len(set(map(str,o)))!=len(o): raise Invalid("Provide unique options.")
            for v in o: text_value(v)
        for k,default in (("scale",1),("offset",0)):
            v=c.get(k,default)
            if type(v) not in (int,float) or not math.isfinite(v) or (k=="scale" and v==0): raise Invalid("Invalid numeric conversion.")
        for k in ("true_payload","false_payload","unit","consequence"):
            if k in c: text_value(c[k],200)
        if kind=="toggle" and c.get("true_payload","ON")==c.get("false_payload","OFF"): raise Invalid("Toggle values must differ.")
        risk=c.get("risk","sensitive" if cmd else "routine")
        if risk not in ("routine","sensitive"): raise Invalid("Destructive operations are not supported.")
        if risk=="sensitive" and cmd and not c.get("consequence"): raise Invalid("Describe the consequence of this sensitive control.")
        w=c.get("when")
        if w is not None and (not isinstance(w,dict) or set(w)!={"id","equals"} or not isinstance(w["id"],str) or type(w["equals"]) not in (str,bool,int,float)): raise Invalid("Invalid contextual condition.")
        clean.append({**c,"label":label,"risk":risk,"state_topic":st,**({"command_topic":cmd} if cmd else {})})
    if states&commands: raise Invalid("State and command topics must never overlap.")
    for c in clean:
        if c.get("when") and (c["when"]["id"] not in seen or c["when"]["id"]==c["id"]): raise Invalid("Invalid contextual dependency.")
    a=profile.get("availability_topic")
    if a:
        topic(a,prefix)
        if a in commands: raise Invalid("Availability cannot be a command topic.")
    stale=profile.get("stale_after",300)
    if type(stale) is not int or not 15<=stale<=86400: raise Invalid("State timeout must be 15–86400 seconds.")
    return {**profile,"controls":clean,"stale_after":stale,"available_payload":text_value(profile.get("available_payload","online"))}

def decode(c,payload):
    if not isinstance(payload,str) or len(payload)>4096: return None
    try:
        x=json.loads(payload)[c["state_key"]] if c.get("state_key") else payload
        kind=c["kind"]
        if kind=="toggle": return True if str(x)==c.get("true_payload","ON") else False if str(x)==c.get("false_payload","OFF") else None
        if kind=="number":
            if isinstance(x,bool):return None
            n=float(x)*c.get("scale",1)+c.get("offset",0)
            return n if math.isfinite(n) and c["minimum"]<=n<=c["maximum"] else None
        if kind=="select": return x if x in c["options"] else None
        return str(x)[:200] if isinstance(x,(bool,int,float,str)) else None
    except (ValueError,TypeError,KeyError,IndexError,OverflowError): return None

def encode(c,value):
    if c["kind"]=="toggle": x=c.get("true_payload","ON") if value else c.get("false_payload","OFF")
    elif c["kind"]=="number":
        try:x=(value-c.get("offset",0))/c.get("scale",1)
        except (OverflowError,ZeroDivisionError):raise Invalid("Numeric conversion is outside the supported range.")
        if not math.isfinite(x):raise Invalid("Numeric conversion is outside the supported range.")
    else: x=value
    return json.dumps({c["command_key"]:x},allow_nan=False) if c.get("command_key") else str(x)
