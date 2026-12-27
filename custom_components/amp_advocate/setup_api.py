"""Allowlisted local setup XML. Transport is supplied by the enrolled receiver adapter.

The field grammar is independently implemented from Denon Web Control captures
and LaserGuruGuy/denon_avr MIT protocol documentation. Never accept XML, URLs,
section names, or parameter IDs from the frontend.
"""
from dataclasses import dataclass
from xml.etree import ElementTree as ET
import ipaddress
from .model import Capability, Invalid, same

MAX_XML=1_500_000
BANDS=("63Hz","125Hz","250Hz","500Hz","1kHz","2kHz","4kHz","8kHz","16kHz")
EQ_TAGS=tuple("Eq"+x for x in BANDS)
EACH=("Front L","Front R","Center","Surround L","Surround R","Surround Back L","Surround Back R","Surround Back","Front Wide L","Front Wide R","Front Height L","Front Height R","Top Front L","Top Front R","Top Middle L","Top Middle R","Top Rear L","Top Rear R","Surround Height L","Surround Height R","Top Surround","Rear Height L","Front Dolby L","Front Dolby R","Rear Height R","Surround Dolby L","Surround Dolby R","Back Dolby L","Back Dolby R","Center Height")
LR=("Front","Center","Surround","Surround Back","Front Wide","Front Height","Top Front","Top Middle","Top Rear","Surround Height","Top Surround","Rear Height","Front Dolby","Surround Dolby","Back Dolby","Surround Back 1","Center Height")
AMP_MODES={"1":"9.1ch","2":"7.1ch + Zone 2","3":"7.1ch + Zone 3","4":"7.1ch + Zones 2/3 mono","6":"7.1ch + Front B","7":"7.1ch Bi-Amp","12":"11.1ch","13":"5.1ch + Zones 2/3","14":"5.1ch Bi-Amp + Zone 2","15":"5.1ch Full Bi-Amp","16":"Custom","17":"Preamplifier","18":"11.1ch","19":"5.1ch Front LCR Bi-Amp"}
# Model-specific assignment labels differ even for identical numeric IDs. On
# unknown amp types, display numeric reported mode, not guessed channel counts.
POSITIONS={"2":"Front","3":"Center","4":"Surround","5":"Surround back","6":"Front wide","10":"Front height","11":"Middle height","12":"Rear height","13":"Top surround","16":"Subwoofer mode","17":"Subwoofer layout"}
READS={"video":{1,3,4,7,11,12,13,14},"audio":{1,4,6,9,10,11,12,14},"speakers":{1,4,6,15,17},"general":{12},"globals":{7}}
WRITES={"video":{3,7,11,14},"audio":{10},"speakers":{15}}

def local_host(host):
    """Do not turn a setup request into a general HTTP proxy."""
    try: ip=ipaddress.ip_address(host)
    except ValueError: raise Invalid("Setup API requires a local IP from the enrolled receiver.")
    if not ip.is_private or ip.is_loopback or ip.is_unspecified or ip.is_multicast or ip.is_link_local or ip.is_reserved:
        raise Invalid("Setup API requires a private receiver address.")
    return f"[{ip}]" if ip.version==6 else str(ip)

def document(xml,root=None):
    if not isinstance(xml,str) or len(xml)>MAX_XML or "<!DOCTYPE" in xml.upper() or "<!ENTITY" in xml.upper():
        raise Invalid("Invalid setup response.")
    try: el=ET.fromstring(xml)
    except ET.ParseError as err: raise Invalid("Malformed setup response.") from err
    if root and el.tag!=root: raise Invalid("Unexpected setup document.")
    return el

def active(el):
    return el is not None and el.get("display","3")=="3" and el.get("gray","0")=="0"

def visible(el):
    return el is not None and el.get("display","3") in ("2","3")

def menu_access(el,tag):
    n=el.find(tag) if el is not None else None
    return n is not None and n.text=="3" and n.get("gray","0")=="0"

def num(x):
    try:return int(x)
    except (ValueError,TypeError):return None

def xml_field(tag,value,slot=None,root=None):
    node=ET.Element(tag,{"index":str(slot)} if slot is not None else {})
    node.text=str(value)
    if root:
        out=ET.Element(root);out.append(node);node=out
    return ET.tostring(node,encoding="unicode")

@dataclass
class Setting:
    capability:Capability
    section:str
    index:int
    tag:str
    mapping:dict
    slot:str|None=None
    wrap:str|None=None
    nested:str|None=None
    def payload(self,value):
        self.capability.validate(value)
        wire=self.mapping[value]
        if self.nested:
            return xml_field(self.nested,wire,root=self.tag)
        return xml_field(self.tag,wire,self.slot,self.wrap)

HDMI_FIELDS=(
 ("hdmi_control","HDMI Control / CEC","HDMIControl",{True:"1",False:"2"},"Changes HDMI device power and switching behavior; audio/video may disconnect."),
 ("arc","ARC configuration","ARC",{True:"1",False:"2"},"May interrupt return-channel audio from the television."),
 ("tv_audio_switch","TV Audio Switching","TVAudioSwitching",{True:"1",False:"2"},"Changes whether the receiver automatically switches to TV Audio."),
 ("passthrough","HDMI Pass Through","HDMIPassThrough",{True:"1",False:"2"},"Changes HDMI video availability in standby."),
 ("power_off","HDMI power-off control","PowerOffControl",{"All":"1","Video":"2","Off":"3"},"Changes when connected HDMI devices turn the receiver off."),
 ("power_save","HDMI power saving","PowerSaving",{True:"1",False:"2"},"May change HDMI link behavior when the TV is off."),
 ("smart_menu","Smart Menu","SmartMenu",{True:"1",False:"2"},"Changes HDMI television menu integration."),
 ("rc_select","Remote source behavior","RCSelect",{"Power on + source":"1","Source selection only":"2"},"Changes whether remote source selection powers on the receiver."),
)
OSD_FIELDS=(
 ("osd_volume","On-screen volume","Volume",{"Bottom":"1","Top":"2","Off":"3"},"Changes the on-screen volume display."),
 ("osd_info","On-screen info","Info",{True:"1",False:"0"},"Changes the on-screen information display."),
 ("osd_playing","Now playing display","NowPlaying",{"Always on":"1","Auto off":"2"},"Changes the on-screen information display."),
)
PASS_CODES={"Last":"1","HDMI1":"2","HDMI2":"3","HDMI3":"4","HDMI4":"5","HDMI5":"6","HDMI6":"7","HDMI7":"8","Front":"9"}

def _setting(key,label,page,root,tag,mapping,section,index,consequence,allow,*,slot=None,wrap=None,nested=None,raw=None,group=None,element=None):
    el=element if element is not None else root.find(tag)
    if not visible(el):return None
    raw=raw if raw is not None else ((el.findtext(nested) if nested else el.text) or "").strip()
    reverse={v:k for k,v in mapping.items()}
    if raw not in reverse:return None
    kind="toggle" if set(mapping)=={True,False} else "select"
    c=Capability("web:"+key,label,[page],kind,reverse[raw],writable=bool(allow and active(el) and len(mapping)>1),status="available",
        options=[] if kind=="toggle" else list(mapping),transport="Local setup API",evidence="receiver setup report + reviewed protocol",
        risk="sensitive",consequence=consequence,group=group or page,detail="" if active(el) else "Receiver reports this setting unavailable for editing.")
    return Setting(c,section,index,tag,mapping,slot,wrap,nested)

def video_settings(docs,allow):
    out={};menu=docs.get(("video",1))
    for idx,tag,fields,rootname in [(3,"HDMISetup",HDMI_FIELDS,None),(7,"OnScreenDisplay",OSD_FIELDS,"OnScreenDisplay")]:
        root=docs.get(("video",idx))
        if root is None or root.tag!=tag:continue
        can=allow and menu_access(menu,tag)
        for key,label,path,values,warning in fields:
            s=_setting(key,label,"Video",root,path,values,"video",idx,warning,can,wrap=rootname,group="HDMI setup" if idx==3 else "On-screen display")
            if s:out[s.capability.id]=s
        if idx==3:
            el=root.find("PassThroughSource")
            if el is not None:
                opts={f"{e.text or e.tag} ({e.tag})":PASS_CODES[e.tag] for e in el.findall("./List/*") if e.tag in PASS_CODES}
                s=_setting("passthrough_source","Pass-through source","Video",root,"PassThroughSource",opts,"video",3,"Changes which source is routed to the TV while the receiver is in standby.",can,nested="Source",group="HDMI setup")
                if s:out[s.capability.id]=s
    for idx,rootname,field,key,labels,guard,guardfield in [
       (14,"FourKEightKSignalFormatPerInput","Format","signal_format",{"1":"Standard","2":"Enhanced","3":"Custom","4":"8K Enhanced"},"3","MaxResolution"),
       (11,"HDCPSetup","Value","hdcp",{"1":"Auto","2":"HDCP 1.4","3":"HDCP 2.3","4":"Custom"},"4","Limit")]:
        root=docs.get(("video",idx))
        if root is None or root.tag!=rootname:continue
        for el in root.findall("Source")[:32]:
            slot=el.get("index","")
            if not slot.isdecimal() or not 0<int(slot)<=64 or not visible(el):continue
            choices={v:k for k,v in labels.items() if k!=guard or el.findtext(guardfield)=="1"}
            # Firmware-specific lists can omit 8K or HDCP modes. Without an
            # advertised list, leave selectors read-only rather than guess.
            advertised=[x.text for x in el.findall("./List/Value")]+[x.text for x in el.findall("./SelectableValue/List/Item")]
            raw=el.findtext(field)
            if advertised:choices={k:v for k,v in choices.items() if v in advertised}
            name=(el.findtext("Name") or "Input "+slot)[:80]
            s=_setting(key+":"+slot,name,"Video",root,field,choices,"video",idx,"May interrupt HDMI signal or content protection for this input.",allow and bool(advertised) and menu_access(menu,rootname),slot=slot,raw=raw,element=el,group="4K/8K signal formats" if idx==14 else "HDCP settings")
            if s:out[s.capability.id]=s
    return out

@dataclass(frozen=True)
class EqCurve:
    channel:int
    selection:str
    channels:dict
    bands:dict
    enabled:bool
    def payload(self,bands):
        if set(bands)!=set(EQ_TAGS):raise Invalid("A complete EQ curve is required.")
        root=ET.Element("GraphicEQ");adj=ET.SubElement(root,"AdjustEQ")
        ET.SubElement(adj,"Channel").text=str(self.channel)
        for tag in EQ_TAGS:
            v=bands[tag]
            if type(v) not in (int,float) or not -20<=v<=6 or round(v*2)!=v*2:raise Invalid("Invalid EQ band gain.")
            ET.SubElement(adj,tag).text=str(round(v*10))
        return ET.tostring(root,encoding="unicode")

def eq_curve(root):
    if root.tag!="GraphicEQ":return None
    sel=root.findtext("SpeakerSelection")
    if sel not in ("1","2","3"):return None
    flags=root.findtext("SelectableSpeaker/Each" if sel=="2" else "SelectableSpeaker/LR") or ""
    labels=EACH if sel=="2" else LR
    channels={i:labels[i] for i,f in enumerate(flags[:len(labels)]) if f=="3"} if sel!="1" else {0:"All"}
    adj=root.find("AdjustEQ")
    if adj is None:return None
    ch=num(adj.findtext("Channel"))
    if ch not in channels:return None
    bands={tag:num(adj.findtext(tag)) for tag in EQ_TAGS}
    if any(v is None or not -200<=v<=60 or v%5 for v in bands.values()):return None
    return EqCurve(ch,sel,channels,{k:v/10 for k,v in bands.items()},root.findtext("Enable")=="1")

def eq_settings(docs,allow):
    root=docs.get(("audio",10)); menu=docs.get(("audio",1))
    if root is None:return None,[]
    curve=eq_curve(root)
    if not curve:return None,[]
    can=allow and curve.enabled and menu_access(menu,"GraphicEQ")
    # The GraphicEQ menu is receiver-gated; separately confirm MultEQ is off.
    audyssey=docs.get(("audio",9))
    multi=audyssey.findtext("MultEq") if audyssey is not None else None
    can=can and multi in ("0","OFF","Off")
    result=[Capability("eq:"+str(curve.channel)+":"+tag,band.replace("Hz"," Hz"),["Equalization"],"number",curve.bands[tag],writable=bool(can),status="available",
       minimum=-20,maximum=6,step=.5,unit="dB",transport="Local setup API",evidence="complete live EQ curve",
       group="Graphic equalizer · "+curve.channels[curve.channel],detail="" if can else "Requires enabled Graphic EQ, MultEQ off and editable receiver menu.") for tag,band in zip(EQ_TAGS,BANDS)]
    return curve,result

def speaker_reports(docs):
    out=[]
    layout=docs.get(("speakers",15))
    menu=docs.get(("speakers",1))
    if layout is not None and layout.tag=="SpeakerLayout":
        for el in layout.findall("./List/Item"):
            slot=el.get("index","")
            if not visible(el) or not slot.isdecimal():continue
            # The numeric mode codes are not universal. Preserve strictly
            # reported data; never present unlabelled layout options as setters.
            if slot=="1":
                v=el.findtext("Value")
                if v:out.append(Capability("web:amp_assign","Amplifier assignment",["Speakers"],"readout",("Mode "+v),status="available",group="Speaker configuration",transport="Local setup API",evidence="receiver setup report",detail="Assignment changes can reset speaker settings; safe full restore is not established."))
            if slot in POSITIONS:
                conn=el.find("Conn")
                if visible(conn) and (v:=conn.findtext("Value")) in ("0","1","2"):
                    out.append(Capability("web:speaker_conn:"+slot,POSITIONS[slot],["Speakers"],"readout",{"0":"Not connected","1":"Speaker + pre-out","2":"Pre-out only"}[v],status="available",group="Configured speakers",transport="Local setup API",evidence="receiver setup report"))
    return out

def reported_source_rows(docs):
    root=docs.get(("globals",7));out=[]
    if root is None or root.tag!="SourceList":return out
    for el in root.findall("Zone"):
        zone=el.get("zone")
        if zone not in ("1","2","3"):continue
        names=[(s.findtext("Name") or "")[:80] for s in el.findall("Source")[:32]]
        out.append(Capability("web:sources:"+zone,"Available sources",["Amplifier settings" if zone=="1" else "Zones"],"readout"," · ".join(x for x in names if x),status="available",zone={"1":"Main","2":"Zone2","3":"Zone3"}[zone],transport="Local setup API",evidence="receiver setup report"))
    return out
