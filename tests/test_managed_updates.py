import hashlib
from contextlib import closing
import io
import json
import os
import time
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch,MagicMock
import test_ti_inventory as fixtures
import managed_updates as updates

class UpdateHttpTest(unittest.TestCase):
    setUp=fixtures.TIHttpTest.setUp
    tearDown=fixtures.TIHttpTest.tearDown
    request=fixtures.TIHttpTest.request
    def test_console_schedule_reaches_080_client_and_confirms_new_version(self):
        pc=self.service.register_pc('Cliente 0.8.0',[])
        heartbeat=dict(app_version='0.8.0',architecture='x86',update_capable=True,server_host=False,os_name='Windows fixture')
        self.assertEqual(self.request('/api/pc/heartbeat',pc['token'],heartbeat)[0],200)
        version='2.0.0';name='PRINTER-TAB-Instalador-'+version+'-x86.exe';asset=dict(name=name,state='uploaded',size=1,digest='sha256:'+'0'*64,browser_download_url='https://github.com/'+updates.REPO+'/releases/download/v'+version+'/'+name)
        with patch.object(updates,'release_assets',return_value=[asset]):
            status,raw,_=self.request('/api/admin/updates/schedule','admin-fixture',dict(devices=[pc['id']],version=version))
        self.assertEqual(status,200);self.assertEqual(json.loads(raw)['scheduled'],1)
        status,raw,_=self.request('/api/pc/heartbeat',pc['token'],heartbeat);task=json.loads(raw)['update'];self.assertEqual(task['version'],version)
        self.assertEqual(self.request('/api/pc/update-status',pc['token'],dict(id=task['id'],status='deferred',message='Trabajo pendiente'))[0],200)
        status,raw,_=self.request('/api/pc/heartbeat',pc['token'],dict(heartbeat,app_version=version));self.assertIsNone(json.loads(raw)['update'])
        status,raw,_=self.request('/api/admin/updates','admin-fixture');self.assertEqual(json.loads(raw)['devices'][0]['update_status'],'completed')

class UpdateTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    def metadata(self,arch='x64',data=b'fake installer, never executed'):
        v='2.0.0';name='PRINTER-TAB-Instalador-'+v+('-x86' if arch=='x86' else '')+'.exe'
        return dict(name=name,state='uploaded',browser_download_url='https://github.com/'+updates.REPO+'/releases/download/v'+v+'/'+name,size=len(data),digest='sha256:'+hashlib.sha256(data).hexdigest())
    def test_origin_digest_and_architecture(self):
        item=self.metadata();self.assertEqual(updates.package([item],'2.0.0','x64'),item)
        for key,value in [('digest','sha256:bad'),('browser_download_url','https://example.test/a.exe'),('size',updates.MAX_PACKAGE+1),('state','new')]:
            with self.assertRaises(ValueError):updates.package([dict(item,**{key:value})],'2.0.0','x64')
        with self.assertRaises(ValueError):updates.package([item],'2.0.0','x86')
        with self.assertRaises(ValueError):updates.version('1.0.0/../../test')
        with self.assertRaises(ValueError):updates.SafeRedirect().redirect_request(None,None,302,'',{},'http://github.com/test')
    def test_old_server_files_do_not_block_a_client_but_timeout_is_protected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'hub').mkdir();home=root/'agent';home.mkdir()
            import sqlite3
            with closing(sqlite3.connect(root/'hub/hub.sqlite3')) as db:
                db.execute('CREATE TABLE branding(key TEXT,value TEXT)');db.execute("INSERT INTO branding VALUES('server_id','fixture-only')")
                db.commit()
            opener=MagicMock();opener.open.side_effect=updates.urllib.error.URLError(ConnectionRefusedError())
            with patch.object(updates.urllib.request,'build_opener',return_value=opener):self.assertFalse(updates.local_server_active(home))
            opener.open.side_effect=TimeoutError()
            with patch.object(updates.urllib.request,'build_opener',return_value=opener):self.assertTrue(updates.local_server_active(home))
    def test_schedule_bootstrap_server_and_version_confirmation(self):
        ids=[]
        for name,capable,server in [('Modern',True,False),('Legacy',False,False),('Server',True,True)]:
            pc=self.service.register_pc(name,[]);ids.append(pc['id']);updates.report_version(self.service,pc['id'],dict(app_version='0.8.0',architecture='x86',update_capable=capable,server_host=server,os_name='Windows fixture'))
        with patch.object(updates,'release_assets',return_value=[self.metadata('x86')]):result=updates.schedule(self.service,dict(devices=ids,version='2.0.0'))
        self.assertEqual(result['scheduled'],1);self.assertEqual(len(result['skipped']),2);task=updates.pending(self.service,ids[0]);self.assertIsNotNone(task)
        with self.assertRaises(PermissionError):updates.status(self.service,ids[1],dict(id=task['id'],status='ready'))
        updates.report_version(self.service,ids[0],dict(app_version='2.0.0',architecture='x86'));self.assertIsNone(updates.pending(self.service,ids[0]))
        self.assertEqual(next(d for d in updates.fleet(self.service)['devices'] if d['id']==ids[0])['os_name'],'')
    def test_stage_integrity_and_print_job_deferral(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder)/'agent';home.mkdir();config={'server_id':'test-server'};(home/'agent.json').write_text(json.dumps(config));task={'id':'12345678-1234-1234-1234-123456789abc','version':'2.0.0'};payload=b'fake installer, never executed'
            class Opener:
                def open(self,*a,**kw):return io.BytesIO(payload)
            with patch.object(updates,'release_assets',return_value=[self.metadata()]),patch.object(updates.urllib.request,'build_opener',return_value=Opener()):record=updates.stage(home,config,task)
            record['ready']=True;(home/'update-ready.json').write_text(json.dumps(record));self.assertTrue(updates.ready(home)['ready'])
            (home/'inflight.json').write_text('{}');self.assertFalse(updates.ready(home)['ready']);(home/'inflight.json').unlink()
            active=home/'remote-active.json';active.write_text('synthetic active support')
            self.assertFalse(updates.ready(home)['ready'])
            os.utime(active,(time.time()-30,time.time()-30));self.assertTrue(updates.ready(home)['ready']);active.unlink()
            automatic=home/'native-auto-progress.json'
            for phase in ('awaiting_admin','installing'):
                automatic.write_text(json.dumps({'state':phase,'updated':time.time()}));self.assertFalse(updates.ready(home)['ready'])
            automatic.write_text(json.dumps({'state':'installing','updated':time.time()-1000}));self.assertTrue(updates.ready(home)['ready']);automatic.unlink()
            Path(record['installer']).write_bytes(b'tampered')
            with self.assertRaises(ValueError):updates.ready(home)
            with patch.object(updates,'release_assets',return_value=[dict(self.metadata(),digest='sha256:'+'0'*64)]),patch.object(updates.urllib.request,'build_opener',return_value=Opener()):
                with self.assertRaises(ValueError):updates.stage(home,config,task)
