"""Einrichtungslogik mit simuliertem HA-Rahmen, ohne HA-Installation oder Netz."""
import importlib
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from contextlib import contextmanager
from unittest.mock import AsyncMock, patch

ROOT = Path(__file__).resolve().parents[1]
package = types.ModuleType('ato_setup_test')
package.__path__ = [str(ROOT/'custom_components/aipai_ato')]
sys.modules[package.__name__] = package
from ato_setup_test.connection import normalize_connection


def fixture(**changes):
    return dict(serial='1234567',username='fixture-user',password='fixture-password',**changes)


class FakeFlow:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__()
    def __init__(self):
        self.context = {}; self.entries = []; self.existing = None
        async def executor(fn):return fn()
        self.hass = types.SimpleNamespace(config=types.SimpleNamespace(time_zone='Europe/Berlin'),async_add_executor_job=executor)
    def async_show_menu(self, **kwargs):return dict(type='menu',**kwargs)
    def async_show_form(self, **kwargs):return dict(type='form',**kwargs)
    async def async_set_unique_id(self, unique_id):self.unique_id=unique_id
    def _async_current_entries(self):return self.entries
    def _get_reconfigure_entry(self):return self.existing
    def async_abort(self, **kwargs):return dict(type='abort',**kwargs)
    def async_create_entry(self, **kwargs):return dict(type='create_entry',**kwargs)
    def async_update_reload_and_abort(self, entry, **kwargs):return dict(type='abort',entry=entry,**kwargs)


class FakeSelector:
    def __init__(self, config):self.config=config
    def __call__(self, value):return value


@contextmanager
def uploaded_file(hass, file_id):
    path=Path(file_id)
    try:yield path
    finally:path.unlink(missing_ok=True)


modules={
    'homeassistant':types.SimpleNamespace(config_entries=types.SimpleNamespace(ConfigFlow=FakeFlow)),
    'homeassistant.components':types.ModuleType('homeassistant.components'),
    'homeassistant.components.file_upload':types.SimpleNamespace(process_uploaded_file=uploaded_file),
    'homeassistant.helpers':types.SimpleNamespace(selector=types.SimpleNamespace(
        FileSelector=FakeSelector,FileSelectorConfig=dict,TextSelector=FakeSelector,
        TextSelectorConfig=dict,TextSelectorType=types.SimpleNamespace(PASSWORD='password'))),
}
with patch.dict(sys.modules,modules):
    flow_module=importlib.import_module('ato_setup_test.config_flow')


class ConnectionTests(unittest.TestCase):
    def test_private_file_validation(self):
        value=normalize_connection(fixture())
        self.assertEqual(value['connection'],'cloud')
        self.assertEqual(value['host'],'mqtt.doseen.com')
        for changes in ({'host':'example.invalid'},{'port':1883},{'path':'/else'},{'serial':'abc'},{'password':''}):
            data=fixture();data.update(changes)
            with self.assertRaises(ValueError):normalize_connection(data)


class FlowTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.flow=flow_module.AtoConfigFlow()
        self.client=types.SimpleNamespace(read=AsyncMock(return_value={}),close=AsyncMock())
        self.client_patch=patch.object(flow_module,'AtoClient',return_value=self.client)
        self.client_patch.start();self.addCleanup(self.client_patch.stop)
        self.scan_patch=patch.object(flow_module,'scan',AsyncMock(return_value=[]))
        self.scan_patch.start();self.addCleanup(self.scan_patch.stop)

    async def test_start_offers_real_connections_only(self):
        result=await self.flow.async_step_user()
        self.assertEqual(result['step_id'],'lan_empty')
        self.assertEqual(result['menu_options'], {
            'local_host': 'Lokale IP direkt prüfen',
            'cloud_options': 'Optional: bisherigen Cloud-Zugriff einrichten',
        })

    async def test_lan_found_needs_no_credentials(self):
        self.flow._found={'1234567':dict(host='10.0.0.7',serial='1234567',model='W01')}
        module=types.SimpleNamespace(async_get_clientsession=lambda hass:object())
        with patch.dict(sys.modules,{'homeassistant.helpers.aiohttp_client':module}), patch.object(flow_module,'LocalAtoClient',return_value=self.client):
            menu = await self.flow.async_step_lan({'serial':'1234567'})
            self.assertIn('cloud_options', menu['menu_options'])
            result = await self.flow.async_step_keep_local()
        self.assertEqual(result['data']['connection'],'local')
        self.assertNotIn('username',result['data'])
        self.assertNotIn('password',result['data'])
        self.client.read.assert_awaited_once()

    async def test_reconfigure_adds_mqtt_to_same_lan_entry(self):
        entry = types.SimpleNamespace(
            entry_id='fixture-entry', unique_id='1234567', title='Meine ATO',
            data={'connection':'local', 'serial':'1234567', 'host':'10.0.0.7', 'model':'W01'},
        )
        self.flow.context = {'source':'reconfigure'}
        self.flow.existing = entry
        menu = await self.flow.async_step_reconfigure()
        self.assertEqual(list(menu['menu_options'].items()), [
            ('keep_local', 'Nur lokal erkennen'),
            ('cloud_options', 'MQTT-Messwerte verbinden'),
            ('choose_address', 'Lokale Adresse ändern'),
        ])
        address = await self.flow.async_step_choose_address()
        self.assertEqual(address['menu_options'], {
            'lan': 'Im LAN suchen',
            'local_host': 'IP direkt prüfen',
        })
        access = await self.flow.async_step_cloud_options()
        self.assertEqual(access['menu_options'], {
            'import_file': 'Verbindungsdatei laden (einfachster Weg)',
            'connect': 'Gerätezugang selbst eingeben',
        })
        form = await self.flow.async_step_connect()
        self.assertNotIn('serial', {field.schema for field in form['data_schema'].schema})
        credentials = {'username':'fixture-user', 'password':'fixture-password'}
        self.client.read.side_effect = TimeoutError
        result = await self.flow.async_step_connect(credentials)
        self.assertEqual(result['errors']['base'], 'cannot_connect')
        self.assertEqual(entry.data['connection'], 'local')
        self.client.read.side_effect = None
        result = await self.flow.async_step_connect(credentials)
        self.assertIs(result['entry'], entry)
        self.assertEqual(result['title'], 'Meine ATO')
        self.assertEqual(result['data']['local_host'], '10.0.0.7')
        self.assertEqual(result['data']['serial'], entry.unique_id)
        self.assertEqual(result['data']['host'], 'mqtt.doseen.com')

    async def test_manual_waits_for_device(self):
        result=await self.flow.async_step_connect(fixture())
        self.assertEqual(result['type'],'create_entry')
        self.assertEqual(result['data']['connection'],'cloud')
        self.client.read.assert_awaited_once();self.client.close.assert_awaited_once()

    async def test_no_empty_entry_or_connection_on_bad_serial(self):
        data=fixture();data['serial']='wrong'
        result=await self.flow.async_step_connect(data)
        self.assertEqual(result['errors'],{'serial':'invalid_serial'})
        self.client.read.assert_not_awaited()

    async def test_connection_failure_cleans_up(self):
        self.client.read.side_effect=TimeoutError
        result=await self.flow.async_step_connect(fixture())
        self.assertEqual(result['type'],'form')
        self.assertEqual(result['errors']['base'],'cannot_connect')
        self.client.close.assert_awaited_once()

    async def test_existing_display_can_be_connected_without_deletion(self):
        self.flow.context={'source':'reconfigure'}
        self.flow.existing=types.SimpleNamespace(entry_id='fixture-entry',unique_id=None,title='Meine ATO',data={'connection':'entities','pump':'sensor.fixture'})
        result=await self.flow.async_step_connect(fixture())
        self.assertEqual(result['reason'],'reconfigure_successful')
        self.assertIs(result['entry'],self.flow.existing)
        self.assertEqual(result['unique_id'],'1234567')
        self.assertNotIn('pump',result['data'])

    async def test_wrong_device_and_duplicate_rejected_before_network(self):
        self.flow.context={'source':'reconfigure'}
        self.flow.existing=types.SimpleNamespace(entry_id='fixture-entry',unique_id='7654321',title='Meine ATO',data={})
        result=await self.flow.async_step_connect(fixture())
        self.assertEqual(result['reason'],'wrong_device')
        self.flow.context={};self.flow.entries=[self.flow.existing]
        data=fixture();data['serial']='7654321'
        result=await self.flow.async_step_connect(data)
        self.assertEqual(result['reason'],'already_configured')
        self.client.read.assert_not_awaited()

    async def test_file_supplies_serial_and_access_then_is_removed(self):
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/'private.json';file.write_text(json.dumps(fixture()))
            result=await self.flow.async_step_import_file({'connection_file':str(file)})
            self.assertFalse(file.exists())
        self.assertEqual(result['type'],'create_entry')
        self.assertEqual(result['data']['serial'],'1234567')
        self.client.read.assert_awaited_once()


if __name__=='__main__':unittest.main()
