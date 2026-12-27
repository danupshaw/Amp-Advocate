"""Amp Advocate Home Assistant integration."""
from pathlib import Path
import json
import logging
import inspect
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import Context
from homeassistant.components.websocket_api.messages import BASE_COMMAND_MESSAGE_SCHEMA
if type(BASE_COMMAND_MESSAGE_SCHEMA).__module__.startswith("probatio"):
    import probatio as vol
else:
    import voluptuous as vol
from .runtime import Runtime
from .model import Invalid
DOMAIN="amp_advocate"
STATIC="/amp_advocate_static"
_LOGGER=logging.getLogger(__name__)
async def async_setup(hass,config):
    shared=hass.data.setdefault(DOMAIN,{})
    if not shared.get("ws"):
        websocket_api.async_register_command(hass,request)
        websocket_api.async_register_command(hass,subscribe)
        shared["ws"]=True
    return True
async def async_setup_entry(hass,entry):
    shared=hass.data.setdefault(DOMAIN,{})
    root=Path(__file__).parent
    runtime=Runtime(hass,entry)
    runtime.runtime_version=await hass.async_add_executor_job(lambda:json.loads((root/"manifest.json").read_text())["version"])
    if not shared.get("static"):
        await hass.http.async_register_static_paths([StaticPathConfig(STATIC,str(root/"frontend"),cache_headers=False)])
        shared["static"]=True
    try:
        await runtime.start()
        extra={"handle_safe_area":True} if "handle_safe_area" in inspect.signature(panel_custom.async_register_panel).parameters else {}
        await panel_custom.async_register_panel(hass=hass,frontend_url_path=DOMAIN,webcomponent_name="amp-advocate-panel",module_url=f"{STATIC}/panel.js?v={runtime.runtime_version}",sidebar_title="Amp Advocate",sidebar_icon="mdi:amplifier",require_admin=True,embed_iframe=False,**extra)
    except Exception:
        await runtime.stop()
        raise
    shared["runtime"]=runtime
    return True
async def async_unload_entry(hass,entry):
    r=hass.data.get(DOMAIN,{}).pop("runtime",None)
    if r:await r.stop()
    frontend.async_remove_panel(hass,DOMAIN)
    return True
async def async_migrate_entry(hass,entry):
    return entry.version==1
async def async_remove_entry(hass,entry):
    from homeassistant.helpers.storage import Store
    await Store(hass,1,"amp_advocate.config").async_remove()
def authorized(hass,connection,msg):
    if not connection.user.is_admin:
        connection.send_error(msg["id"],"unauthorized","Administrator access required.")
        return None
    r=hass.data.get(DOMAIN,{}).get("runtime")
    if not r:connection.send_error(msg["id"],"not_loaded","Amp Advocate is not loaded.")
    return r
@websocket_api.websocket_command({vol.Required("type"):"amp_advocate/subscribe"})
@websocket_api.async_response
async def subscribe(hass,connection,msg):
    r=authorized(hass,connection,msg)
    if not r:return
    def notify():connection.send_event(msg["id"],{"changed":True})
    r.listeners.add(notify)
    connection.subscriptions[msg["id"]]=lambda:r.listeners.discard(notify)
    connection.send_result(msg["id"])
@websocket_api.websocket_command({vol.Required("type"):"amp_advocate/request",vol.Required("op"):str,vol.Optional("payload",default={}):dict})
@websocket_api.async_response
async def request(hass,connection,msg):
    r=authorized(hass,connection,msg)
    if not r:return
    p=msg["payload"];op=msg["op"];user=connection.user.id
    ctx=Context(user_id=user)
    try:
        if len(json.dumps(p,allow_nan=False))>150000:raise Invalid("Request is too large.")
        if op=="snapshot":result=r.snapshot()
        elif op=="config":result=r.config
        elif op=="discover":result=r.discover(p.get("tier","confirmed"),p.get("include_existing",False) is True)
        elif op=="players":result=r.players()
        elif op=="pair":result=await r.pair(p["amp"],p.get("ref"))
        elif op=="playback":result=await r.playback(p["amp"],p["action"],ctx)
        elif op=="save":result=await r.save(p)
        elif op=="prepare":result=r.prepare(p["amp"],p["capability"],p["value"],user)
        elif op=="command":result=await r.command(p["amp"],p["capability"],p["value"],user,ctx,p.get("token"))
        elif op=="refresh":await r.refresh(p["amp"],p.get("page"),p.get("channel"));result=r.snapshot()
        elif op=="diagnostics":result=r.diagnostic(p["amp"])
        elif op=="portable":result=r.portable()
        else:raise Invalid("Unsupported operation.")
        connection.send_result(msg["id"],result)
    except Invalid as ex:connection.send_error(msg["id"],"invalid_request",str(ex))
    except (KeyError,ValueError,TypeError):connection.send_error(msg["id"],"invalid_request","Invalid request or configuration.")
    except Exception:
        # Do not leak device addresses, MQTT values or upstream error details.
        _LOGGER.warning("Amp Advocate operation failed (%s)",op if op in {"snapshot","config","discover","save","prepare","command","refresh","diagnostics","portable"} else "unknown")
        connection.send_error(msg["id"],"operation_failed","Operation failed; check connection and refresh. No automatic retry.")
