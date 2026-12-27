"""Integration boundary tests with mocked HA runtime; no network and no hardware."""
import sys,types,unittest,asyncio,time
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock,Mock
root=Path(__file__).resolve().parents[1]
if "amp_advocate" not in sys.modules:
    p=types.ModuleType("amp_advocate");p.__path__=[str(root/"custom_components/amp_advocate")];sys.modules[p.__name__]=p
# Stub only the HA boundary in the dependency-free runner.
def stub(name,**attrs):
    m=types.ModuleType(name);m.__dict__.update(attrs);sys.modules[name]=m;return m
ha=stub("homeassistant");core=stub("homeassistant.core",callback=lambda f:f)
helpers=stub("homeassistant.helpers");helpers.device_registry=stub("homeassistant.helpers.device_registry",async_get=lambda h:h.devices)
helpers.entity_registry=stub("homeassistant.helpers.entity_registry",async_get=lambda h:h.entities,async_entries_for_device=lambda r,d,**kw:[])
stub("homeassistant.helpers.storage",Store=lambda *a:NS(async_load=AsyncMock(return_value=None),async_save=AsyncMock()))
stub("homeassistant.config_entries",ConfigEntryState=NS(LOADED="loaded"))
from amp_advocate.runtime import Runtime,defaults
from amp_advocate.adapters import TopicAdapter,FabAdapter
from amp_advocate.model import Capability,Invalid

class FakeAmp:
    def __init__(self,key,sensitive=False):
        self.config={"id":key,"adapter":"mqtt"};self.lock=asyncio.Lock();self.last_command=0;self.results={};self.targets={}
        self.c=Capability("vol","Volume",["Overview"],"number",10,writable=True,status="available",minimum=0,maximum=50,step=1,risk="sensitive" if sensitive else "routine",consequence="Changes volume.")
        self.send=AsyncMock(return_value="reported")
    def caps(self):return [self.c]
class RuntimeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.hass=NS(devices=NS(devices={}),entities=NS(),config_entries=NS(async_entries=lambda d:[]))
        self.r=Runtime(self.hass,NS());self.r.runtime_version="0.2.0";self.a=FakeAmp("a",True);self.b=FakeAmp("b")
        self.r.adapters={"a":self.a,"b":self.b}
    async def asyncTearDown(self):
        if self.r.emit_handle:self.r.emit_handle.cancel()
    async def test_confirmation_target_value_user_and_replay(self):
        token=self.r.prepare("a","vol",20,"owner")["token"]
        with self.assertRaises(Invalid):await self.r.command("a","vol",20,"other",None,token)
        self.a.send.assert_not_awaited()
        token=self.r.prepare("a","vol",20,"owner")["token"]
        with self.assertRaises(Invalid):await self.r.command("a","vol",21,"owner",None,token)
        token=self.r.prepare("a","vol",20,"owner")["token"]
        self.assertEqual(await self.r.command("a","vol",20,"owner",None,token),{"verification":"reported"})
        self.b.send.assert_not_awaited()
        with self.assertRaises(Invalid):await self.r.command("a","vol",20,"owner",None,token)
    async def test_confirmation_stale_state(self):
        token=self.r.prepare("a","vol",20,"owner")["token"];self.a.c.value=11
        with self.assertRaises(Invalid):await self.r.command("a","vol",20,"owner",None,token)
        self.a.send.assert_not_awaited()
    async def test_busy_and_unavailable(self):
        await self.b.lock.acquire()
        with self.assertRaises(Invalid):await self.r.command("b","vol",20,"owner",None)
        self.b.lock.release();self.b.c.status="unavailable"
        with self.assertRaises(Invalid):await self.r.command("b","vol",20,"owner",None)
        self.b.send.assert_not_awaited()
    async def test_noop_and_timeout(self):
        out=await self.r.command("b","vol",10,"owner",None)
        self.assertIn("no command",out["verification"]);self.b.send.assert_not_awaited()
        self.b.send.side_effect=TimeoutError()
        out=await self.r.command("b","vol",20,"owner",None)
        self.assertIn("unconfirmed",out["verification"]);self.assertFalse(self.b.lock.locked())
    async def test_mqtt_only_without_fab(self):
        self.r.config=defaults();self.r.config["amplifiers"]=[{"id":"a","adapter":"mqtt","name":"A","hidden":False,"default_page":"Overview","advanced":False,"volume_limit":50,"profile":{"namespace":"audio/a","controls":[{"id":"v","label":"Volume","page":"Overview","kind":"number","minimum":0,"maximum":50,"step":1,"state_topic":"audio/a/state","command_topic":"audio/a/set","risk":"routine"}],"stale_after":60}}]
        self.r.adapters={};await self.r.rebuild()
        self.assertIsInstance(self.r.adapters["a"],TopicAdapter)
        self.assertFalse(self.r.adapters["a"].bound)
        self.assertFalse(self.r.adapters["a"].caps()[0].writable)
        await self.r.stop()
    async def test_mqtt_overlap(self):
        def row(a,ns):
            return {"id":a,"name":a,"adapter":"mqtt","profile":{"namespace":ns,"controls":[{"id":"v","label":"Status","page":"Overview","kind":"readout","state_topic":ns+"/state"}]}}
        cfg=defaults();cfg["amplifiers"]=[row("a","audio/a"),row("b","audio/a/second")]
        with self.assertRaises(Invalid):self.r.validate(cfg)
    async def test_incompatible_upstream_does_not_attach(self):
        self.r.fab_version="2.0.0";receiver=NS(register_callback=Mock())
        self.r.fab_entry=lambda _:NS(runtime_data=NS(receiver=receiver,controls=NS(command_lock=asyncio.Lock())))
        a=FabAdapter(self.r,{"adapter":"denon","name":"A","id":"a"})
        a.attach();self.assertIsNone(a.receiver);receiver.register_callback.assert_not_called()
    async def test_two_receiver_callback_isolation(self):
        a=FabAdapter(self.r,{"adapter":"denon","id":"a"});b=FabAdapter(self.r,{"adapter":"denon","id":"b"})
        a.on_telnet("Main","SD","EARC");self.assertEqual(a.values["input_mode"][0],"eARC")
        self.assertNotIn("input_mode",b.values)
        b.on_telnet("Zone2","PS","BAS 50");self.assertEqual(b.values["zone2_bass"][0],0)
        self.assertNotIn("zone2_bass",a.values)

    async def test_mqtt_fresh_ack_and_exact_nonretained_publish(self):
        self.r.mqtt_loaded=lambda:True
        callbacks={};publications=[]
        async def sub(h,topic,fn,qos):
            callbacks[topic]=fn
            return lambda:callbacks.pop(topic,None)
        async def pub(h,topic,payload,qos,retain):
            publications.append((topic,payload,qos,retain))
            callbacks["audio/test/state"](NS(payload="20",retain=False))
        mqtt=stub("homeassistant.components.mqtt",async_subscribe=sub,async_publish=pub)
        components=stub("homeassistant.components",mqtt=mqtt)
        row={"id":"a","adapter":"mqtt","volume_limit":50,"profile":{"namespace":"audio/test","stale_after":60,"controls":[{"id":"v","kind":"number","label":"Volume","page":"Overview","minimum":0,"maximum":100,"step":1,"unit":"%","risk":"routine","state_topic":"audio/test/state","command_topic":"audio/test/set"}]}}
        a=TopicAdapter(self.r,row)
        await a.start();self.assertEqual(publications,[])
        callbacks["audio/test/state"](NS(payload="10",retain=True))
        self.assertFalse(a.caps()[0].writable)
        callbacks["audio/test/state"](NS(payload="10",retain=False))
        c=a.caps()[0];self.assertTrue(c.writable);self.assertEqual(c.maximum,50)
        with self.assertRaises(Invalid):c.validate(51)
        self.assertEqual(await a.send(c,20,None),"matching fresh MQTT state")
        self.assertEqual(publications,[("audio/test/set","20.0",1,False)])
        await a.stop();self.assertEqual(callbacks,{})
    async def test_config_save_rolls_back_when_persistence_fails(self):
        self.r.adapters={}
        before=self.r.config.copy()
        self.r.store.async_save.side_effect=OSError()
        cfg=defaults();cfg["theme"]="dark"
        with self.assertRaises(OSError):await self.r.save(cfg)
        self.assertEqual(self.r.config,before)

    async def test_discovery_is_scoped_to_integration_entries(self):
        from amp_advocate.entities import FAB
        entries=[NS(domain=FAB,entry_id="denon-1"),NS(domain=FAB,entry_id="denon-2"),NS(domain="mqtt",entry_id="mqtt-1"),NS(domain="other",entry_id="other-1")]
        def device(entry,name):
            return NS(id=name,config_entries={entry.entry_id},identifiers={(entry.domain,name)},disabled_by=None,name_by_user=None,name=name,manufacturer="Example",model="Receiver",sw_version="1")
        devs={e.entry_id:device(e,e.entry_id) for e in entries}
        def entity(e):
            return NS(platform=e.domain,unique_id=e.entry_id+"-Main",domain="media_player",entity_id="media_player."+e.entry_id.replace("-","_"),disabled_by=None,original_name="Receiver",name=None)
        ents={e.entry_id:[entity(e)] for e in entries}
        helpers.device_registry.async_entries_for_config_entry=lambda reg,eid:[devs[eid]]
        helpers.entity_registry.async_entries_for_device=lambda reg,did,**kwargs:ents[did]
        self.hass.config_entries.async_entries=lambda domain:[e for e in entries if e.domain==domain]
        self.hass.devices.async_get=lambda did:devs.get(did)
        try:
            found=self.r.discover("advanced")
            self.assertEqual({(x["device_id"],x["adapter"]) for x in found},{("denon-1","denon"),("denon-2","denon"),("mqtt-1","entity")})
            cfg=defaults()
            cfg["amplifiers"]=[{"id":"amp"+str(i),"name":x["name"],"adapter":x["adapter"],"device_id":x["device_id"],"entities":[{"ref":x["entities"][0]["ref"],"page":"Overview","label":"Receiver"}] if x["entities"] else []} for i,x in enumerate(found)]
            clean=self.r.validate(cfg)
            self.assertEqual(len(clean["amplifiers"]),3)
            self.r.config=clean
            export=self.r.portable()
            self.assertTrue(all("device_id" not in x and "entry_id" not in x for x in export["amplifiers"]))
            self.assertEqual(export["amplifiers"][-1]["entity_schema"][0]["domain"],"media_player")
            bad=dict(cfg,amplifiers=cfg["amplifiers"]+[dict(cfg["amplifiers"][0],id="dup")])
            with self.assertRaises(Invalid):self.r.validate(bad)
        finally:
            helpers.entity_registry.async_entries_for_device=lambda r,d,**kwargs:[]
            helpers.device_registry.async_entries_for_config_entry=lambda r,e:[]
