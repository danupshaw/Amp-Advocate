"""Real HA package/API lifecycle smoke in an isolated temporary config directory."""
import asyncio,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock,Mock
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntries
from homeassistant.components import frontend
from homeassistant.helpers import device_registry as dr, entity_registry as er
from custom_components import amp_advocate as app
from custom_components.amp_advocate.config_flow import AmpAdvocateConfigFlow

async def main():
    with tempfile.TemporaryDirectory() as directory:
        hass=HomeAssistant(directory)
        hass.config_entries=ConfigEntries(hass,{})
        await hass.config_entries.async_initialize()
        if hasattr(dr,"async_setup"):dr.async_setup(hass)
        await dr.async_load(hass)
        await er.async_load(hass)
        hass.http=SimpleNamespace(async_register_static_paths=AsyncMock())
        entry=SimpleNamespace(version=1)
        assert await app.async_setup(hass,{})
        assert await app.async_migrate_entry(hass,entry)
        assert not await app.async_migrate_entry(hass,SimpleNamespace(version=9))
        assert await app.async_setup_entry(hass,entry)
        assert ("amp_advocate" in hass.data.get(frontend.DATA_PANELS,{}))
        assert hass.http.async_register_static_paths.await_count==1
        runtime=hass.data["amp_advocate"]["runtime"]
        assert runtime.snapshot()["amplifiers"]==[]
        assert runtime.runtime_version=="0.4.1"
        # Actual HA registered WS handlers; exercise authorization guard
        assert "amp_advocate/request" in hass.data["websocket_api"]
        assert "amp_advocate/subscribe" in hass.data["websocket_api"]
        admin=SimpleNamespace(user=SimpleNamespace(is_admin=True),send_error=Mock())
        guest=SimpleNamespace(user=SimpleNamespace(is_admin=False),send_error=Mock())
        assert app.authorized(hass,admin,{"id":1}) is runtime
        assert app.authorized(hass,guest,{"id":2}) is None
        guest.send_error.assert_called_once()
        cfg=runtime.config.copy();cfg["theme"]="dark"
        ref={"domain":"media_player","platform":"mqtt","unique_id":"fixture_existing_player"}
        row={"id":"fixture","adapter":"mqtt","name":"Fixture amplifier","hidden":False,"default_page":"Overview","volume_limit":65,"advanced":False,"icon":"amplifier","paired_player":ref,"profile":{"namespace":"fixture/amp","controls":[{"id":"status","label":"Status","page":"Overview","kind":"readout","state_topic":"fixture/amp/status"}],"stale_after":60}}
        # Seed the v0.4.0-compatible storage format, including a player currently unavailable.
        runtime.config["amplifiers"]=[row]
        cfg["amplifiers"]=[{**row,"media_appearance":"gradient"}]
        await runtime.save(cfg)
        assert runtime.config["amplifiers"][0]["paired_player"]==ref
        assert await app.async_unload_entry(hass,entry)
        assert not ("amp_advocate" in hass.data.get(frontend.DATA_PANELS,{}))
        assert await app.async_setup_entry(hass,entry)
        assert hass.data["amp_advocate"]["runtime"].config["theme"]=="dark"
        saved=hass.data["amp_advocate"]["runtime"].config["amplifiers"][0]
        assert saved["paired_player"]==ref and saved["volume_limit"]==65 and saved["media_appearance"]=="gradient"
        assert hass.http.async_register_static_paths.await_count==1
        assert await app.async_unload_entry(hass,entry)
        await app.async_remove_entry(hass,entry)
        assert not ("amp_advocate" in hass.data.get(frontend.DATA_PANELS,{}))
        assert not Path(directory,".storage","amp_advocate.config").exists()
        await hass.async_block_till_done()
        print("Real HA API setup, admin guard, sidebar, save/reload, migration and removal passed.")
asyncio.run(main())
