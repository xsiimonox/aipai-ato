"""Lesende ATO-Cloudanbindung oder vorhandene HA-Entitäten einrichten."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .client import AtoClient
from .const import DOMAIN, ROLES


class AtoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        return self.async_show_menu(step_id="user", menu_options=["cloud", "entities"])

    async def async_step_cloud(self, user_input=None):
        errors = {}
        if user_input is not None:
            serial = user_input["serial"].strip()
            if not serial.isdecimal() or not serial.isascii():
                errors["serial"] = "invalid_serial"
            else:
                await self.async_set_unique_id(serial)
                self._abort_if_unique_id_configured()
                data = dict(user_input, serial=serial, connection="cloud")
                client = AtoClient(data, self.hass.config.time_zone)
                try:
                    await client.read()
                except (TimeoutError, ConnectionError, OSError, ValueError):
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(title=data["name"], data=data)
                finally:
                    await client.close()
        return self.async_show_form(step_id="cloud", errors=errors, data_schema=vol.Schema({
            vol.Required("name", default="AiPai ATO"): str,
            vol.Required("serial"): str,
            vol.Required("host", default="mqtt.doseen.com"): str,
            vol.Required("port", default=8083): vol.All(vol.Coerce(int), vol.Range(min=1, max=65535)),
            vol.Required("username"): str,
            vol.Required("password"): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
        }))

    async def async_step_entities(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title=user_input["name"], data=dict(user_input, connection="entities"))
        fields = {vol.Required("name", default="AiPai ATO"): str}
        for role in ROLES:
            fields[vol.Optional(role)] = selector.EntitySelector(selector.EntitySelectorConfig(
                domain=["sensor", "binary_sensor", "switch"] if role != "temperature" else ["sensor"]
            ))
        return self.async_show_form(step_id="entities", data_schema=vol.Schema(fields))
