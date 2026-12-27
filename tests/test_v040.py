"""Fictional media and snapshot failures; no live actions."""
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock
from test_v030 import player, stub
import test_runtime
from amp_advocate.artwork import artwork_key, artwork_sources, safe_artwork
from amp_advocate.players import presentation

class Artwork(unittest.TestCase):
    def setUp(self):
        stub("homeassistant.components.media_player",MediaPlayerEntityFeature=NS(VOLUME_SET=4,VOLUME_MUTE=8,PLAY=16,TURN_ON=128))
    def test_proxy_first_local_http_and_self_signed_https(self):
        proxy="/api/media_player_proxy/media_player.example?token=fixture&cache=one"
        for original in ["http://192.168.1.10/art","https://player.local/img","https://192.168.1.10/art"]:
            self.assertEqual(artwork_sources({"entity_picture_local":proxy,"entity_picture":original}),[proxy])
        self.assertEqual(artwork_sources({"entity_picture_local":proxy,"entity_picture":"https://example.com/art"}),[proxy,"https://example.com/art"])
    def test_security(self):
        for u in ["//example.com/a","javascript:alert(1)","/api/media_player_proxy/../x","/api/media_player_proxy/media_player.abc%2f","https://user:pw@example.com/a","https://example.com/api/media_player_proxy/media_player.foo?token=test","https://127.0.0.1/a","https://localhost/a","https://example.com/\n","http://example.com/art","data:image/svg+xml,x"]:
            self.assertIsNone(safe_artwork(u),u)
    def test_cache_or_track_change(self):
        a={"media_title":"One","entity_picture":"https://example.com/art","entity_picture_local":"/api/media_player_proxy/media_player.example?cache=1"}
        key=artwork_key("media_player.one",a,artwork_sources(a))
        self.assertNotEqual(key,artwork_key("media_player.two",a,artwork_sources(a)))
        a["media_title"]="Two";self.assertNotEqual(key,artwork_key("media_player.one",a,artwork_sources(a)))
        key=artwork_key("media_player.one",a,artwork_sources(a))
        a["entity_picture_local"]=a["entity_picture_local"].replace("1","2")
        self.assertNotEqual(key,artwork_key("media_player.one",a,artwork_sources(a)))
    def test_off_isolated_from_stale_metadata(self):
        state=NS(state="off",attributes={"source":"Stale","media_title":"Old","volume_level":.7,"is_volume_muted":True,"supported_features":156})
        p=presentation(player("apple","TV","apple_tv"),None,state)
        self.assertEqual(p["caps"],["on"]);self.assertEqual(p["icon"],"tv")
        for k in ("source","title","volume","muted","artwork"):self.assertIsNone(p[k])
        state.state="paused";p=presentation(player("apple","TV","apple_tv"),None,state)
        self.assertEqual(p["title"],"Old");self.assertEqual(p["volume"],.7)

class Isolation(unittest.IsolatedAsyncioTestCase):
    async def test_partial_snapshot(self):
        base=test_runtime.RuntimeTests();await base.asyncSetUp()
        r=base.r;r.integrated=lambda a,c:None;r.paired=lambda c:None;r.device=lambda c:None
        for a in r.adapters.values():
            a.config.update(name=a.config["id"],hidden=False,advanced=False,default_page="Overview");a.latency=None
        good=r.snapshot();self.assertEqual(good["amplifiers"][0]["capabilities"][0]["value"],10)
        base.a.caps=Mock(side_effect=OSError("private detail"))
        for i in range(3):out=r.snapshot()["amplifiers"]
        self.assertFalse(out[0]["capabilities"][0]["writable"]);self.assertEqual(out[0]["capabilities"][0]["value"],10)
        self.assertTrue(out[0]["snapshot_health"]["degraded"]);self.assertNotIn("private detail",str(out))
        self.assertTrue(out[1]["capabilities"][0]["writable"])
        base.a.caps=lambda:[base.a.c]
        self.assertFalse(r.snapshot()["amplifiers"][0]["snapshot_health"]["degraded"])
