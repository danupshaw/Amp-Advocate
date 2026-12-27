"""Player identity and command lifecycle regressions, fictional registry."""
import asyncio
import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock
import test_runtime
from test_runtime import stub
from amp_advocate.players import inventory, action_plan, presentation
from amp_advocate.model import Invalid

def player(uid,name,platform="wiim",device=None,disabled=None):
    return NS(domain="media_player",entity_id="media_player."+uid,platform=platform,unique_id=uid,
              name=name,original_name=name,device_id=device,disabled_by=disabled)
def device(id,ids=(),connections=(),model="",manufacturer=""):
    return NS(id=id,identifiers=ids,connections=connections,model=model,manufacturer=manufacturer,disabled_by=None)
class Media(unittest.TestCase):
    def test_typed_aliases_not_names_and_groups(self):
        uuid="abcdabcd-1234-4321-abcd-012345678901"
        devices={d.id:d for d in [device("a",[("wiim","uuid:"+uuid)]),device("b",[("music_assistant","wiim_uuid:"+uuid)]),device("c"),device("d",[("apple_tv","abc")],[("mac","AA:BB:CC:DD:EE:FF")]),device("e",[("music_assistant","apaabbccddeeff")],manufacturer="AirPlay"),device("f",model="Speaker Group")]}
        entries=[player("native","Streamer",device="a"),player("ma","Streamer","music_assistant","b"),player("display","Streamer","music_assistant","c"),player("atv","Apple","apple_tv","d"),player("airplay","Apple","music_assistant","e"),player("group","Group","alexa_media","f"),player("hidden","Hidden",disabled="user")]
        rows={r["id"]:r for r in inventory(entries,devices.get,lambda _:None)}
        indexed={r["entity"]:r for r in rows.values()}
        get=lambda x:indexed["media_player."+x]
        self.assertEqual(len(rows),6)
        self.assertEqual(get("native")["identity"],get("ma")["identity"])
        self.assertNotEqual(get("native")["identity"],get("display")["identity"])
        self.assertEqual(get("atv")["identity"],get("airplay")["identity"])
        self.assertTrue(get("group")["group"])
        self.assertFalse(get("group")["available"])
        self.assertEqual(get("native")["alternatives"],2)
    def test_action_limits_and_proof(self):
        p={"available":True,"caps":["volume","mute","next","seek","repeat"],"maximum":55,"duration":120}
        svc,value,proof=action_plan(p,"volume",41)
        self.assertEqual((svc,value),("volume_set",{"volume_level":.41}))
        self.assertFalse(proof({"volume":.32}));self.assertTrue(proof({"volume":.41}))
        for action,v in [("volume",56),("volume",float("nan")),("volume",True),("mute","true"),("seek",121),("repeat","invalid"),("arbitrary",None)]:
            with self.assertRaises(Invalid):action_plan(p,action,v)
        self.assertIsNone(action_plan(p,"next",None)[2])
    def test_unknown_player_no_fabricated_controls(self):
        stub("homeassistant.components.media_player",MediaPlayerEntityFeature=NS(VOLUME_SET=4,VOLUME_MUTE=8,PLAY=16))
        p=presentation(player("test","Test"),None,NS(state="unavailable",attributes={"supported_features":28}))
        self.assertEqual(p["caps"],[]);self.assertIsNone(p["volume"]);self.assertIsNone(p["muted"])
class Lifecycle(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.base=test_runtime.RuntimeTests();await self.base.asyncSetUp();self.r=self.base.r;self.a=self.base.b
    async def asyncTearDown(self):await self.base.asyncTearDown()
    async def test_pending_duplicate_and_other_device(self):
        started=asyncio.Event();finish=asyncio.Event()
        async def send(*args):
            self.r.phase("b","vol","awaiting");started.set();await finish.wait();return "reported"
        self.a.send=AsyncMock(side_effect=send)
        task=asyncio.create_task(self.r.command("b","vol",20,"owner",None));await started.wait()
        self.assertEqual(self.r.operations["b"]["vol"]["phase"],"awaiting")
        self.assertEqual(self.a.c.value,10)
        with self.assertRaises(Invalid):await self.r.command("b","vol",20,"owner",None)
        other=self.base.a;token=self.r.prepare("a","vol",30,"owner")["token"]
        await self.r.command("a","vol",30,"owner",None,token)
        finish.set();await task
        self.assertEqual(self.r.operations["b"]["vol"]["phase"],"confirmed")
        self.a.send.assert_awaited_once()
    async def test_timeout_classification(self):
        self.a.send.side_effect=TimeoutError()
        await self.r.command("b","vol",20,"owner",None)
        self.assertEqual(self.r.operations["b"]["vol"]["phase"],"unverified")
        self.r.begin("b","momentary",None);self.r.finish("b","momentary","sent — one-shot action, no independent readback")
        self.assertEqual(self.r.operations["b"]["momentary"]["phase"],"dispatched")
