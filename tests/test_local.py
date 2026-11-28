"""Lokale Identität ohne Account, ausschließlich synthetische Daten."""
import asyncio
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('ato_local',ROOT/'custom_components/aipai_ato/local.py')
local=importlib.util.module_from_spec(spec);spec.loader.exec_module(local)


class IdentityTests(unittest.TestCase):
    def test_identity_is_not_measurement(self):
        result=local.parse_identity('10.0.0.7,1234567,false,W01','10.0.0.7')
        self.assertEqual(result,dict(host='10.0.0.7',serial='1234567',model='W01'))
        self.assertNotIn('temperature',result)
        for raw in ['A+','10.0.0.7,1234567,false,A8SE','10.0.0.8,1234567,false,W01','10.0.0.7,bad,false,W01']:
            with self.assertRaises(ValueError):local.parse_identity(raw,'10.0.0.7')
        with self.assertRaises(ValueError):local.parse_identity('10.0.0.7,1234567,false,W01','10.0.0.7','999')
        for host in ['example.invalid','8.8.8.8','127.0.0.1','0.0.0.0','169.254.1.1']:
            with self.assertRaises(ValueError):local.private_host(host)

    def test_native_identity_parser(self):
        executable=os.environ.get('ATO_NATIVE_DECODER')
        if not executable:self.skipTest('Nativer Decoder nicht gesetzt')
        cases=[{'type':'identity_fixture','host':'10.0.0.7','expected':expected,'raw':raw}
               for raw,expected in [('10.0.0.7,1234567,false,W01',''),('10.0.0.7,1234567,false,W01','1234567'),('10.0.0.7,1234567,false,W01','999'),('A+',''),('10.0.0.7,1234567,false,A8SE',''),('10.0.0.8,1234567,false,W01','')]]
        result=subprocess.run([executable],input='\n'.join(json.dumps(c) for c in cases)+'\n',text=True,capture_output=True,check=True)
        expected=[]
        for case in cases:
            try:expected.append(local.parse_identity(case['raw'],case['host'],case['expected'] or None))
            except ValueError:expected.append(None)
        self.assertEqual([json.loads(line) for line in result.stdout.splitlines()],expected)


class Stream:
    def __init__(self,body):self.body=body
    async def iter_chunked(self,size):
        for i in range(0,len(self.body),5):yield self.body[i:i+5]


class Response:
    status=200
    def __init__(self,body):self.content=Stream(body)
    async def __aenter__(self):return self
    async def __aexit__(self,*args):pass


class Session:
    def __init__(self,body):self.body=body;self.calls=[]
    def get(self,url,**kwargs):self.calls.append((url,kwargs));return Response(self.body)


class ClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_read_identity_no_account(self):
        session=Session(b'10.0.0.7,1234567,false,W01')
        state=await local.LocalAtoClient(session,'10.0.0.7','1234567').read()
        self.assertEqual(state['local_status'],'Erkannt')
        self.assertNotIn('temperature',state)
        url,options=session.calls[0]
        self.assertEqual(url,'http://10.0.0.7/?sta=getip&callback=1')
        self.assertFalse(options['allow_redirects'])
        self.assertNotIn('auth',options)
    async def test_large_or_wrong_device_never_becomes_available(self):
        for body in [b'x'*1025,b'10.0.0.7,7654321,false,W01']:
            with self.assertRaises(ValueError):await local.LocalAtoClient(Session(body),'10.0.0.7','1234567').read()


if __name__=='__main__':unittest.main()
