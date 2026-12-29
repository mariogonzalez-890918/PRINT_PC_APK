"""VNC addition: synthetic servers only; no installers, services or desktops run."""
import json,os,sys,types,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_native_support as baseline
import test_native_auto as automatic
import native_client,native_auto,vnc_client
from native_support import directory

@unittest.skipUnless(os.name=='nt','Windows DPAPI')
class VncDirectoryTest(baseline.NativeTest):
 # Own tests only; inherited integration remains in its original suite.
 def register_vnc(self,device=None,password='fixture8'):
  return self.request('client/native-register',{'provider':'vnc','addresses':['26.18.148.50'],'password':password,'version':'fixture VNC'},(device or self.pc)['token'])
 def test_vnc_port_secret_and_provider(self):
  self.assertEqual(200,self.register_vnc()[0]);status,value=self.request('admin/remote/native-open',{'device':self.pc['id']});self.assertEqual(status,200);self.assertEqual(value['port'],5900);self.assertEqual(value['provider'],'vnc')
  _,fleet=self.request('admin/remote/native-fleet');self.assertNotIn('fixture8',json.dumps(fleet));self.assertEqual(200,self.request('client/native-status',token=self.pc['token'])[0])
 def test_credentials_do_not_rotate_silently(self):
  self.assertEqual(200,self.register_vnc()[0]);self.assertEqual(400,self.register_vnc(password='another8')[0]);self.assertEqual(400,self.register_vnc(password='short')[0]);self.assertEqual(400,self.register_vnc(password='áfixture')[0])
 def test_legacy_default_and_vnc_migration_keep_credential(self):
  secret='synthetic-existing-device-credential';self.assertEqual(200,self.request('client/native-register',{'addresses':['26.18.148.50'],'password':secret,'version':'old'},self.pc['token'])[0]);self.assertEqual(200,self.register_vnc(password=secret)[0]);_,value=self.request('admin/remote/native-open',{'device':self.pc['id']});self.assertEqual(5900,value['port']);self.assertEqual(secret,value['password'])
 def test_native_schema_remains_compatible_with_previous_five_column_insert(self):
  self.assertEqual(200,self.register_vnc()[0])
  with self.service.db() as db:
   self.assertEqual(5,len(list(db.execute('PRAGMA table_info(native_endpoints)'))))
   row=db.execute('SELECT * FROM native_endpoints WHERE device=?',(self.pc['id'],)).fetchone();db.execute('INSERT OR REPLACE INTO native_endpoints VALUES(?,?,?,?,?)',tuple(row))
 def test_tablet_setup_status_and_file_capability(self):
  import time
  from hub import digest
  code='FIXTURE-VNC-TABLET'
  with self.service.db() as db:db.execute('INSERT INTO codes VALUES(?,?,?)',(digest(code),'tablet',time.time()+60))
  tablet=self.service.enroll('owner@example.test',code,'Synthetic VNC tablet','tablet')
  status,value=self.request('client/native-status',token=tablet['token']);self.assertEqual(status,200);self.assertEqual(value['device'],tablet['id']);self.assertTrue(value['supports_vnc'])
  self.assertEqual(200,self.register_vnc(tablet)[0]);self.assertEqual(400,self.request('admin/remote/native-open',{'device':tablet['id'],'files':True})[0])
  self.assertEqual(200,self.request('client/native-auto-status',{'state':'disabled'},tablet['token'])[0]);self.assertEqual(400,self.request('admin/remote/native-open',{'device':tablet['id']})[0])

class VncMachineTest(unittest.TestCase):
 @unittest.skipUnless(os.name=='nt','Windows')
 def test_machine_install_is_fail_closed_and_never_puts_secret_in_arguments(self):
  calls=[];secret='synthetic-device-secret-24-characters'
  def helper(mode,password,**kw):calls.append(mode);self.assertEqual(password,secret)
  def command(exe,args,*a):calls.append('firewall' if '--vnc-firewall' in args else 'delete')
  with patch.object(vnc_client.ctypes.windll.shell32,'IsUserAnAdmin',return_value=1),patch.object(vnc_client,'component',return_value=Path('fixture.msi')),patch.object(vnc_client,'helper',side_effect=helper),patch.object(vnc_client,'installed',return_value=Path('fixture-server.exe')),patch.object(vnc_client.subprocess,'run',return_value=types.SimpleNamespace(returncode=0)) as run,patch('native_client.command',side_effect=command),patch('native_client.local_addresses',return_value=['10.82.173.50']),patch.object(vnc_client.socket,'create_connection',return_value=MagicMock()):
   self.assertEqual(['10.82.173.50'],vnc_client.configure_machine(secret));args=run.call_args.args[0];self.assertNotIn(secret,' '.join(args));self.assertIn('VALUE_OF_ACCEPTRFBCONNECTIONS=0',args);self.assertLess(calls.index('firewall'),calls.index('enable'))
 def test_conflicting_external_configuration_stops_before_msi(self):
  with patch.object(vnc_client.ctypes.windll.shell32,'IsUserAnAdmin',return_value=1),patch.object(vnc_client,'component',return_value=Path('fixture.msi')),patch.object(vnc_client,'installed',return_value=Path('fixture-server.exe')),patch.object(vnc_client,'helper',side_effect=ValueError('External configuration')),patch.object(vnc_client.subprocess,'run') as run:
   with self.assertRaises(ValueError):vnc_client.configure_machine('synthetic-device-secret')
   run.assert_not_called()
 def test_other_server_on_vnc_port_is_preserved(self):
  with patch.object(vnc_client.ctypes.windll.shell32,'IsUserAnAdmin',return_value=1),patch.object(vnc_client,'component',return_value=Path('fixture.msi')),patch.object(vnc_client,'installed',side_effect=ValueError('No TightVNC')),patch.object(vnc_client.socket,'create_connection',return_value=MagicMock()),patch.object(vnc_client,'helper') as helper,patch.object(vnc_client.subprocess,'run') as run:
   with self.assertRaises(ValueError):vnc_client.configure_machine('synthetic-device-secret')
   helper.assert_not_called();run.assert_not_called()
 def test_viewer_secret_uses_stdin_not_arguments(self):
  with patch.object(vnc_client,'component'),patch.object(vnc_client.subprocess,'Popen') as start:
   vnc_client.launch(dict(target='26.18.148.50:5900',port=5900,password='fixture-password'))
   self.assertNotIn('fixture-password',' '.join(start.call_args.args[0]));payload=start.return_value.stdin.write.call_args.args[0];self.assertEqual('fixture-password',json.loads(payload)['password'])

if __name__=='__main__':unittest.main()
