"""One panel, multiple independently managed amplifier instances."""
from homeassistant import config_entries

class AmpAdvocateConfigFlow(config_entries.ConfigFlow, domain="amp_advocate"):
    VERSION = 1
    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id("amp_advocate")
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="Amp Advocate", data={})
