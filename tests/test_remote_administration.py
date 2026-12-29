import base64
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
import urllib.request
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
import test_remote_support as fixtures
from remote_commands import Worker

@unittest.skipUnless(os.name=='nt','DPAPI Windows')
class AdministrationTest(unittest.TestCase):
    setUp=fixtures.RemoteSupportTest.setUp
    tearDown=fixtures.RemoteSupportTest.tearDown
    request=fixtures.RemoteSupportTest.request
    def create(self,action,**extra):
        self.support.report(self.pc['id'],True,admin_capable=True)
        body=dict(device=self.pc['id'],action=action,confirmation='Fixture PC',**extra)
        status,result=self.request('admin/remote/send-file' if action=='send_file' else 'admin/remote/task',body)
        self.assertEqual(200,status,result);return result['id']

    def test_claim_is_one_shot_and_finish_is_idempotent(self):
        ident=self.create('shutdown')
        status,hint=self.request('pc/remote/hint?admin=1',token=self.pc['token']);self.assertEqual(ident,hint['command']['id'])
        self.assertEqual(200,self.request('pc/remote-task/claim',{'id':ident},self.pc['token'])[0])
        self.assertEqual(400,self.request('pc/remote-task/claim',{'id':ident},self.pc['token'])[0])
        result={'id':ident,'state':'submitted','detail':'Fixture only; no shutdown executed.'}
        self.assertEqual(200,self.request('pc/remote-task/finish',result,self.pc['token'])[0])
        self.assertEqual(200,self.request('pc/remote-task/finish',result,self.pc['token'])[0])

    def test_password_secrets_are_sealed_then_removed(self):
        ident=self.create('password',username='Usuario',currentPassword='old-fixture-only',newPassword='new-fixture-only')
        with self.service.db() as db:blob=bytes(db.execute('SELECT payload FROM remote_tasks WHERE id=?',(ident,)).fetchone()[0])
        self.assertNotIn(b'old-fixture-only',blob);self.assertNotIn(b'new-fixture-only',blob)
        status,command=self.request('pc/remote-task/claim',{'id':ident},self.pc['token']);self.assertEqual(200,status)
        self.assertEqual('new-fixture-only',command['payload']['newPassword'])
        with self.service.db() as db:self.assertIsNone(db.execute('SELECT payload FROM remote_tasks WHERE id=?',(ident,)).fetchone()[0])
        self.request('pc/remote-task/finish',{'id':ident,'state':'completed'},self.pc['token'])
        self.assertNotIn('new-fixture-only',json.dumps(self.support.tasks.history()))

    def test_confirmation_scope_and_unsupported_actions(self):
        self.support.report(self.pc['id'],True,admin_capable=True)
        for action,confirmation in [('shutdown','Wrong PC'),('shell','Fixture PC')]:
            self.assertEqual(400,self.request('admin/remote/task',{'device':self.pc['id'],'action':action,'confirmation':confirmation})[0])
        ident=self.create('restart')
        self.assertEqual(400,self.request('pc/remote-task/claim',{'id':ident},self.other['token'])[0])
        with self.service.db() as db:db.execute('DELETE FROM sessions')
        self.assertIsNone(self.support.tasks.hint(self.pc['id']))
        self.assertEqual('cancelled',self.support.tasks.history()[0]['state'])

    def test_file_delivery_scoped_and_cleaned(self):
        data=b'fixture file; never executed';ident=self.create('send_file',name='fixture.txt',data=base64.b64encode(data).decode())
        self.assertEqual(403,self.request('pc/remote/file/'+ident,token=self.other['token'])[0])
        self.request('pc/remote-task/claim',{'id':ident},self.pc['token'])
        self.assertEqual(data,self.support.tasks.download(self.pc['id'],ident))
        self.request('pc/remote-task/finish',{'id':ident,'state':'completed','result':{'file':'fixture.txt'}},self.pc['token'])
        self.assertFalse((self.support.tasks.files/ident).exists())
        for name in ('../escape','CON.txt','file:ads','x\\y'):
            self.assertEqual(400,self.request('admin/remote/send-file',dict(device=self.pc['id'],action='send_file',confirmation='Fixture PC',name=name,data='eA=='))[0])

    def test_remember_cookie_is_http_only_and_logout_revokes_it(self):
        request=urllib.request.Request(self.base+'/api/login',data=json.dumps({'email':self.user['email'],'password':self.password,'remember':True}).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(request) as response:
            cookie=response.headers['Set-Cookie'];answer=json.load(response)
        self.assertIn('HttpOnly',cookie);self.assertIn('SameSite=Strict',cookie);self.assertIn('Max-Age=2592000',cookie)
        with urllib.request.urlopen(urllib.request.Request(self.base+'/api/session',headers={'Cookie':cookie.split(';')[0]})) as response:self.assertEqual(answer['token'],json.load(response)['token'])
        self.assertEqual(200,self.request('logout',{},answer['token'])[0])
        with self.assertRaises(urllib.error.HTTPError):urllib.request.urlopen(urllib.request.Request(self.base+'/api/session',headers={'Cookie':cookie.split(';')[0]}))

class AgentAdministrationTest(unittest.TestCase):
    def test_interrupted_action_is_reported_without_execution(self):
        seen=[]
        with tempfile.TemporaryDirectory() as temp,patch('windows_admin.execute') as execute:
            worker=Worker(temp,lambda config,path,body,**kwargs:seen.append((path,body)))
            worker.marker.write_text(json.dumps({'id':'a'*32,'state':'executing'}))
            worker.poll({},None);execute.assert_not_called();self.assertEqual('unknown',seen[0][1]['state']);self.assertFalse(worker.marker.exists())

    def test_password_never_written_in_agent_receipt(self):
        def api(config,path,body=None,**kwargs):return {'action':'password','payload':{'username':'fixture','currentPassword':'old-fixture','newPassword':'new-fixture'}}
        with tempfile.TemporaryDirectory() as temp,patch('windows_admin.execute',return_value=('completed','Fixture only',{})) as execute:
            worker=Worker(temp,api);worker.poll({},dict(id='b'*32));execute.assert_called_once()
            receipt=worker.marker.read_text();self.assertNotIn('old-fixture',receipt);self.assertNotIn('new-fixture',receipt)
            worker.poll({},None);execute.assert_called_once()

    def test_file_is_saved_but_never_executed(self):
        data=b'fixture file, never executed'
        def api(config,path,body=None,**kwargs):
            if path.endswith('/claim'):return {'action':'send_file','payload':{'name':'fixture.txt','size':len(data),'sha256':hashlib.sha256(data).hexdigest()}}
            if '/file/' in path:return data
            return {}
        with tempfile.TemporaryDirectory() as temp,patch('windows_admin.execute') as execute:
            worker=Worker(temp,api);worker.poll({},dict(id='c'*32));self.assertEqual(data,(Path(temp)/'support-files'/('c'*32)/'fixture.txt').read_bytes());execute.assert_not_called()

    @unittest.skipUnless(os.name=='nt','Administración Windows')
    def test_power_commands_use_fixed_executable_and_one_second_delay(self):
        from windows_admin import execute
        with patch('windows_admin.subprocess.run',return_value=types.SimpleNamespace(returncode=0)) as run:
            for action,flag in [('shutdown','/s'),('restart','/r')]:
                state,detail,_=execute(action,{});self.assertEqual('submitted',state)
                args=run.call_args.args[0]
                self.assertEqual(flag,args[1]);self.assertEqual('1',args[args.index('/t')+1])
                self.assertIn('1 segundo',detail);self.assertNotIn('shell',run.call_args.kwargs)
            execute('cancel_shutdown',{});self.assertEqual('/a',run.call_args.args[0][1])
    @unittest.skipUnless(os.name=='nt','Administración Windows')
    def test_password_api_is_explicitly_bound_to_local_computer_not_logon_domain(self):
        from windows_admin import execute
        api=MagicMock();api.NetUserChangePassword.return_value=0
        with patch('windows_admin.local_users',return_value=['Usuario']),patch('windows_admin.computer_name',return_value='FIXTURE-PC'),patch('windows_admin.ctypes.WinDLL',return_value=api):
            self.assertEqual('completed',execute('password',{'username':'Usuario','currentPassword':'fixture-old','newPassword':'fixture-new'})[0])
        api.NetUserChangePassword.assert_called_once_with('\\\\FIXTURE-PC','Usuario','fixture-old','fixture-new')

if __name__=='__main__':unittest.main()
