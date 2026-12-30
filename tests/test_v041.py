"""Supplemental context regressions. All transport is mocked; no hardware."""
import asyncio, subprocess, types, unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch
from test_runtime import NS
from amp_advocate import adapters, protocol, supplemental
from amp_advocate.model import Capability, Invalid

def cap(id,value):
    return Capability(id,id,["Sound"],value=value,semantic=id,status="available")
AURO=("auro_preset","auro_strength","auro_mode")
ADVERTISED={protocol.BY_KEY[k].xml:({"bounds":[0,15,1]} if k=="auro_strength" else {"options":[label for label,_ in protocol.BY_KEY[k].choices]}) for k in AURO+("center_spread","neural","virtualizer","cinema_eq")}
class Harness:
    def __init__(self, cls=adapters.FabAdapter):
        self.now=1000.;self.mode="Stereo";self.main=NS(state="on",attributes={"source":"NET"})
        self.signal="PCM";self.channels="FL FR";self.answer=True;self.sent=[]
        self.receiver=NS(telnet_healthy=True,register_callback=Mock(),unregister_callback=Mock(),async_get_command=AsyncMock(return_value=""),async_send_telnet_commands=self.send)
        self.coord=NS(command_lock=asyncio.Lock())
        self.entry=NS(unique_id="fixture",entry_id="fixture",runtime_data=NS(receiver=self.receiver,controls=self.coord))
        self.runtime=NS(hass=NS(),fab_version="1.12.0",fab_entry=lambda c:self.entry,device=lambda c:NS(model="AVR-X3900H"),emit=Mock())
        self.a=cls(self.runtime,{"id":"fixture","adapter":"denon","name":"Fixture","volume_limit":100})
        self.a.native_caps=lambda:([cap("audio_format",self.signal),cap("input_signal",self.channels)],self.main,self.mode)
        self.a.attach();self.a.advertised=dict(ADVERTISED)
    async def send(self,q):
        self.sent.append(q)
        if self.answer:
            responses={"PSAUROPR ?":"AUROPR MED","PSAUROST ?":"AUROST 00","PSAUROMODE ?":"AUROMODE EXP","PSCES ?":"CES ON"}
            if q in responses:self.a.on_telnet("Main","PS",responses[q])
    def visible(self):
        return {c.id:c for c in self.a.caps()}
    def advance(self,seconds):self.now+=seconds
    def clock(self):
        return patch.object(adapters,"time",NS(monotonic=lambda:self.now,time=lambda:100000+self.now))

class SupplementalTests(unittest.IsolatedAsyncioTestCase):
    def test_original_failure(self):
        root=Path(__file__).resolve().parents[1]
        try:
            raw=subprocess.check_output(["git","show","v0.4.0:custom_components/amp_advocate/adapters.py"],cwd=root,stderr=subprocess.DEVNULL)
        except subprocess.CalledProcessError:
            # Local reconstructed baseline has the original code at HEAD.
            raw=subprocess.check_output(["git","show","HEAD:custom_components/amp_advocate/adapters.py"],cwd=root)
        old=types.ModuleType("amp_advocate.legacy_adapter");old.__package__="amp_advocate"
        exec(compile(raw,"v0.4.0/adapters.py","exec"),old.__dict__)
        h=Harness(old.FabAdapter)
        h.visible();h.mode="AURO-3D";h.visible()
        h.a.on_telnet("Main","PS","AUROPR MED")
        self.assertIn("auro_preset",h.visible())
        h.main.state="playing"
        self.assertNotIn("auro_preset",h.visible()) # exact prior destructive transition
        print("v0.4.0 reproduction: visible after unsolicited PS, absent after on→playing")
    async def test_transitions_and_sustained_visibility(self):
        h=Harness()
        with h.clock():
            self.assertNotIn("auro_preset",h.visible())
            for previous in ("Stereo","Dolby Surround","DTS Neural:X"):
                h.mode=previous;self.assertNotIn("auro_preset",h.visible())
                h.mode="AURO-3D";v=h.visible()
                self.assertEqual(v["auro_preset"].availability,"retrieving")
                self.assertFalse(v["auro_strength"].writable);self.assertIsNone(v["auro_strength"].value)
                self.assertNotIn("auro_mode",v)
                h.a.on_telnet("Main","PS","AUROPR MED") # early unsolicited, not verified
                h.main.state="playing";h.advance(2)
                await h.a.auto_sound_step()
                v=h.visible();self.assertEqual(v["auro_strength"].value,0);self.assertTrue(v["auro_strength"].writable)
                for i in range(30): # 150 simulated seconds, including freshness renewal
                    h.advance(5)
                    await h.a.auto_sound_step()
                    v=h.visible();self.assertIn("auro_preset",v);self.assertIn("auro_strength",v)
                    self.assertEqual(v["auro_preset"].value,"Medium")
                self.assertEqual(h.sent.count("PSAUROPR ?"),2*(("Stereo","Dolby Surround","DTS Neural:X").index(previous)+1))
            self.assertTrue(all(q.endswith("?") for q in h.sent))
    async def test_partial_state_retry_and_generation(self):
        h=Harness()
        with h.clock():
            h.mode="AURO-3D";h.visible();h.advance(2)
            await h.a.auto_sound_step();gen=h.a.sound.generation
            h.main.state="paused";h.main.attributes={}
            self.assertEqual(h.visible()["auro_strength"].value,0)
            self.assertEqual(h.a.sound.generation,gen)
            # Explicit format change invalidates values but not support.
            h.signal="DTS";v=h.visible();self.assertIn("auro_preset",v);self.assertIsNone(v["auro_preset"].value)
            h.a.on_telnet("Main","PS","AUROPR LAR")
            self.assertIsNone(h.visible()["auro_preset"].value)
            h.advance(3);h.answer=False
            await h.a.ask(protocol.BY_KEY["auro_preset"])
            self.assertEqual(h.visible()["auro_preset"].availability,"temporarily unavailable")
            for seconds in (3,10):
                h.advance(seconds);await h.a.ask(protocol.BY_KEY["auro_preset"])
            self.assertFalse(h.a.sound.due(protocol.BY_KEY["auro_preset"],h.now+1000))
            h.receiver.telnet_healthy=False
            self.assertFalse(h.visible()["auro_preset"].writable)
            h.receiver.telnet_healthy=True;h.answer=True;h.visible();h.advance(3)
            await h.a.auto_sound_step();self.assertEqual(h.visible()["auro_preset"].value,"Medium")
            h.signal="AURO-3D";h.channels="FL FR FHL FHR";v=h.visible();self.assertNotIn("auro_preset",v);self.assertIn("auro_mode",v)
            h.advance(3);await h.a.auto_sound_step();self.assertEqual(h.visible()["auro_mode"].value,"Channel Expansion")
    async def test_late_response_and_rejected_generation(self):
        h=Harness()
        with h.clock():
            h.mode="AURO-3D";h.visible();h.advance(2)
            async def late(q):
                h.mode="Stereo";h.a.observe_sound()
                h.a.on_telnet("Main","PS","AUROPR MED")
            h.receiver.async_send_telnet_commands=late
            self.assertIsNone(await h.a.ask(protocol.BY_KEY["auro_preset"]))
            h.mode="AURO-3D";h.visible();h.a.on_telnet("Main","PS","AUROPR MED")
            self.assertIsNone(h.visible()["auro_preset"].value)
            self.assertFalse(h.visible()["auro_preset"].writable)
    async def test_protocol_range_and_native_gate(self):
        h=Harness()
        with h.clock():
            h.mode="AURO-3D";h.visible();h.advance(2)
            await h.a.auto_sound_step()
            s=protocol.BY_KEY["auro_strength"];c=h.visible()[s.key]
            for n in range(16):
                self.assertEqual(protocol.decode(s,f"PSAUROST{n:02}"),n)
                self.assertEqual(protocol.encode(s,c,n),f"PSAUROST {n:02}")
            for raw in ("PSAUROST16","PSAUROST-1","PSAUROSTBAD","PSAUROST ?"):
                self.assertIsNone(protocol.decode(s,raw))
            for key in ("auro_preset","auro_mode"):
                spec=protocol.BY_KEY[key]
                for label,wire in spec.choices:self.assertEqual(protocol.decode(spec,spec.prefix+" "+wire),label)
            self.assertIsNone(protocol.decode(protocol.BY_KEY["auro_mode"],"PSAUROMODE M"))
            self.assertNotIn("auro_mode",h.visible())
            with self.assertRaises(Invalid):c.validate(16)
    def test_captured_x3900_advertisement(self):
        data=protocol.parse_advertisement((Path(__file__).parent/"fixtures/auro-x3900.xml").read_text())
        self.assertEqual(data["AuroMatic3DStrength"]["bounds"],[0,15,1])
        self.assertEqual(data["AuroMatic3DPreset"]["options"],["Small","Medium","Large","Movie","Speech"])
        self.assertEqual(data["Auro3DMode"]["options"],["Channel Expansion","Direct"])
    def test_no_advertisement_no_write(self):
        h=Harness()
        with h.clock():
            h.a.advertised={};h.mode="AURO-3D";h.visible()
            s=protocol.BY_KEY["auro_strength"]
            h.a.sound.answered(s.key,12,h.a.sound.generation,h.now)
            v=h.visible()[s.key];self.assertEqual(v.value,12);self.assertFalse(v.writable)
    def test_context_parser_and_audit(self):
        for mode,key,expected in [("Dolby Surround","center_spread",True),("Stereo","center_spread",False),("DTS:X","neural",True),("DTS Neural:X","neural",False),("AURO-3D","cinema_eq",True)]:
            ctx=supplemental.Context("on","NET",supplemental.mode_name(mode),"PCM","FL FR",None,True)
            self.assertEqual(supplemental.applicability(protocol.BY_KEY[key],ctx,"AVR-X3900H")[0],expected)
