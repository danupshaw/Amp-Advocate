"""Structured speaker setup from bounded receiver reports.

Source-dependent CV trims remain separate from SSLEV system calibration.
Only reported, configured channels and advertised crossover values are eligible.
"""
from dataclasses import dataclass
import re
from .model import Capability, Invalid

GROUPS={"FRO":("Front",("FL","FR")),"CEN":("Center",("C",)),"SUA":("Surround",("SL","SR")),
"SUD":("Surround Dolby",("SDL","SDR")),"FRH":("Front height",("FHL","FHR")),
"FRD":("Front Dolby",("FDL","FDR")),"TFR":("Top front",("TFL","TFR")),
"TPM":("Top middle",("TML","TMR")),"TPR":("Top rear",("TRL","TRR")),
"RHE":("Rear height",("RHL","RHR")),"BKD":("Back Dolby",("BDL","BDR")),
"SHE":("Surround height",("SHL","SHR")),"TPS":("Top surround",("TS",)),
"CHE":("Center height",("CH",)),"SBK":("Surround back",("SB","SBL","SBR")),
"SWF":("Subwoofer",("SW","SW2","SW3","SW4"))}
CHANNEL_LABELS={"FL":"Front left","FR":"Front right","C":"Center","SL":"Surround left","SR":"Surround right","SBL":"Surround back left","SBR":"Surround back right","SB":"Surround back","SW":"Subwoofer 1","SW2":"Subwoofer 2","SW3":"Subwoofer 3","SW4":"Subwoofer 4"}
LINE=re.compile(r"^([A-Z0-9]+) ([A-Z0-9.-]+)$")
def pairs(rows):
    out={}
    for x in rows:
        m=LINE.fullmatch(x)
        if m:out.setdefault(m[1],[]).append(m[2])
    return out
def configured(rows):
    active={};channels=set()
    for group,values in pairs(rows).items():
        if group not in GROUPS:continue
        presence=next((v for v in reversed(values) if v in ("YES","NO","LAR","SMA","NON")),None)
        count=next((int(v[:-2]) for v in reversed(values) if re.fullmatch(r"[1-4]SP",v)),None)
        if presence in ("NO","NON") or (presence is None and count is None):continue
        label,chs=GROUPS[group]
        if group=="SWF":
            if count not in (1,2,3,4):continue
            chs=chs[:count]
        elif group=="SBK":
            if count not in (1,2):continue
            chs=("SB",) if count==1 else ("SBL","SBR")
        active[group]=(label,chs,presence)
        channels.update(chs)
    return active,channels

def level(raw):
    if not raw.isdecimal() or len(raw) not in (2,3):return None
    if len(raw)==3 and raw[-1] not in ("0","5"):return None
    v=int(raw)/10 if len(raw)==3 else int(raw)
    v-=50
    return v if -12<=v<=12 else None

def level_wire(v):
    return f"{int(v+50):02d}" if (v+50).is_integer() else f"{round((v+50)*10):03d}"

@dataclass
class Setting:
    cap:Capability
    block:str
    prefix:str
    channel:str
    mapping:dict|None=None
    def wire(self,value):
        self.cap.validate(value)
        if self.mapping is not None:raw=self.mapping[value]
        elif self.block=="calibration":raw=level_wire(float(value))
        elif self.block=="speaker_distances":raw=f"{round(value*100):04d}"
        else:raise Invalid("Unknown calibration setting.")
        return self.prefix+self.channel+" "+raw

def settings(blocks,docs,allow):
    groups,channels=configured(blocks.get("speaker_config",[]))
    caps=[];targets={}
    for group,(label,chs,presence) in groups.items():
        caps.append(Capability("speaker:present:"+group,label,["Speakers"],"readout"," · ".join(chs),status="available",group="Configured speaker layout",evidence="receiver setup report",transport="Shared Telnet"))
    # All per-channel controls require actual SSSPC presence. Do not infer
    # configuration from the existence of a distance/level register.
    cdoc=docs.get(("speakers",6));ddoc=docs.get(("speakers",4))
    frequencies=[]
    if cdoc is not None and cdoc.tag=="Crossovers":
        for el in cdoc.findall("./SelectableValue/List/Item"):
            if el.text and el.text.isdecimal() and 0<=int(el.text)<=300:
                frequencies.append(int(el.text))
    options={("Full range" if v==0 else f"{v} Hz"):("FUL" if v==0 else f"{v:03d}") for v in frequencies}
    for group,rows in pairs(blocks.get("crossovers",[])).items():
        if group not in groups or group=="SWF":continue
        raw=rows[-1]
        reverse={v:k for k,v in options.items()}
        val=reverse.get(raw,"Full range" if raw=="FUL" else str(int(raw))+" Hz" if raw.isdecimal() else None)
        if val is None:continue
        c=Capability("speaker:crossover:"+group,groups[group][0],["Speakers"],"select",val,status="available",writable=bool(allow and val in options and len(options)>1),
            options=list(options),risk="sensitive",consequence="Changes bass routing and crossover calibration for this configured speaker group.",
            group="System crossover frequencies",transport="Shared Telnet",evidence="receiver report + setup value list")
        caps.append(c);targets[c.id]=Setting(c,"crossovers","SSCFR",group,options)
    for block,prefix in (("speaker_distances","SSSDE"),("calibration","SSLEV")):
        for ch,rows in pairs(blocks.get(block,[])).items():
            if ch not in channels:continue
            raw=rows[-1]
            if block=="speaker_distances":
                # Unit=1 is metric in the reviewed Web Control capture. Do
                # not guess units of a bare Telnet distance register.
                if ddoc is None or ddoc.tag!="Distances" or ddoc.findtext("Unit")!="1" or len(raw)!=4 or not raw.isdecimal():continue
                val=int(raw)/100;lo,hi,step,unit=0,18,.1,"m"
                if not lo<=val<=hi:continue
            else:
                val=level(raw);lo,hi,step,unit=-12,12,.5,"dB"
                if val is None:continue
            c=Capability("speaker:"+block+":"+ch,CHANNEL_LABELS.get(ch,ch),["Speakers"],"number",val,status="available",writable=bool(allow and abs((val-lo)/step-round((val-lo)/step))<1e-5),
                minimum=lo,maximum=hi,step=step,unit=unit,risk="sensitive",consequence="Changes system-wide speaker calibration, not a source-dependent channel trim. Save the old value before changing.",
                group="System speaker distances" if block=="speaker_distances" else "System calibration levels",transport="Shared Telnet",evidence="receiver report + configured channel")
            caps.append(c);targets[c.id]=Setting(c,block,prefix,ch)
    return caps,targets
