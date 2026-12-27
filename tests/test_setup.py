"""Offline tests against sanitized upstream captures and synthetic enabled states."""
import sys,types,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
if "amp_advocate" not in sys.modules:
    p=types.ModuleType("amp_advocate");p.__path__=[str(root/"custom_components/amp_advocate")];sys.modules[p.__name__]=p
from amp_advocate import setup_api as web, speaker_setup as speakers
from amp_advocate.model import Invalid
from amp_advocate.protocol import parse_advertisement,BY_KEY,describe
fixture=Path(__file__).parent/"fixtures"
class Setup(unittest.TestCase):
    def video(self):
        return {("video",1):web.document((fixture/"video-menu-x3900.xml").read_text()),("video",3):web.document((fixture/"hdmi-x3900.xml").read_text())}
    def test_hdmi_capture(self):
        s=web.video_settings(self.video(),True)
        self.assertTrue(s["web:hdmi_control"].capability.value)
        self.assertEqual(s["web:hdmi_control"].payload(False),"<HDMIControl>2</HDMIControl>")
        self.assertFalse(s["web:passthrough"].capability.writable) # display=2
        self.assertEqual(s["web:power_off"].payload("Off"),"<PowerOffControl>3</PowerOffControl>")
        self.assertEqual(s["web:passthrough_source"].capability.value,"Last (Last)")
    def test_disabled_and_injection(self):
        s=web.video_settings(self.video(),False)
        self.assertFalse(s["web:arc"].capability.writable)
        with self.assertRaises(Invalid):s["web:arc"].payload(False)
        s=web.video_settings(self.video(),True)
        with self.assertRaises(Invalid):s["web:power_off"].payload("</PowerOffControl><Power>1</Power>")
    def test_restricted_local_ip(self):
        self.assertEqual(web.local_host("192.168.1.2"),"192.168.1.2")
        for host in ("localhost","127.0.0.1","8.8.8.8","169.254.169.254","224.0.0.1","192.168.1.1:80","::1","0.0.0.0","receiver.local"):
            with self.assertRaises(Invalid):web.local_host(host)
    def test_bad_xml(self):
        for xml in ("<", "<!DOCTYPE x><x/>", "<rx/>"):
            with self.assertRaises(Invalid):web.document(xml,"HDMISetup")
    def test_disabled_eq_capture(self):
        x=web.document((fixture/"eq-disabled-x3900.xml").read_text())
        self.assertIsNone(web.eq_curve(x))
    def test_eq_complete_and_context(self):
        tags="".join(f"<{x}>0</{x}>" for x in web.EQ_TAGS)
        raw=f"<GraphicEQ><Enable>1</Enable><SpeakerSelection>2</SpeakerSelection><SelectableSpeaker><Each>331</Each></SelectableSpeaker><AdjustEQ><Channel>1</Channel>{tags}</AdjustEQ></GraphicEQ>"
        docs={("audio",10):web.document(raw),("audio",1):web.document("<listSetupMenu><GraphicEQ gray='0'>3</GraphicEQ></listSetupMenu>"),("audio",9):web.document("<Audyssey><MultEq>0</MultEq></Audyssey>")}
        curve,caps=web.eq_settings(docs,True)
        self.assertEqual(curve.channels,{0:"Front L",1:"Front R"}); self.assertEqual(len(caps),9);self.assertTrue(all(c.writable for c in caps))
        bands=dict(curve.bands);bands["Eq63Hz"]=-5.5
        payload=web.document(curve.payload(bands))
        self.assertEqual(payload.findtext("AdjustEQ/Eq63Hz"),"-55")
        self.assertEqual(len(payload.find("AdjustEQ")),10)
        with self.assertRaises(Invalid):curve.payload({"Eq63Hz":-5})
        bands["Eq63Hz"]=99
        with self.assertRaises(Invalid):curve.payload(bands)
        docs[("audio",9)]=web.document("<Audyssey><MultEq>1</MultEq></Audyssey>")
        self.assertFalse(any(c.writable for c in web.eq_settings(docs,True)[1]))
    def test_wrong_channel_eq(self):
        tags="".join(f"<{x}>0</{x}>" for x in web.EQ_TAGS)
        raw=f"<GraphicEQ><Enable>1</Enable><SpeakerSelection>2</SpeakerSelection><SelectableSpeaker><Each>31</Each></SelectableSpeaker><AdjustEQ><Channel>1</Channel>{tags}</AdjustEQ></GraphicEQ>"
        self.assertIsNone(web.eq_curve(web.document(raw)))
    def test_video_input_slot_and_options(self):
        docs=self.video()
        docs[("video",1)]=web.document("<listSetupMenu><FourKEightKSignalFormatPerInput>3</FourKEightKSignalFormatPerInput></listSetupMenu>")
        docs[("video",14)]=web.document("<FourKEightKSignalFormatPerInput><Source display='3' index='4'><Name>Input 4</Name><Format>1</Format><MaxResolution>0</MaxResolution><List><Value>1</Value><Value>2</Value><Value>3</Value></List></Source><Source display='2' index='5'><Name>Input 5</Name><Format>1</Format></Source></FourKEightKSignalFormatPerInput>")
        result=web.video_settings(docs,True)
        c=result["web:signal_format:4"]
        self.assertEqual(c.capability.options,["Standard","Enhanced"])
        self.assertEqual(c.payload("Enhanced"),'<Format index="4">2</Format>')
        self.assertFalse(result["web:signal_format:5"].capability.writable)
    def test_xml_advertisement_zone_scope_and_step(self):
        raw="<Device_Info><FrontDisplay><Control>1</Control><FuncName>FrontDisplay</FuncName><Dimmer><Control>1</Control><List><Value><DispName>Bright</DispName></Value></List></Dimmer></FrontDisplay><Zone2Setup><Control>1</Control><FuncName>Zone2Setup</FuncName><Bass><Control>1</Control><FuncName>Bass</FuncName><MinValue>-10</MinValue><MaxValue>10</MaxValue><StepValue>1</StepValue></Bass></Zone2Setup></Device_Info>"
        a=parse_advertisement(raw)
        self.assertEqual(a["Zone2:Bass"]["bounds"],[-10,10,1]);self.assertNotIn("Bass",a);self.assertEqual(a["Dimmer"]["options"],["Bright"])
class Speaker(unittest.TestCase):
    def blocks(self):
        return {"speaker_config":["FRO YES","CEN YES","SUA NO","SBK NO","SBK 2SP","SWF 1SP"],"crossovers":["FRO FUL","CEN 080","SUA 080"],"speaker_distances":["FL 0360","FR 0360","SL 0300"],"calibration":["FL 50","FR 505","SBL 50","SW 45","SW2 50"]}
    def test_configured_only(self):
        g,ch=speakers.configured(self.blocks()["speaker_config"])
        self.assertEqual(ch,{"FL","FR","C","SW"});self.assertNotIn("SBK",g)
    def test_calibration_and_crossovers(self):
        docs={("speakers",4):web.document("<Distances><Unit>1</Unit></Distances>"),("speakers",6):web.document("<Crossovers><SelectableValue><List><Item>0</Item><Item>80</Item><Item>100</Item></List></SelectableValue></Crossovers>")}
        caps,t=speakers.settings(self.blocks(),docs,True)
        self.assertNotIn("speaker:calibration:SW2",t)
        self.assertEqual(t["speaker:calibration:FR"].cap.value,.5)
        self.assertEqual(t["speaker:calibration:FR"].wire(-.5),"SSLEVFR 495")
        self.assertEqual(t["speaker:crossovers"] if "speaker:crossovers" in t else t["speaker:crossover:CEN"].wire("100 Hz"),"SSCFRCEN 100")
        self.assertEqual(t["speaker:speaker_distances:FL"].wire(3.7),"SSSDEFL 0370")
        with self.assertRaises(Invalid):t["speaker:crossover:CEN"].wire("999 Hz")
    def test_missing_units_or_list_readonly(self):
        caps,t=speakers.settings(self.blocks(),{},True)
        self.assertNotIn("speaker:speaker_distances:FL",t)
        self.assertFalse(t["speaker:crossover:CEN"].cap.writable)
