import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import test_ti_inventory as fixtures
import managed_updates as updates

class UpdateTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    def metadata(self,arch='x64',data=b'fake installer, never executed'):
        v='0.8.1';name='PRINTER-TAB-Instalador-'+v+('-x86' if arch=='x86' else '')+'.exe'
        return dict(name=name,state='uploaded',browser_download_url='https://github.com/'+updates.REPO+'/releases/download/v'+v+'/'+name,size=len(data),digest='sha256:'+hashlib.sha256(data).hexdigest())
    def test_origin_digest_and_architecture(self):
        item=self.metadata();self.assertEqual(updates.package([item],'0.8.1','x64'),item)
        for key,value in [('digest','sha256:bad'),('browser_download_url','https://example.test/a.exe'),('size',updates.MAX_PACKAGE+1),('state','new')]:
            with self.assertRaises(ValueError):updates.package([dict(item,**{key:value})],'0.8.1','x64')
        with self.assertRaises(ValueError):updates.package([item],'0.8.1','x86')
        with self.assertRaises(ValueError):updates.version('0.8.1/../../test')
        with self.assertRaises(ValueError):updates.SafeRedirect().redirect_request(None,None,302,'',{},'http://github.com/test')
    def test_schedule_bootstrap_server_and_version_confirmation(self):
        ids=[]
        for name,capable,server in [('Modern',True,False),('Legacy',False,False),('Server',True,True)]:
            pc=self.service.register_pc(name,[]);ids.append(pc['id']);updates.report_version(self.service,pc['id'],dict(app_version='0.8.0',architecture='x86',update_capable=capable,server_host=server,os_name='Windows fixture'))
        with patch.object(updates,'release_assets',return_value=[self.metadata('x86')]):result=updates.schedule(self.service,dict(devices=ids,version='0.8.1'))
        self.assertEqual(result['scheduled'],1);self.assertEqual(len(result['skipped']),2);task=updates.pending(self.service,ids[0]);self.assertIsNotNone(task)
        with self.assertRaises(PermissionError):updates.status(self.service,ids[1],dict(id=task['id'],status='ready'))
        updates.report_version(self.service,ids[0],dict(app_version='0.8.1',architecture='x86'));self.assertIsNone(updates.pending(self.service,ids[0]))
        self.assertEqual(next(d for d in updates.fleet(self.service)['devices'] if d['id']==ids[0])['os_name'],'')
    def test_stage_integrity_and_print_job_deferral(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder)/'agent';home.mkdir();config={'server_id':'test-server'};(home/'agent.json').write_text(json.dumps(config));task={'id':'12345678-1234-1234-1234-123456789abc','version':'0.8.1'};payload=b'fake installer, never executed'
            class Opener:
                def open(self,*a,**kw):return io.BytesIO(payload)
            with patch.object(updates,'release_assets',return_value=[self.metadata()]),patch.object(updates.urllib.request,'build_opener',return_value=Opener()):record=updates.stage(home,config,task)
            record['ready']=True;(home/'update-ready.json').write_text(json.dumps(record));self.assertTrue(updates.ready(home)['ready'])
            (home/'inflight.json').write_text('{}');self.assertFalse(updates.ready(home)['ready']);(home/'inflight.json').unlink()
            Path(record['installer']).write_bytes(b'tampered')
            with self.assertRaises(ValueError):updates.ready(home)
            with patch.object(updates,'release_assets',return_value=[dict(self.metadata(),digest='sha256:'+'0'*64)]),patch.object(updates.urllib.request,'build_opener',return_value=Opener()):
                with self.assertRaises(ValueError):updates.stage(home,config,task)
