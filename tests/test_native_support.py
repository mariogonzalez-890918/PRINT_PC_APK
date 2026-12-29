"""Native support integration. All provider installation/launch/firewall calls mocked."""
import json,os,sys,tempfile,unittest,time
from pathlib import Path
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_remote_support as fixtures
import native_client as client
from native_support import directory,addresses
from access_control import login,save_user
from hub import digest

@unittest.skipUnless(os.name=='nt','DPAPI Windows')
class NativeTest(unittest.TestCase):
    setUp=fixtures.RemoteSupportTest.setUp
    tearDown=fixtures.RemoteSupportTest.tearDown
    request=fixtures.RemoteSupportTest.request
    def register(self,device=None):
        device=device or self.pc
        return self.request('client/native-register',{'addresses':['10.82.173.50','26.18.148.50'],'password':'native-fixture-device-only-1234','version':'1.5.5'},device['token'])
    def test_directory_secret_encrypted_roles_devices_and_audit(self):
        self.assertEqual(self.register()[0],200)
        with self.service.db() as db:raw=db.execute('SELECT secret FROM native_endpoints').fetchone()[0]
        self.assertNotIn(b'native-fixture',raw)
        status,fleet=self.request('admin/remote/native-fleet');self.assertEqual(status,200)
        self.assertTrue(next(r for r in fleet['devices'] if r['id']==self.pc['id'])['native_ready']);self.assertNotIn('password',json.dumps(fleet))
        for role in ('auditor','sistemas','administrador_ti'):
            email=role+'@example.test';save_user(self.service,dict(email=email,name=role,role=role,password=self.password));token=login(self.service,email,self.password)['token']
            self.assertEqual(self.request('admin/remote/native-fleet',token=token)[0],200 if role=='administrador_ti' else 403)
        self.assertEqual(self.request('admin/remote/native-open',{'device':self.pc['id']},self.pc['token'])[0],403)
        status,result=self.request('admin/remote/native-open',{'device':self.pc['id'],'files':True});self.assertEqual(status,200);self.assertTrue(result['files']);self.assertEqual(result['password'],'native-fixture-device-only-1234')
        with self.service.db() as db:
            audit=json.dumps([tuple(r) for r in db.execute('SELECT * FROM remote_audit')]);self.assertNotIn('native-fixture-device',audit)
            db.execute('UPDATE devices SET enabled=0 WHERE id=?',(self.pc['id'],))
        self.assertEqual(self.request('admin/remote/native-open',{'device':self.pc['id']})[0],400)
    def test_tablet_registration_rotation_and_reassignment(self):
        code='NATIVETABLET'
        with self.service.db() as db:db.execute('INSERT INTO codes VALUES(?,?,?)',(digest(code),'tablet',time.time()+60))
        tablet=self.service.enroll('owner@example.test',code,'Synthetic tablet','tablet')
        self.assertEqual(self.register(tablet)[0],200)
        body={'addresses':['10.82.173.55'],'password':'different-device-password','version':'Android'}
        self.assertEqual(self.request('client/native-register',body,tablet['token'])[0],400)
        self.assertEqual(self.request('admin/remote/native-remove',{'device':tablet['id']})[0],200)
        self.assertEqual(self.request('client/native-register',body,tablet['token'])[0],200)
        self.assertEqual(self.register()[0],200)
        self.assertEqual(len(directory(self.service).fleet()['devices']),3)
    def test_invalid_addresses_and_secrets_do_not_create_entries(self):
        for raw in ([],['127.0.0.1'],['0.0.0.0'],['localhost'],['10.1.2.3 --password x'],['255.255.255.255'],['224.0.0.1']):
            with self.assertRaises(ValueError):addresses(raw)
        self.assertEqual(self.request('client/native-register',{'addresses':['10.1.1.2'],'password':'1234'},self.pc['token'])[0],400)
        with self.service.db() as db:self.assertEqual(db.execute('SELECT count(*) FROM native_endpoints').fetchone()[0],0)
    def test_preparation_uses_scoped_firewall_random_secret_and_no_real_provider(self):
        home=Path(self.temp.name)/'synthetic-local';(home/'agent').mkdir(parents=True);(home/'agent/agent.json').write_text(json.dumps(dict(id='local-test-device',url='http://fixture.test',token='synthetic-token')))
        calls=[]
        def command(exe,args,timeout=20):calls.append((str(exe),args));return ''
        api=MagicMock(return_value={'printers':[]})
        with patch('agent.api',api),patch.object(client.ctypes.windll.shell32,'IsUserAnAdmin',return_value=1),patch.object(client,'component',return_value=Path('synthetic-bundled.exe')),patch.object(client,'installed',return_value=Path('synthetic-installed.exe')),patch.object(client,'local_addresses',return_value=['10.82.173.55','192.178.0.55']),patch.object(client,'wait_listener'),patch.object(client,'command',side_effect=command):
            result=client.prepare(home,provider='rustdesk');self.assertTrue(result['ok'])
        state=client.read_sealed(home/'agent/native-host.bin',client.HOST_ENTROPY);self.assertGreaterEqual(len(state['password']),24)
        self.assertNotIn(state['password'].encode(),(home/'agent/native-host.bin').read_bytes())
        self.assertIn(('synthetic-installed.exe',['--option','custom-rendezvous-server','127.0.0.1:21116']),calls)
        self.assertIn(('synthetic-installed.exe',['--option','enable-privacy-mode','N']),calls)
        rule=next(args for exe,args in calls if args[0]=='--native-firewall');self.assertIn('10.0.0.0/8',rule[2]);self.assertNotIn('0.0.0.0/0',rule[2])
        self.assertEqual(api.call_args.args[1],'client/native-register')
        state['ready']=False;client.write_sealed(home/'agent/native-host.bin',state,client.HOST_ENTROPY);api.reset_mock()
        client.refresh(home/'agent',{'id':'local-test-device'},api);api.assert_not_called()
    def test_native_launch_session_binding_and_no_company_password_on_argv(self):
        home=Path(self.temp.name)/'operator';home.mkdir();config=dict(url='http://fixture.test',token='synthetic-root-token',server_id='expected-server')
        client.write_sealed(home/'native-operator.bin',config,client.ENTROPY)
        response={'addresses':['10.82.173.50'],'password':'native-fixture-target-secret','files':False,'name':'Fixture PC'}
        with patch('agent.api',return_value=response),patch.object(client,'component',return_value=Path('synthetic-viewer.exe')),patch.object(client,'reachable',return_value='10.82.173.50:21118'),patch.object(client.subprocess,'Popen') as launched:
            client.bridge(home,dict(action='connect',device='target',server_id='expected-server'))
            argv=launched.call_args.args[0];self.assertEqual(argv[1:3],['--connect','10.82.173.50:21118']);self.assertNotIn(self.password,argv);self.assertNotIn('synthetic-root-token',argv)
            with self.assertRaises(ValueError):client.bridge(home,dict(action='connect',device='target',server_id='other-server'))
            self.assertEqual(launched.call_count,1)
    def test_provider_error_never_echoes_password_command(self):
        with patch.object(client.subprocess,'run',side_effect=RuntimeError('sensitive argv synthetic-secret')):
            with self.assertRaises(ValueError) as error:client.command(Path('fake.exe'),['--password','synthetic-secret'])
        self.assertNotIn('synthetic-secret',str(error.exception))
    def test_remote_password_is_independent_scoped_revocable_and_not_in_database(self):
        self.assertEqual(self.request('admin/remote/native-password',{'currentPassword':'wrong','password':'remote-only-fixture-1234'})[0],403)
        self.assertEqual(self.request('admin/remote/native-password',{'currentPassword':self.password,'password':'remote-only-fixture-1234'})[0],200)
        self.assertEqual(self.request('remote/native-login',{'email':'owner@example.test','password':self.password},token='')[0],403)
        status,session=self.request('remote/native-login',{'email':'owner@example.test','password':'remote-only-fixture-1234','remember':True},token='');self.assertEqual(status,200)
        token=session['token'];self.assertEqual(self.request('admin/remote/native-fleet',token=token)[0],200)
        for path in ('admin/state','admin/users','admin/backup.zip'):self.assertEqual(self.request(path,token=token)[0],403)
        self.assertEqual(self.request('admin/remote/native-password',{'currentPassword':self.password,'password':'forbidden-change'},token)[0],403)
        with self.service.db() as db:
            row=db.execute('SELECT * FROM native_credentials').fetchone();self.assertNotIn('remote-only-fixture',json.dumps(tuple(row)))
        self.assertEqual(self.request('admin/remote/native-password',{'currentPassword':self.password,'password':'new-remote-only-fixture'})[0],200)
        self.assertEqual(self.request('admin/remote/native-fleet',token=token)[0],403)
        self.assertTrue(login(self.service,'owner@example.test',self.password)['token'])
    def test_remote_logout_and_role_revocation(self):
        self.request('admin/remote/native-password',{'currentPassword':self.password,'password':'remote-only-fixture-1234'})
        _,session=self.request('remote/native-login',{'email':'owner@example.test','password':'remote-only-fixture-1234'},token='')
        self.assertEqual(self.request('remote/native-logout',{},session['token'])[0],200)
        self.assertEqual(self.request('admin/remote/native-fleet',token=session['token'])[0],403)
    def test_restore_does_not_resurrect_native_operator_sessions(self):
        from backup_config import server_backup
        from console_restore import restore
        import hashlib
        self.request('admin/remote/native-password',{'currentPassword':self.password,'password':'remote-only-fixture-1234'})
        _,session=self.request('remote/native-login',{'email':'owner@example.test','password':'remote-only-fixture-1234'},token='')
        content=server_backup(self.service.home)
        restore(self.service,content,hashlib.sha256(content).hexdigest(),'RESTAURAR')
        self.assertEqual(self.request('admin/remote/native-fleet',token=session['token'])[0],403)
    def test_native_console_real_http_login_remember_list_open_and_logout(self):
        self.register();self.request('admin/remote/native-password',{'currentPassword':self.password,'password':'remote-only-fixture-1234'})
        home=Path(self.temp.name)/'operator-http';home.mkdir()
        fleet=client.bridge(home,dict(action='login',url=self.base,email='owner@example.test',password='remote-only-fixture-1234'))
        self.assertEqual(fleet['server_id'],self.service.server_id());self.assertTrue(fleet['devices'])
        saved=client.read_sealed(home/'native-operator.bin',client.ENTROPY);self.assertNotIn('password',saved)
        self.assertEqual(self.request('admin/state',token=saved['token'])[0],403)
        self.assertEqual(client.bridge(home,dict(action='list'))['email'],'owner@example.test')
        with patch.object(client,'component',return_value=Path('synthetic-viewer.exe')),patch.object(client,'reachable',return_value='10.82.173.50:21118'),patch.object(client.subprocess,'Popen') as launched:
            self.assertTrue(client.bridge(home,dict(action='connect',device=self.pc['id']))['ok']);self.assertEqual(launched.call_count,1)
        client.bridge(home,dict(action='forget'));self.assertFalse((home/'native-operator.bin').exists())
        self.assertEqual(self.request('admin/remote/native-fleet',token=saved['token'])[0],403)

if __name__=='__main__':unittest.main()
