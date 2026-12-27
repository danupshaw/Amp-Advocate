"""New release regressions using independent fictional registry records."""
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock,AsyncMock
from test_runtime import helpers
from amp_advocate.device_profiles import MC331, classify, automatic_mappings, max_safe_percent, duration_minutes, detent_percent
from amp_advocate.entities import entity_ref, native_action, hardware_volume_limit
from amp_advocate.adapters import EntityAdapter
from amp_advocate.model import Capability, Invalid, migrate_page
from amp_advocate.protocol import BY_KEY, describe, decode, encode, parse_advertisement

def entity(suffix,name,domain):
    return NS(platform="mqtt",unique_id="fixture_"+suffix,domain=domain,entity_id=domain+".fixture_"+suffix,disabled_by=None,original_name=name,name=None)
def fixture():
    d=NS(model="Fosi MC331 / ESP32-S3",sw_version="MC331-v28.39",manufacturer="Custom ESP-IDF")
    entries=[entity(s,n,t) for s,n,t,*_ in MC331]+[entity("remote_enabled","Home Assistant Controls Enabled","binary_sensor"),entity("restart_esp32","Restart ESP32","button")]
    return d,entries

class Profiles(unittest.TestCase):
    def test_tier_and_recognition(self):
        d,entries=fixture()
        self.assertEqual(classify(d,entries,"entity")[0],"confirmed")
        other=NS(model="Other",sw_version="1")
        self.assertEqual(classify(other,[entity("volume","Volume","number")],"entity")[0],"advanced")
        self.assertEqual(classify(other,[entity("v","Volume","number"),entity("s","Source","select"),entity("p","Power","switch")],"entity")[0],"potential")
        self.assertEqual(classify(other,[],"denon")[0],"confirmed")
    def test_auto_mappings_and_renames(self):
        d,entries=fixture()
        rows=automatic_mappings(d,entries)
        self.assertEqual(len(rows),len(MC331)+1)
        self.assertNotIn("restart_esp32",[m["ref"]["unique_id"].split("fixture_")[1] for m in rows])
        old=rows[0]["ref"];entries[0].entity_id="switch.renamed"
        self.assertEqual(automatic_mappings(d,entries)[0]["ref"],old)
        self.assertEqual(automatic_mappings(d,[e for e in entries if e.domain!="number"]),[])
    def test_separate_power_and_source_evidence(self):
        d,entries=fixture()
        states={e.entity_id:NS(state="unknown",attributes={}) for e in entries}
        def set_state(suffix,state,attrs={}):
            e=next(e for e in entries if e.unique_id=="fixture_"+suffix)
            states[e.entity_id]=NS(state=state,attributes=attrs)
        set_state("remote_enabled","on");set_state("power","on");set_state("power_evidence","Off (standby)")
        set_state("select_input","RCA",{"options":["RCA","USB"]});set_state("audio_input","Off (standby)")
        set_state("volume_percent","unknown",{"min":0,"max":100,"step":1})
        set_state("wrap_duration_text","4 hours")
        r=NS(hass=NS(states=NS(get=states.get)),device=lambda c:d,device_entities=lambda c:entries)
        a=EntityAdapter(r,{"entities":automatic_mappings(d,entries),"volume_limit":65})
        caps={c.semantic:c for c in a.caps()}
        self.assertFalse(caps["power"].value);self.assertFalse(caps["power"].writable)
        self.assertIsNone(caps["source"].value);self.assertFalse(caps["source"].writable)
        self.assertFalse(caps["volume"].writable)
        self.assertEqual(caps["wrap_timer"].value,240)
        self.assertTrue(caps["wrap_timer"].writable)
        set_state("power_evidence","On");set_state("audio_input","USB");set_state("volume_percent","40",{"min":0,"max":100,"step":1})
        # Even a stale or corrupted stored manual feedback mapping must never replace
        # the recognized controller's physical source and power evidence.
        for row in a.config["entities"]:
            if row.get("semantic") in ("power","source"):
                row["state_ref"]=entity_ref(next(e for e in entries if e.unique_id=="fixture_remote_enabled"))
        caps={c.semantic:c for c in a.caps()}
        self.assertTrue(caps["power"].value);self.assertTrue(caps["source"].writable);self.assertEqual(caps["source"].value,"USB")
        self.assertEqual(a.feedback[caps["source"].id].unique_id,"fixture_audio_input")
        self.assertEqual(a.feedback[caps["power"].id].unique_id,"fixture_power_evidence")
        self.assertTrue(caps["volume"].writable);self.assertLessEqual(caps["volume"].maximum,65)
        self.assertEqual(native_action(a.targets[caps["wrap_timer"].id],caps["wrap_timer"],60)[2]["value"],"60 minutes")
    def test_duration_and_volume_safety(self):
        for value,expected in [("15 minutes",15),("1 hour",60),("1 hour 30 minutes",90),("168 hours",10080),("169 hours",None),("1 minute",None),("1h",None)]:
            self.assertEqual(duration_minutes(value),expected)
        for cap in range(101):
            self.assertLessEqual(detent_percent(max_safe_percent(cap)),cap)
        self.assertEqual(hardware_volume_limit(NS(attributes={"max_volume_level":.74,"volume_level":.1})),74)
        self.assertEqual(hardware_volume_limit(NS(attributes={"volume_level":.1})),100)
    def test_migration_pages(self):
        self.assertEqual(migrate_page("Inputs"),"Overview")
        self.assertEqual(migrate_page("Diagnostics"),"Amplifier settings")
        self.assertEqual(migrate_page("Speakers"),"Speakers")
    def test_quick_recall_no_store_and_monitor(self):
        xml="<Device_Info><QuickSelect><Control>1</Control><MaxQuickSelect>4</MaxQuickSelect><SetQuickSelect>1</SetQuickSelect></QuickSelect></Device_Info>"
        a=parse_advertisement(xml);s=BY_KEY["quick_recall"];cap=describe(s,decode(s,"MSQUICK0"),a,"Stereo",True,True)
        self.assertEqual(cap.options,["1","2","3","4"])
        for i in cap.options:self.assertEqual(encode(s,cap,i),"MSQUICK"+i)
        with self.assertRaises(Invalid):encode(s,cap,"1 MEMORY")
        s=BY_KEY["monitor"];cap=describe(s,decode(s,"VSMONI1"),{s.xml:{"options":["TV 1","TV 2","Auto(Dual)"]}},"Stereo",True,True)
        self.assertEqual(encode(s,cap,"Auto(Dual)"),"VSMONIAUTO")
        self.assertEqual(encode(s,cap,"TV 2"),"VSMONI2")
        self.assertIn("Remote",cap.pages)
    def test_hardware_limit_protocol(self):
        self.assertEqual(decode(BY_KEY["hardware_limit"],"SSVCTZMALIM 070"),"-10 dB")
        self.assertFalse(describe(BY_KEY["hardware_limit"],"-10 dB",{},"Stereo",True,True).writable)
