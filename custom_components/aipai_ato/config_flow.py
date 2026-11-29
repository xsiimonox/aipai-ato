"""ATO verbinden; bestehende reine Anzeigeeinträge können umgestellt werden."""
import json
import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.helpers import selector

from .client import AtoClient
from .connection import normalize_connection
from .const import DOMAIN
from .local import LocalAtoClient, scan


class AtoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        return await self.async_step_lan()

    async def async_step_reconfigure(self, user_input=None):
        entry = self._get_reconfigure_entry()
        local_host = entry.data.get('local_host')
        if entry.data.get('connection') == 'local':
            local_host = entry.data['host']
        if local_host:
            self._identity = {'host': local_host, 'serial': entry.data['serial'],
                              'model': entry.data.get('model', 'W01')}
            return await self.async_step_lan_options()
        return await self.async_step_user()

    def _entry(self):
        return self._get_reconfigure_entry() if self.context.get('source') == 'reconfigure' else None

    async def _connect_device(self, data):
        entry = self._entry()
        await self.async_set_unique_id(data['serial'])
        if any(e.unique_id == data['serial'] and (entry is None or e.entry_id != entry.entry_id)
               for e in self._async_current_entries()):
            return self.async_abort(reason='already_configured')
        identity = getattr(self, '_identity', None)
        if identity and identity['serial'] != data['serial']:
            return self.async_abort(reason='wrong_device')
        if entry and entry.unique_id and entry.unique_id != data['serial']:
            return self.async_abort(reason='wrong_device')
        if data['connection'] == 'local':
            from homeassistant.helpers.aiohttp_client import async_get_clientsession
            client = LocalAtoClient(async_get_clientsession(self.hass), data['host'], data['serial'])
        else:
            client = AtoClient(data, self.hass.config.time_zone)
        try:
            await client.read()
        finally:
            await client.close()
        if identity and data['connection'] == 'cloud':
            data = dict(data, local_host=identity['host'], model=identity['model'])
        if entry:
            return self.async_update_reload_and_abort(
                entry, unique_id=data['serial'], title=data['name'], data=data,
                reason='reconfigure_successful',
            )
        return self.async_create_entry(title=data['name'], data=data)

    async def async_step_lan(self, user_input=None):
        if not hasattr(self, '_found'):
            try:
                self._found = {item['serial']: item for item in await scan(self.hass)}
            except (OSError, ValueError):
                self._found = {}
        if not self._found:
            return self.async_show_menu(
                step_id='lan_empty',
                menu_options={
                    'local_host': 'Lokale IP direkt prüfen',
                    'cloud_options': 'Optional: bisherigen Cloud-Zugriff einrichten',
                },
            )
        errors = {'serial': 'invalid_serial'} if user_input is not None else {}
        if user_input is not None and user_input.get('serial') in self._found:
            self._identity = self._found[user_input['serial']]
            return await self.async_step_lan_options()
        return self.async_show_form(step_id='lan', errors=errors, data_schema=vol.Schema({
            vol.Required('serial'): vol.In({serial: f"W01 · {item['host']} · {serial}" for serial, item in self._found.items()}),
        }))

    async def async_step_lan_options(self, user_input=None):
        return self.async_show_menu(
            step_id='lan_options',
            menu_options={
                'keep_local': 'Nur lokal erkennen',
                'cloud_options': 'MQTT-Messwerte verbinden',
                'choose_address': 'Lokale Adresse ändern',
            },
        )

    async def async_step_choose_address(self, user_input=None):
        return self.async_show_menu(
            step_id='choose_address',
            menu_options={
                'lan': 'Im LAN suchen',
                'local_host': 'IP direkt prüfen',
            },
        )

    async def async_step_keep_local(self, user_input=None):
        entry = self._entry()
        try:
            return await self._connect_device(dict(
                self._identity, connection='local', name=entry.title if entry else 'AiPai ATO',
            ))
        except (aiohttp.ClientError, TimeoutError, ConnectionError, OSError, ValueError):
            return self.async_show_form(step_id='keep_local', errors={'base': 'cannot_connect_local'})

    async def async_step_cloud_options(self, user_input=None):
        return self.async_show_menu(
            step_id='cloud_options',
            menu_options={
                'import_file': 'Verbindungsdatei laden (einfachster Weg)',
                'connect': 'Gerätezugang selbst eingeben',
            },
        )

    async def async_step_local_host(self, user_input=None):
        errors = {}
        if user_input is not None:
            from homeassistant.helpers.aiohttp_client import async_get_clientsession
            try:
                result = await LocalAtoClient(async_get_clientsession(self.hass), user_input['host']).read()
                self._identity = result['identity']
                return await self.async_step_lan_options()
            except (aiohttp.ClientError, TimeoutError, ConnectionError, OSError, ValueError):
                errors['base'] = 'cannot_connect_local'
        return self.async_show_form(step_id='local_host', errors=errors, data_schema=vol.Schema({vol.Required('host'): str}))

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
                data['name'] = user_input.get('name', '').strip() or (self._entry().title if self._entry() else 'AiPai ATO')
                try:
                    return await self._connect_device(data)
                except (aiohttp.ClientError, TimeoutError, ConnectionError, OSError, ValueError):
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
        identity = getattr(self, '_identity', None)
        if user_input is not None:
            serial = identity['serial'] if identity else user_input['serial'].strip()
            if not serial.isdecimal() or not serial.isascii() or len(serial) > 64:
                errors['serial'] = 'invalid_serial'
            elif not user_input['username'].strip() or not user_input['password']:
                errors['base'] = 'missing_access'
            else:
                data = dict(user_input, serial=serial, connection='cloud', host='mqtt.doseen.com', port=8083)
                data['name'] = data.get('name', '').strip() or (entry.title if entry else 'AiPai ATO')
                try:
                    return await self._connect_device(data)
                except (aiohttp.ClientError, TimeoutError, ConnectionError, OSError, ValueError):
                    errors['base'] = 'cannot_connect'
        fields = {
            vol.Optional('name', default=entry.title if entry else 'AiPai ATO'): str,
            vol.Required('username', default=old.get('username', '')): str,
            vol.Required('password'): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
        }
        if identity is None:
            fields[vol.Required('serial', default=old.get('serial', ''))] = str
        return self.async_show_form(step_id='connect', errors=errors, data_schema=vol.Schema(fields))

    # Ältere, bereits geöffnete Einrichtungsdialoge weiterführen.
    async def async_step_cloud(self, user_input=None):
        return await self.async_step_connect(user_input)
