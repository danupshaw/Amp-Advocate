"""Conservative, registry-based recognition and known firmware profiles.

Recognition uses manufacturer/model + exact domain and original registry names.
Stable references are generated from registry identity, never local entity IDs.
"""
import re
from .entities import entity_ref
from .model import Capability

# suffix, original registry name, domain, page, semantic, risk, documentation
MC331 = (
 ("power","Amp Power","switch","Overview","power","routine","Requests explicit on or standby; the controller checks power evidence before pulsing the amplifier."),
 ("volume_percent","Amp Volume","number","Overview","volume","routine","Volume is calculated from 32 physical detents. Untrusted tracking disables adjustment; the firmware rounds to a reachable detent."),
 ("mute","Mute","switch","Overview","mute","routine","Mute via the amplifier control protocol on supported inputs. USB and standby may make this unavailable."),
 ("select_input","Source","select","Overview","source","routine","Selects one of five amplifier inputs. The requested source and confirmed physical input may differ while navigating."),
 ("power_evidence","Power","sensor","Overview","power_evidence","routine","Power evidence combines analog sensing and amplifier communication; standby is not the same as missing AC power."),
 ("audio_input","Audio Input","sensor","Overview","audio_input","routine","Reports the detected physical input, not the requested destination."),
 ("wiim_trigger","WiiM Trigger","sensor","Overview","trigger","routine","Reports the isolated WiiM trigger; does not itself issue a command."),
 ("next_source_diag","Next Input","button","Remote","next_input","routine","Requests one input step. Verify the detected input afterward; dispatch alone is not proof."),
 ("wiim_default","WiiM Default Trigger","select","Automation","wiim_default","sensitive","Changes the input selected during a future WiiM-triggered wake."),
 ("power_automation","Power Automation","sensor","Automation","power_automation","routine","Reports whether the controller's automatic power orchestration is enabled."),
 ("auto_off_timer","Timer - Auto off after Wiim","sensor","Automation","auto_off_timer","routine","Reports remaining time for the WiiM inactivity shutdown."),
 ("manual_session_timer","Timer - Manual Session","sensor","Automation","manual_session_timer","routine","Reports the manual session countdown."),
 ("wrap_duration_text","Wrap-up Session Timer","text","Automation","wrap_timer","sensitive","Sets the manual session duration in 15-minute increments (15 minutes to 168 hours); an active session receives a new absolute remaining time."),
 ("volume_default_behavior","Volume Default Behavior","select","Automation","startup_behavior","sensitive","Inherit uses the last verified volume; Choose sets the target for the next verified standby-to-on transition."),
 ("volume_default_value","Volume Default Value","number","Automation","startup_volume","sensitive","Stores a startup volume target; does not immediately change live volume."),
 ("screen_brightness","Window Brightness","number","Display","brightness","routine","Adjusts LCD illumination."),
 ("window_theme","Window Theme","select","Display","display_theme","routine","Chooses automatic, day or night LCD appearance."),
 ("window_time","Window Time","select","Display","display_time","routine","Changes the LCD clock between 12- and 24-hour format."),
 ("led_onboard","LED - Onboard","switch","Display","led_onboard","routine","Enables the controller's onboard RGB status indicator."),
 ("led_button","LED - Button","switch","Display","led_button","routine","Enables the illuminated button indicator without disabling its physical controls."),
 ("mode_correction","Reported Mode Correction","select","Amplifier settings","mode_correction","sensitive","Corrects the controller's reported mode; use only after confirming the physical input. Auto detect resumes firmware inference."),
)
# Evidence from the installed firmware; only exact matching role + domain, never a guessed command.
def profile(device, entries):
    model=(getattr(device,"model","") or "").casefold()
    fw=(getattr(device,"sw_version","") or "").casefold()
    if re.search(r"\bmc331\b",model) and ("mc331" in fw or "esp32" in model):
        roles=lookup(entries)
        if {"power","volume","source"} <= roles.keys():return "mc331-v1"
    return None

def lookup(entries):
    result={}
    for suffix,name,domain,page,semantic,risk,help_text in MC331:
        matches=[e for e in entries if e.domain==domain and e.unique_id.endswith("_"+suffix) and (getattr(e,"original_name",None)==name)]
        if len(matches)==1:result[semantic]=matches[0]
    return result

def classify(device, entries, adapter):
    if adapter=="denon":return "confirmed","Recognized receiver integration",None
    p=profile(device,entries)
    if p:return "confirmed","MC331 controller model, firmware and matching control roles",p
    names={str(getattr(e,"original_name","") or "").casefold() for e in entries}
    domains={e.domain for e in entries}
    model=(getattr(device,"model","") or "").casefold()
    volume=any("volume" in n for n in names)
    source=any("input" in n or "source" in n for n in names)
    power=any("power" in n or "standby" in n for n in names)
    mute=any("mute" in n for n in names)
    amp_model=bool(re.search(r"\b(amplifier|avr|receiver|integrated amp)\b",model))
    if amp_model and volume and (source or mute) and power:return "confirmed","Amplifier model and multiple control roles",None
    if volume and source and (power or mute) and domains & {"number","select","switch","media_player"}:
        return "potential","Volume, input and power/mute evidence; model not recognized",None
    if "media_player" in domains and amp_model:return "potential","Receiver-like media player; confirm physical device",None
    return "advanced","No sufficient amplifier-specific evidence",None

def automatic_mappings(device,entries):
    if profile(device,entries)!="mc331-v1":return []
    roles=lookup(entries);rows=[]
    for _,name,domain,page,semantic,risk,description in MC331:
        e=roles.get(semantic)
        if e:
            rows.append({"ref":entity_ref(e),"label": {"power":"Power","volume":"Master volume","source":"Input Source"}.get(semantic,name),
                "page":page,"risk":risk,"consequence":description,"semantic":semantic})
    selected={r["ref"]["unique_id"] for r in rows}
    # Read-only diagnostic evidence is safe to surface; no automatic restart or unfamiliar setter.
    for e in entries:
        if e.domain in ("sensor","binary_sensor") and e.unique_id not in selected:
            rows.append({"ref":entity_ref(e),"label":e.original_name or "Status","page":"Amplifier settings","risk":"routine","consequence":"Firmware-reported diagnostic evidence.","semantic":"status"})
    return rows


def duration_minutes(value):
    """Parse only the firmware's canonical formatted duration (not arbitrary text)."""
    if not isinstance(value,str):return None
    m=re.fullmatch(r"(?:(\d+) hours?(?: (\d+) minutes?)?|(\d+) minutes?)",value)
    if not m:return None
    minutes=int(m[1] or 0)*60+int(m[2] or m[3] or 0)
    return minutes if 15<=minutes<=10080 and minutes%15==0 else None

def max_safe_percent(limit):
    """Highest rounded-to-nearest detent percentage not exceeding the app ceiling."""
    return max(round(n*100/32) for n in range(33) if n*100/32<=limit)

def detent_percent(value):
    """The firmware accepts integer percent, converts to nearest physical detent."""
    return round(((int(value)*32+50)//100)*100/32)
