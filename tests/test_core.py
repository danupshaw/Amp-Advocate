"""Offline regression tests; no HA or amplifier connections."""
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
root=Path(__file__).resolve().parents[1]
p=types.ModuleType("amp_advocate");p.__path__=[str(root/"custom_components/amp_advocate")];sys.modules[p.__name__]=p
from amp_advocate.model import Capability, Invalid, available_pages, same
from amp_advocate.protocol import BY_KEY, decode, describe, encode, parse_advertisement
from amp_advocate.mqtt_profile import validate_profile, decode as mqtt_decode, encode as mqtt_encode
from amp_advocate.entities import fingerprint, entity_ref, resolve_ref, stable_id, native_action

def sample():
    return {"namespace":"audio/test-amp","stale_after":60,"controls":[{"id":"volume","label":"Volume","page":"Overview","kind":"number","minimum":0,"maximum":60,"step":1,"state_topic":"audio/test-amp/volume/state","command_topic":"audio/test-amp/volume/set","risk":"routine","state_key":"value","command_key":"value"}]}
def xml(name,options=(),bounds=None):
    return "<Device_Info><feature><Control>1</Control><FuncName>"+name+"</FuncName>"+("<List>"+"".join("<Value><DispName>"+o+"</DispName></Value>" for o in options)+"</List>" if options else "")+("".join("<"+k+">"+str(v)+"</"+k+">" for k,v in zip(("MinValue","MaxValue","Step"),bounds)) if bounds else "")+"</feature></Device_Info>"
class Model(unittest.TestCase):
    def test_range(self):
        c=Capability("x","X",["Overview"],"number",1,writable=True,status="available",minimum=0,maximum=5,step=.5)
        for v in (False,float("nan"),float("inf"),6,2.3,"2"):
            with self.assertRaises(Invalid):c.validate(v)
        self.assertEqual(c.validate(2.5),2.5)
    def test_option_injection(self):
        c=Capability("x","X",["Overview"],"select","Auto",writable=True,status="available",options=["Auto"])
        with self.assertRaises(Invalid):c.validate("Auto\rPWON")
    def test_destructive(self):
        c=Capability("x","X",["Overview"],"toggle",False,writable=True,status="available",risk="destructive")
        with self.assertRaises(Invalid):c.validate(True)
    def test_pages(self):
        self.assertEqual(available_pages([Capability("x","X",["Sound"])]),["Overview","Sound","Amplifier settings"])
    def test_type_exactness(self):
        self.assertFalse(same(True,1));self.assertTrue(same(1,1.01,.5))
class Protocol(unittest.TestCase):
    def test_input_mode_distinct_from_source(self):
        s=BY_KEY["input_mode"];a=parse_advertisement(xml("InputMode",["Auto","HDMI","Digital","Analog","eARC"]))
        self.assertEqual(decode(s,"SDEARC"),"eARC")
        c=describe(s,"eARC",a,"Stereo",True,True)
        self.assertEqual(c.options,["Auto","HDMI","Digital","Analog"])
        self.assertEqual(encode(s,c,"Digital"),"SDDIGITAL")
        with self.assertRaises(Invalid):encode(s,c,"eARC")
    def test_unknown_or_stale_never_writes(self):
        s=BY_KEY["input_mode"]
        for v,a,f in [(None,{},True),("Auto",{},True),("Auto",{"InputMode":{}},False)]:
            self.assertFalse(describe(s,v,a,"Stereo",f,True).writable)
    def test_auro_range_conflict(self):
        s=BY_KEY["auro_strength"];a=parse_advertisement(xml("AuroMatic3DStrength",bounds=(0,15,1)))
        self.assertEqual(decode(s,"PSAUROST 00"),0)
        self.assertEqual(decode(s,"PSAUROST 15"),15)
        self.assertIsNone(decode(s,"PSAUROST 16"))
        c=describe(s,12,a,"AURO-3D",True,True)
        self.assertTrue(c.writable)
        self.assertEqual(encode(s,c,0),"PSAUROST 00")
        self.assertEqual(encode(s,c,15),"PSAUROST 15")
        self.assertFalse(describe(s,12,parse_advertisement(xml(s.xml,bounds=(1,16,1))),"AURO-3D",True,True).writable)
    def test_auro_context(self):
        s=BY_KEY["auro_preset"];a=parse_advertisement(xml(s.xml,["Small","Medium","Large","Movie","Speech"]))
        self.assertFalse(describe(s,"Small",a,"Stereo",True,True).writable)
        self.assertEqual(encode(s,describe(s,"Small",a,"AURO-3D",True,True),"Movie"),"PSAUROPR MOV")
        self.assertNotEqual(s.prefix,BY_KEY["auro_mode"].prefix)
    def test_sibling_reply(self):
        for key,line,expected in [("center_spread","PSCES OFF","Off"),("virtualizer","PSSPV OFF","Off"),("monitor","VSMONI1","TV 1"),("containment","PSCNTAMT 04",4)]:
            self.assertEqual(decode(BY_KEY[key],line),expected)
    def test_bad_xml(self):
        with self.assertRaises(Invalid):parse_advertisement("<!DOCTYPE x><x/>")
    def test_no_write_from_advertisement(self):
        s=BY_KEY["input_mode"];a=parse_advertisement(xml("InputMode",["Auto"]))
        self.assertFalse(describe(s,None,a,"Stereo",True,True).writable)
class MQTT(unittest.TestCase):
    def test_mapping(self):
        c=validate_profile(sample())["controls"][0]
        self.assertEqual(mqtt_decode(c,'{"value":25}'),25)
        self.assertEqual(mqtt_encode(c,25),'{"value": 25.0}')
        self.assertIsNone(mqtt_decode(c,'{"value":999}'))
        self.assertIsNone(mqtt_decode(c,'{"value":"NaN"}'))
    def test_topic_isolation(self):
        for target in ("audio/other/set","audio/test-amp/#","homeassistant/test/set","audio/test-amp/volume/state"):
            p=sample();p["controls"][0]["command_topic"]=target
            with self.assertRaises(Invalid):validate_profile(p)
    def test_dedicated_single_segment_root(self):
        p=sample();p["namespace"]="example-amp"
        c=p["controls"][0];c["state_topic"]="example-amp/state";c["command_topic"]="example-amp/set"
        self.assertEqual(validate_profile(p)["namespace"],"example-amp")
        for root in ("homeassistant","zigbee2mqtt","homeassistant/device","zigbee2mqtt/device"):
            p["namespace"]=root;c["state_topic"]=root+"/state";c["command_topic"]=root+"/set"
            with self.assertRaises(Invalid):validate_profile(p)
    def test_duplicate_cmd(self):
        p=sample();c=dict(p["controls"][0],id="other")
        p["controls"].append(c)
        with self.assertRaises(Invalid):validate_profile(p)
    def test_invalid_numeric(self):
        for value in (False,"0",float("inf")):
            p=sample();p["controls"][0]["minimum"]=value
            with self.assertRaises(Invalid):validate_profile(p)
    def test_sensitive_consequence(self):
        p=sample();p["controls"][0]["risk"]="sensitive"
        with self.assertRaises(Invalid):validate_profile(p)
class Identity(unittest.TestCase):
    def test_rename_and_ambiguity(self):
        e=SimpleNamespace(platform="mqtt",unique_id="abc",domain="number",entity_id="number.before",disabled_by=None)
        ref=entity_ref(e);i=stable_id(e);e.entity_id="number.after"
        self.assertEqual(stable_id(e),i);self.assertIs(resolve_ref([e],ref),e)
        self.assertIsNone(resolve_ref([e,e],ref));e.disabled_by="user"
        self.assertIsNone(resolve_ref([e],ref))
    def test_device_fingerprint(self):
        a=SimpleNamespace(identifiers={("mqtt","amp-a")});b=SimpleNamespace(identifiers={("mqtt","amp-b")})
        self.assertNotEqual(fingerprint(a,"mqtt"),fingerprint(b,"mqtt"))
        self.assertIsNone(fingerprint(a,"denon_marantz_avr"))
    def test_native_exact_target(self):
        e=SimpleNamespace(domain="media_player",entity_id="media_player.zone_two")
        c=Capability("x:volume","Volume",["Zones"])
        self.assertEqual(native_action(e,c,25),("media_player","volume_set",{"entity_id":"media_player.zone_two","volume_level":.25}))
if __name__=="__main__":unittest.main()

class AdditionalSafety(unittest.TestCase):
    def test_numeric_boolean_and_overflow(self):
        c=validate_profile(sample())["controls"][0]
        self.assertIsNone(mqtt_decode(c,'{"value":true}'))
        c["offset"]=-1e308;c["scale"]=1e-308
        with self.assertRaises(Invalid):mqtt_encode(c,20)
    def test_advertised_zone_count_without_enrollment(self):
        self.assertEqual(parse_advertisement("<root><DeviceZones>2</DeviceZones></root>")["__zones__"]["count"],2)
        self.assertNotIn("__zones__",parse_advertisement("<root><DeviceZones>999</DeviceZones></root>"))
