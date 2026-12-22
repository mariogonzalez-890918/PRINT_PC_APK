import base64
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from hub import Service,Server
from access_control import login,save_user,principal
from remote_support import manager
from remote_vault import Vault

@unittest.skipUnless(os.name=='nt','Bóveda DPAPI de Windows')
class RemoteSupportTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.service=Service(Path(self.temp.name)/'hub')
        self.password='synthetic-support-1234';self.service.create_owner('owner@example.test',self.password)
        self.owner=login(self.service,'owner@example.test',self.password);self.user=principal(self.service,self.owner['token'])
        self.pc=self.service.register_pc('Fixture PC',['Fixture printer']);self.other=self.service.register_pc('Other PC',[])
        self.support=manager(self.service);self.support.report(self.pc['id'],True)
        self.server=Server(('127.0.0.1',0),self.service);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.base='http://127.0.0.1:'+str(self.server.server_port)
        # Real Windows DPAPI only with synthetic credentials and temporary files.
        self.support.credential(self.user,self.password)

    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join(2);self.temp.cleanup()

    def request(self,path,body=None,token=None):
        headers={'Authorization':'Bearer '+(self.owner['token'] if token is None else token),'Content-Type':'application/json'}
        request=urllib.request.Request(self.base+'/api/'+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
        try:
            with urllib.request.urlopen(request,timeout=5) as response:return response.status,json.load(response)
        except urllib.error.HTTPError as error:return error.code,json.load(error)

    def open(self,mode='control'):
        code,result=self.request('admin/remote/open',{'device':self.pc['id'],'mode':mode});self.assertEqual(200,code,result);return result['id']

    def frame(self,ident,**extra):
        from PIL import Image
        output=io.BytesIO();Image.new('RGB',(100,80),'white').save(output,'JPEG')
        return self.request('pc/remote/poll',dict(id=ident,instance='fixture-instance-1234',ack=0,frame=base64.b64encode(output.getvalue()).decode(),**extra),self.pc['token'])

    def test_dpapi_vault_is_ciphertext_and_bound_to_server_entropy(self):
        content=self.support.vault.path.read_bytes();self.assertNotIn(self.password.encode(),content)
        self.assertEqual(self.password,self.support.vault.read(self.user['email']))
        vault=Vault(self.service);vault.entropy=b'another-server'
        with self.assertRaises(ValueError):vault.read(self.user['email'])
        status,data=self.request('admin/remote/fleet');self.assertEqual(200,status)
        self.assertTrue(data['credential_saved']);self.assertNotIn(self.password,json.dumps(data))

    def test_roles_and_anonymous_requests_cannot_access_remote_sessions(self):
        for role in ('auditor','sistemas','administrador_ti'):
            email=role+'@example.test';save_user(self.service,{'email':email,'name':role,'role':role,'password':self.password})
            token=login(self.service,email,self.password)['token']
            status,_=self.request('admin/remote/fleet',token=token)
            self.assertEqual(200 if role=='administrador_ti' else 403,status)
        self.assertEqual(403,self.request('admin/remote/fleet',token='')[0])
        self.assertEqual(403,self.request('pc/remote/poll',{'id':'x','instance':'fixture-instance-1234'},token='')[0])

    def test_session_exchange_is_scoped_and_input_ack_does_not_replay(self):
        ident=self.open()
        status,hint=self.request('pc/remote/hint',token=self.pc['token']);self.assertEqual(200,status);self.assertEqual(ident,hint['session']['id'])
        self.assertIsNone(self.request('pc/remote/hint',token=self.other['token'])[1]['session'])
        self.assertEqual(200,self.frame(ident)[0])
        event={'type':'key','key':'ControlLeft','down':True}
        self.assertEqual(200,self.request('admin/remote/input',{'id':ident,'events':[event]})[0])
        poll={'id':ident,'instance':'fixture-instance-1234','ack':0}
        status,result=self.request('pc/remote/poll',poll,self.pc['token']);self.assertEqual(1,result['events'][0]['seq'])
        # Lost poll response returns the same numbered event; after ack it disappears.
        self.assertEqual(result['events'],self.request('pc/remote/poll',poll,self.pc['token'])[1]['events'])
        poll['ack']=1;self.assertEqual([],self.request('pc/remote/poll',poll,self.pc['token'])[1]['events'])
        self.assertEqual(403,self.request('pc/remote/poll',poll,self.other['token'])[0])
        self.assertEqual(400,self.request('pc/remote/poll',dict(poll,ack=999),self.pc['token'])[0])
        _,state=self.request('admin/remote/session?id='+ident+'&frame=0');self.assertIn('frame',state)
        self.assertNotIn('browser_token',state)
        self.request('admin/remote/stop',{'id':ident});self.assertTrue(self.request('pc/remote/poll',poll,self.pc['token'])[1]['stop'])

    def test_read_only_rate_limits_and_input_validation(self):
        ident=self.open('view');self.frame(ident)
        self.assertEqual(403,self.request('admin/remote/input',{'id':ident,'events':[{'type':'text','text':'x'}]})[0])
        self.request('admin/remote/stop',{'id':ident});ident=self.open();self.frame(ident)
        bad=[{'type':'shell','command':'forbidden'},{'type':'pointer','x':2,'y':0,'action':'down'},{'type':'key','key':'bad','down':True},{'type':'text','text':'\n'}]
        for event in bad:self.assertEqual(400,self.request('admin/remote/input',{'id':ident,'events':[event]})[0])
        events=[{'type':'text','text':'x'}]*40
        for _ in range(3):self.assertEqual(200,self.request('admin/remote/input',{'id':ident,'events':events})[0])
        self.assertEqual(400,self.request('admin/remote/input',{'id':ident,'events':events})[0])

    def test_revocation_agent_restart_and_viewer_timeout_stop_session(self):
        ident=self.open();self.frame(ident)
        _,reply=self.request('pc/remote/poll',{'id':ident,'instance':'new-fixture-instance','ack':0},self.pc['token']);self.assertTrue(reply['stop'])
        ident=self.open();self.support.sessions[ident]['viewer_seen']=time.time()-26
        self.assertTrue(self.request('pc/remote/poll',{'id':ident,'instance':'fixture-instance-1234','ack':0},self.pc['token'])[1]['stop'])
        ident=self.open()
        with self.service.db() as db:db.execute('UPDATE devices SET enabled=0 WHERE id=?',(self.pc['id'],))
        self.assertEqual('closed',self.request('admin/remote/session?id='+ident)[1]['state'])

    def test_credential_forget_password_change_and_foreign_admin(self):
        self.assertEqual(403,self.request('admin/remote/credential',{'password':'wrong'})[0])
        ident=self.open();self.request('admin/remote/forget',{})
        self.assertEqual('closed',self.support.sessions[ident]['state']);self.assertIsNone(self.support.vault.read(self.user['email']))
        self.assertEqual(403,self.request('admin/remote/open',{'device':self.pc['id']})[0])
        self.support.credential(self.user,self.password)
        save_user(self.service,{'email':'admin@example.test','name':'Other admin','role':'administrador_ti','password':self.password})
        other=login(self.service,'admin@example.test',self.password)['token'];ident=self.open()
        self.assertEqual(403,self.request('admin/remote/session?id='+ident,token=other)[0])
        self.service.change_password(self.password,'new-fixture-password',self.owner['token'])
        self.request('admin/remote/stop',{'id':ident})
        self.assertEqual(403,self.request('admin/remote/open',{'device':self.pc['id']})[0])

    def test_wrong_image_and_restarted_server_never_restore_active_session(self):
        ident=self.open()
        self.assertEqual(400,self.request('pc/remote/poll',{'id':ident,'instance':'fixture-instance-1234','ack':0,'frame':base64.b64encode(b'not a JPEG').decode()},self.pc['token'])[0])
        self.assertEqual({},manager(Service(self.service.home)).sessions)
        with self.service.db() as db:
            content=json.dumps([tuple(row) for row in db.execute('SELECT * FROM remote_audit')])
            self.assertNotIn(self.password,content);self.assertNotIn('not a JPEG',content)

if __name__=='__main__':unittest.main()
