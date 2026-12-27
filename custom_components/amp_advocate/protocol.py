"""Allowlisted receiver protocol. No user-provided raw strings are executable."""
from dataclasses import dataclass
from xml.etree import ElementTree as ET
from .model import Capability, Invalid

@dataclass(frozen=True)
class Spec:
    key: str
    label: str
    page: str
    prefix: str
    query: str
    xml: str
    choices: tuple = ()
    numeric: tuple | None = None  # min, max, step, wire offset, width
    context: tuple = ()
    sensitive: str = ""
    zone: str = "Main"
    read_only: bool = False
    unit: str = ""

# XML-specific ranges/options are intersected with a conservative, source-confirmed wire map.
SPECS = (
 Spec("input_mode","Input Mode","Overview","SD","SD?","InputMode",(("Auto","AUTO"),("HDMI","HDMI"),("Digital","DIGITAL"),("Analog","ANALOG")),sensitive="Changing audio input mode can interrupt the current signal."),
 Spec("auro_preset","Auro-Matic Preset","Sound","PSAUROPR","PSAUROPR ?","AuroMatic3DPreset",(("Small","SMA"),("Medium","MED"),("Large","LAR"),("Movie","MOV"),("Speech","SPE")),context=("AURO",)),
 Spec("auro_strength","Auro-Matic Strength","Sound","PSAUROST","PSAUROST ?","AuroMatic3DStrength",numeric=(0,15,1,0,2),context=("AURO",)),
 Spec("auro_mode","Auro-3D Mode","Sound","PSAUROMODE","PSAUROMODE ?","Auro3DMode",(("Direct","DRCT"),("Channel Expansion","EXP")),context=("AURO",)),
 Spec("center_spread","Center Spread","Sound","PSCES","PSCES ?","CenterSpread",(("On","ON"),("Off","OFF")),context=("DOLBY","DSUR")),
 Spec("neural","DTS Neural:X","Sound","PSNEURAL","PSNEURAL ?","DTSNeuralX",(("On","ON"),("Off","OFF")),context=("DTS","NEURAL")),
 Spec("virtualizer","Speaker Virtualizer","Sound","PSSPV","PSSPV ?","SpeakerVirtualizer",(("On","ON"),("Off","OFF")),context=("DOLBY","DSUR")),
 Spec("cinema_eq","Cinema EQ","Sound","PSCINEMA EQ.","PSCINEMA EQ. ?","CinemaEq",(("On","ON"),("Off","OFF"))),
 Spec("loudness","Loudness Management","Sound","PSLOM","PSLOM ?","Loudness",(("On","ON"),("Off","OFF"))),
 Spec("dialogue","Dialogue Control","Sound","PSDIC","PSDIC ?","DialogControl",numeric=(0,6,1,0,2)),
 Spec("lfe","LFE Level","Sound","PSLFE","PSLFE ?","LFE",numeric=(-10,0,1,0,2),read_only=True,unit="dB"),
 Spec("imax","IMAX","Sound","PSIMAX","PSIMAX ?","IMAX",(("Auto","AUTO"),("On","ON"),("Off","OFF")),context=("IMAX",)),
 Spec("imax_audio","IMAX Audio Settings","Sound","PSIMAXAUD","PSIMAXAUD ?","IMAXAudioSettings",(("Auto","AUTO"),("Manual","MANUAL")),context=("IMAX",)),
 Spec("bass_sync","Bass Sync","Sound","PSBSC","PSBSC ?","BassSync",numeric=(0,16,1,0,2),unit="ms"),
 Spec("lfc","Low Frequency Containment","Equalization","PSLFC","PSLFC ?","AudysseyLfc",(("On","ON"),("Off","OFF"))),
 Spec("containment","Containment Amount","Equalization","PSCNTAMT","PSCNTAMT ?","ContainmentAmount",numeric=(1,7,1,0,2)),
 Spec("surround_comp","Surround Level Compensation","Equalization","PSSURLEV","PSSURLEV ?","SurroundLevelCompensation",(("Off","OFF"),("Light","LIT"),("Medium","MED"),("Heavy","HEV"))),
 Spec("dirac_filter","Dirac Live Filter","Equalization","PSDIRAC","PSDIRAC ?","DiracLive",(("Off","OFF"),("Slot 1","1"),("Slot 2","2"),("Slot 3","3")),read_only=True),
 Spec("tone","Tone Control","Equalization","PSTONE CTRL","PSTONE CTRL ?","ToneControl",(("On","ON"),("Off","OFF"))),
 Spec("bass","Bass","Equalization","PSBAS","PSBAS ?","Bass",numeric=(-6,6,1,50,2),unit="dB",read_only=True),
 Spec("treble","Treble","Equalization","PSTRE","PSTRE ?","Treble",numeric=(-6,6,1,50,2),unit="dB",read_only=True),
 Spec("subwoofer","Subwoofer","Speakers","PSSWR","PSSWR ?","Subwoofer",(("On","ON"),("Off","OFF"))),
 Spec("front_ab","Front A/B","Speakers","PSFRONT","PSFRONT?","SpeakerAB",(("Speaker A","SPA"),("Speaker B","SPB"),("Speaker A+B","A+B")),sensitive="Changes the connected speaker output routing."),
 Spec("hardware_limit","Receiver volume limit","Amplifier settings","SSVCTZMALIM","SSVCTZMA ?","VolumeLimit",(("Off","OFF"),("-20 dB","60"),("-10 dB","70"),("0 dB","80")),read_only=True),
 Spec("quick_recall","Quick Select","Remote","MSQUICK","MSQUICK ?","__quick__",tuple((str(i),str(i)) for i in range(1,5)),sensitive="Recalls stored receiver settings, potentially including source, sound mode and volume. Lower volume first if needed; a preset may override it."),
 Spec("monitor","HDMI Monitor Output","Video","VSMONI","VSMONI ?","HdmiVideoOut",(("Auto(Dual)","AUTO"),("TV 1","1"),("TV 2","2")),sensitive="May interrupt video output."),
 Spec("hdmi_audio","HDMI Audio Output","Video","VSAUDIO","VSAUDIO ?","HdmiAudioOut",(("AVR","AMP"),("TV","TV")),sensitive="May reroute audio away from the amplifier."),
 Spec("video_processing","Video Processing","Video","VSVPM","VSVPM ?","VideoMode",(("Auto","AUTO"),("Game","GAME"),("Movie","MOVI"),("Bypass","BYP")),sensitive="May interrupt video."),
 Spec("lip_sync","Auto Lip Sync","Video","SSHOSALS","SSHOSALS ?","AutoLipSync",(("On","ON"),("Off","OFF"))),
 Spec("dimmer","Front Display Brightness","Overview","DIM","DIM ?","Dimmer",(("Bright","BRI"),("Dim","DIM"),("Dark","DAR"),("Off","OFF"))),
 Spec("zone2_bass","Bass","Zones","Z2PSBAS","Z2PSBAS ?","Zone2:Bass",numeric=(-10,10,1,50,2),zone="Zone2",unit="dB",read_only=True),
 Spec("zone2_treble","Treble","Zones","Z2PSTRE","Z2PSTRE ?","Zone2:Treble",numeric=(-10,10,1,50,2),zone="Zone2",unit="dB",read_only=True),
 Spec("zone2_left","Left output level","Zones","Z2CVFL","Z2CV?","Zone2:LchLevel",numeric=(-12,12,1,50,2),zone="Zone2",unit="dB",read_only=True),
 Spec("zone2_right","Right output level","Zones","Z2CVFR","Z2CV?","Zone2:RchLevel",numeric=(-12,12,1,50,2),zone="Zone2",unit="dB",read_only=True),
 Spec("zone2_mono","Stereo / Mono","Zones","Z2CS","Z2CS?","ChannelSetting",(("Stereo","ST"),("Mono","MONO")),zone="Zone2",read_only=True),
 Spec("zone2_hpf","High-pass Filter","Zones","Z2HPF","Z2HPF?","HighPassFilter",(("On","ON"),("Off","OFF")),zone="Zone2",read_only=True),
 Spec("graphic_eq","Graphic EQ","Equalization","PSGEQ","PSGEQ ?","GraphicEQ",(("On","ON"),("Off","OFF"))),
 Spec("dialog_enhancer","Dialogue Enhancer","Sound","PSDEH","PSDEH ?","DialogEnhancer",(("Off","OFF"),("Low","LOW"),("Medium","MED"),("High","HIGH"))),
 Spec("drc","Dynamic Range Compression","Sound","PSDRC","PSDRC ?","DynamicCompression",(("Off","OFF"),("Low","LOW"),("Medium","MID"),("High","HI"),("Auto","AUTO"))),
 Spec("restorer","Restorer","Sound","PSRSTR","PSRSTR ?","Restorer",(("Off","OFF"),("Low","LOW"),("Medium","MED"),("High","HI"))),
 Spec("all_zone","All Zone Stereo","Zones","MNZST","MNZST ?","AllZoneStereo",(("On","ON"),("Off","OFF")),sensitive="May change audio on all zones of this receiver.",read_only=True),
)
BY_KEY={s.key:s for s in SPECS}
# Own snapshots remain deliberately read-only until per-channel mapping is validated.
BLOCKS={"speaker_distances":("Speaker distances","Speakers","SSSDE ?","SSSDE"),
        "crossovers":("Crossovers","Speakers","SSCFR ?","SSCFR"),
        "calibration":("Calibration levels","Speakers","SSLEV ?","SSLEV"),
        "speaker_config":("Speaker configuration","Speakers","SSSPC ?","SSSPC"),
        "input_names":("Input names","Amplifier settings","SSFUN ?","SSFUN"),
        "input_visibility":("Input visibility","Amplifier settings","SSSOD ?","SSSOD"),
        "sample_rate":("Sample rate","Amplifier settings","SSINFAISFSV ?","SSINFAISFSV"),
        "input_format":("Input channel format","Amplifier settings","SSINFAISFOR ?","SSINFAISFOR")}

def parse_advertisement(xml):
    if not isinstance(xml,str) or len(xml)>1_500_000 or "<!DOCTYPE" in xml.upper() or "<!ENTITY" in xml.upper():
        raise Invalid("Invalid receiver capability document.")
    root=ET.fromstring(xml)
    nodes={}
    qs=root.find(".//QuickSelect")
    if qs is not None and qs.findtext("SetQuickSelect")=="1" and qs.findtext("MaxQuickSelect")=="4":
        nodes["__quick__"]={"options":["1","2","3","4"],"bounds":[]}
    count=root.findtext(".//DeviceZones")
    if count and count.isdecimal() and 1<=int(count)<=4:
        nodes["__zones__"]={"count":int(count)}
    def walk(el,scope=""):
        if el.tag=="Zone2Setup":scope="Zone2:"
        elif el.tag=="Zone3Setup":scope="Zone3:"
        name=el.findtext("FuncName")
        if not name and el.tag=="Dimmer":name="Dimmer"
        if name and el.findtext("Control")=="1":
            key=scope+name if scope and name not in ("Zone2Setup","Zone3Setup") else name
            opts=[x.findtext("DispName") for x in el.findall("./List/Value")+el.findall("./SpList/Sp")]
            bounds=[]
            for tag in ("MinValue","MaxValue","Step"):
                try:bounds.append(float(el.findtext(tag) or (el.findtext("StepValue") if tag=="Step" else "")))
                except (ValueError,TypeError):bounds.append(None)
            nodes.setdefault(key,{"options":[x for x in opts if x],"bounds":bounds})
        for child in el:walk(child,scope)
    walk(root)
    return nodes

def decode(s, line):
    if not line.startswith(s.prefix): return None
    val=line[len(s.prefix):].strip()
    if s.numeric:
        try:
            if not val or not val.lstrip("-").isdigit(): return None
            n=int(val)-s.numeric[3]
            return n if s.numeric[0]<=n<=s.numeric[1] else None
        except ValueError: return None
    values={wire:label for label,wire in s.choices}
    if s.key=="quick_recall":values["0"]="None"
    if s.key=="hardware_limit" and val.isdecimal():val=str(int(val))
    if s.key=="input_mode": values.update({"ARC":"ARC","EARC":"eARC","7.1CH IN":"7.1CH IN","NO":"No input"})
    return values.get(val)

def describe(s, value, advertised, mode, fresh, connected):
    a=advertised.get(s.xml,{})
    options=[label for label,_ in s.choices]
    if a.get("options"):
        options=[x for x in options if x.casefold() in {o.casefold() for o in a["options"]}]
    context_ok=not s.context or any(x in mode.upper() for x in s.context)
    available=value is not None and fresh and connected and context_ok
    # Don't enable setters merely because the command exists or a different model responds.
    writable=bool(available and a and not s.read_only and s.zone=="Main")
    if s.numeric:
        lo,hi,step,_,_=s.numeric
        bounds=a.get("bounds",[])
        if bounds and all(x is not None for x in bounds):
            lo=max(lo,bounds[0]);hi=min(hi,bounds[1]);step=max(step,bounds[2])
        else: writable=False
        if lo>hi: writable=False
        if s.key=="auro_strength" and bounds!=[0,15,1]:writable=False
    else:
        lo=hi=step=None
        writable=writable and bool(a.get("options")) and bool(options)
    return Capability(s.key,s.label,["Overview"] if s.key=="input_mode" else ["Video","Remote"] if s.key=="monitor" else [s.page],
       "number" if s.numeric else "select",value,writable=writable,
       status="available" if available else ("unverified" if value is None else "unavailable"),
       evidence="receiver report + advertisement" if value is not None and a else ("receiver report" if value is not None else "research candidate"),
       transport="Shared Telnet",options=options,minimum=lo,maximum=hi,step=step,unit=s.unit,
       risk="sensitive" if s.sensitive else "routine",consequence=s.sensitive,zone=s.zone,
       detail="Reported setting; no setter exposed." if s.read_only else ("Unavailable in current sound mode." if not context_ok else ""))

def encode(s, capability, value):
    capability.validate(value)
    if s.read_only: raise Invalid("Mapping requires hardware validation.")
    wire=f"{int(value+s.numeric[3]):0{s.numeric[4]}d}" if s.numeric else dict(s.choices)[value]
    join="" if s.prefix in {"SD","VSMONI","VSVPM","PSCINEMA EQ.","MSQUICK"} else " "
    return s.prefix+join+wire
