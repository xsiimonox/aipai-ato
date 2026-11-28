"""ATO verbinden; bestehende reine Anzeigeeinträge können umgestellt werden."""
import json
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.helpers import selector

from .client import AtoClient
from .connection import normalize_connection
from .const import DOMAIN


class AtoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        return self.async_show_menu(step_id='user', menu_options=['import_file', 'connect'])

    async def async_step_reconfigure(self, user_input=None):
        return await self.async_step_user()

    def _entry(self):
        return self._get_reconfigure_entry() if self.context.get('source') == 'reconfigure' else None

    async def _connect_device(self, data):
        entry = self._entry()
        await self.async_set_unique_id(data['serial'])
        if any(e.unique_id == data['serial'] and (entry is None or e.entry_id != entry.entry_id)
               for e in self._async_current_entries()):
            return self.async_abort(reason='already_configured')
        if entry and entry.unique_id and entry.unique_id != data['serial']:
            return self.async_abort(reason='wrong_device')
        client = AtoClient(data, self.hass.config.time_zone)
        try:
            await client.read()
        finally:
            await client.close()
        if entry:
            return self.async_update_reload_and_abort(
                entry, unique_id=data['serial'], title=data['name'], data=data,
                reason='reconfigure_successful',
            )
        return self.async_create_entry(title=data['name'], data=data)

    async def async_step_import_file(self, user_input=None):
        errors = {}
        if user_input is not None:
            def read_upload():
                with process_uploaded_file(self.hass, user_input['connection_file']) as path:
                    if path.stat().st_size > 16384:
                        raise ValueError('Verbindungsdatei zu groß')
                    return normalize_connection(json.loads(path.read_text(encoding='utf-8')))
            try:
                data = await self.hass.async_add_executor_job(read_upload)
            except (ValueError, OSError, UnicodeError, TypeError):
                errors['base'] = 'invalid_file'
            else:
                data['name'] = user_input.get('name', '').strip() or 'AiPai ATO'
                try:
                    return await self._connect_device(data)
                except (TimeoutError, ConnectionError, OSError, ValueError):
                    errors['base'] = 'cannot_connect_file'
        entry = self._entry()
        return self.async_show_form(step_id='import_file', errors=errors, data_schema=vol.Schema({
            vol.Optional('name', default=entry.title if entry else 'AiPai ATO'): str,
            vol.Required('connection_file'): selector.FileSelector(selector.FileSelectorConfig(accept='.json')),
        }))

    async def async_step_connect(self, user_input=None):
        errors = {}
        entry = self._entry()
        old = entry.data if entry else {}
        if user_input is not None:
            serial = user_input['serial'].strip()
            if not serial.isdecimal() or not serial.isascii() or len(serial) > 64:
                errors['serial'] = 'invalid_serial'
            elif not user_input['username'].strip() or not user_input['password']:
                errors['base'] = 'missing_access'
            else:
                data = dict(user_input, serial=serial, connection='cloud', host='mqtt.doseen.com', port=8083)
                data['name'] = data.get('name', '').strip() or 'AiPai ATO'
                try:
                    return await self._connect_device(data)
                except (TimeoutError, ConnectionError, OSError, ValueError):
                    errors['base'] = 'cannot_connect'
        return self.async_show_form(step_id='connect', errors=errors, data_schema=vol.Schema({
            vol.Optional('name', default=entry.title if entry else 'AiPai ATO'): str,
            vol.Required('serial', default=old.get('serial', '')): str,
            vol.Required('username', default=old.get('username', '')): str,
            vol.Required('password'): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
        }))

    # Ältere, bereits geöffnete Einrichtungsdialoge weiterführen.
    async def async_step_cloud(self, user_input=None):
        return await self.async_step_connect(user_input)
