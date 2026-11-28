"""Nur synthetische Daten; keine Herstellerzugänge und keine Geräteanfragen."""
import asyncio
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
package = types.ModuleType('ato_test')
package.__path__ = [str(ROOT / 'custom_components/aipai_ato')]
sys.modules['ato_test'] = package
from ato_test.protocol import decode


def fixture(**kwargs):
    return dict(type='readLog', temp='24.5', year=2026, month=11, day=3, hour=1, minute=2,
                waterMode=1, waterTime=30000, isrun=1,
                msg=json.dumps({'m11': ','.join(str(i) for i in range(1,32)) + ','}), **kwargs)


def cases():
    base = fixture()
    variants = [base, dict(base,tempPlus=0.5), dict(base,tempPlus=-1000),
                dict(base,temp=None), dict(base,temp=True), dict(base,temp='NaN'),
                dict(base,waterMode=0), dict(base,isrun=0), dict(base,isrun=2),
                dict(base,isrun=17,waterMode=17), dict(base,day=31),
                dict(base,month=2,day=29), dict(base,year=2024,month=2,day=29),
                dict(base,msg='broken'), dict(base,msg=json.dumps({'m11':'1,2,'})),
                dict(base,waterTime=False), dict(base,type='motorStart'), {},
                dict(base,msg={'m11':','.join(['0']*31)}), dict(base,minute='2'),
                dict(base,temp='Infinity'), dict(base,tempPlus=False)]
    return variants


class ProtocolTests(unittest.TestCase):
    def test_meanings(self):
        state = decode(fixture())
        self.assertEqual(state['temperature'],24.5)
        self.assertEqual(state['operation'],'Freigegeben')
        self.assertNotIn('pump_running',state)
        self.assertNotIn('liquid',state)
        self.assertEqual(state['duration'],30)
        self.assertEqual(state['daily_count'],3)
        self.assertEqual(state['monthly_count'],496)
        self.assertEqual(decode(dict(fixture(),waterMode=0))['daily_count'],None)
        self.assertEqual(decode(dict(fixture(),temp=None))['temperature'],None)
        self.assertEqual(decode(dict(fixture(),isrun=2))['operation'],'Wassermangel oder Pumpenfehler')

    def test_native_decoder_agrees(self):
        native = os.environ.get('ATO_NATIVE_DECODER')
        if not native:
            self.skipTest('ATO_NATIVE_DECODER nicht gesetzt; nativen Decoder separat bauen')
        samples = cases()
        result = subprocess.run([native], input='\n'.join(json.dumps(x) for x in samples)+'\n', text=True, capture_output=True, check=True)
        actual = [json.loads(line) for line in result.stdout.splitlines()]
        expected = []
        for sample in samples:
            try:
                expected.append(decode(sample))
            except ValueError:
                expected.append(None)
        self.assertEqual(actual,expected)


class ClientTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from ato_test.client import AtoClient
        self.mock = MagicMock()
        self.factory = patch('ato_test.client.mqtt.Client',return_value=self.mock)
        self.factory.start()
        self.client = AtoClient(dict(serial='123',host='example.invalid',port=8083,username='fixture',password='fixture'))

    async def asyncTearDown(self):
        await self.client.close()
        self.factory.stop()

    async def test_only_readlog(self):
        self.client.ready.set()
        self.mock.publish.return_value.rc = 0
        def published(*args, **kwargs):
            asyncio.get_running_loop().call_soon(self.client._deliver,decode(fixture()))
            return types.SimpleNamespace(rc=0)
        self.mock.publish.side_effect = published
        await self.client.read()
        args,kwargs=self.mock.publish.call_args
        self.assertEqual(args[0],'water/123/mob')
        self.assertEqual(set(json.loads(args[1])),{'type','month'})
        self.assertEqual(json.loads(args[1])['type'],'readLog')
        self.assertEqual(kwargs,dict(qos=0,retain=False))

    async def test_reject_retained_wrong_topic_and_non_read(self):
        self.client.pending=asyncio.get_running_loop().create_future()
        for topic,retain,payload in [('water/other/dev',False,fixture()),('water/123/dev',True,fixture()),('water/123/dev',False,{'type':'online'})]:
            self.client._message(None,None,types.SimpleNamespace(topic=topic,retain=retain,payload=json.dumps(payload).encode()))
        await asyncio.sleep(0)
        self.assertFalse(self.client.pending.done())
        self.client._message(None,None,types.SimpleNamespace(topic='water/123/dev',retain=False,payload=json.dumps(fixture()).encode()))
        await asyncio.sleep(0)
        self.assertEqual(self.client.pending.result()['temperature'],24.5)
        self.client.pending=None

    async def test_disconnect_and_cancel(self):
        self.client.ready.set()
        self.mock.publish.return_value.rc=0
        task=asyncio.create_task(self.client.read())
        await asyncio.sleep(0)
        self.client._lost()
        with self.assertRaises(ConnectionError):await task
        self.assertIsNone(self.client.pending)
        self.assertFalse(self.client.ready.is_set())


if __name__ == '__main__':
    unittest.main()
