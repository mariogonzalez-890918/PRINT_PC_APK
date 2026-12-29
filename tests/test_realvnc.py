"""RealVNC handoff tests: no real services, login attempts, or viewers are run."""
import os,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_remote_support as fixture
import realvnc_client as real
import native_client as native
import native_auto as auto
from native_support import directory

@unittest.skipUnless(os.name=='nt','Windows DPAPI')
class RealVncTest(unittest.TestCase):
 setUp=fixture.RemoteSupportTest.setUp
 tearDown=fixture.RemoteSupportTest.tearDown
 request=fixture.RemoteSupportTest.request
 def test_metadata_registration_needs_no_windows_or_vnc_password(self):
  status,_=self.request('client/native-register',dict(provider='realvnc',addresses=['26.18.148.50'],version='RealVNC existente'),self.pc['token']);self.assertEqual(200,status)
  status,value=self.request('admin/remote/native-open',{'device':self.pc['id']});self.assertEqual(200,status);self.assertEqual('realvnc',value['provider']);self.assertEqual('',value['password']);self.assertEqual(5900,value['port'])
  self.assertEqual(400,self.request('client/native-register',dict(provider='realvnc',addresses=['26.18.148.50'],password='never-collect-windows-credentials'),self.other['token'])[0])
 def test_default_optional_classic_password_accepts_four_characters(self):
  self.assertEqual(200,self.request('client/native-register',dict(provider='vnc',addresses=['26.18.148.50'],password='1980'),self.pc['token'])[0])
 def test_adopt_existing_realvnc_does_not_ask_install_or_save_password(self):
  import agent
  home=Path(self.temp.name)/'client';(home/'agent').mkdir(parents=True);config=dict(id=self.pc['id'],token=self.pc['token'],url=self.base,server_id=self.service.server_id());(home/'agent/agent.json').write_text(json.dumps(config))
  with patch.object(real,'inspect',return_value={'detected':True,'authentication':'unknown'}),patch.object(native,'local_addresses',return_value=['26.18.148.50']),patch.object(native,'configure_machine') as machine:
   result=auto.begin(home,'S-1-5-21-1-2-3-1001');self.assertEqual('ready',result['state']);machine.assert_not_called()
  state=native.read_sealed(home/'agent/native-host.bin',native.HOST_ENTROPY);self.assertEqual('realvnc',state['provider']);self.assertNotIn('password',state)
  with patch('agent.api',wraps=agent.api) as api:native.refresh(home/'agent',config,api)
  self.assertEqual('client/native-register',api.call_args.args[1]);self.assertNotIn('password',api.call_args.args[2])
 def test_disable_in_product_does_not_stop_or_reconfigure_external_realvnc(self):
  home=Path(self.temp.name)/'external';(home/'agent').mkdir(parents=True);config=dict(id=self.pc['id'],token=self.pc['token'],url=self.base,server_id=self.service.server_id());(home/'agent/agent.json').write_text(json.dumps(config));native.write_sealed(home/'agent/native-host.bin',{'provider':'realvnc','ready':True,'device':self.pc['id']},native.HOST_ENTROPY)
  with patch.object(native,'command') as command,patch.object(native,'installed') as installed:
   self.assertTrue(native.disable(home)['ok']);command.assert_not_called();installed.assert_not_called()
 def test_existing_secret_cannot_be_replaced_by_realvnc_metadata(self):
  self.assertEqual(200,self.request('client/native-register',dict(provider='vnc',addresses=['26.18.148.50'],password='synthetic-vnc-secret'),self.pc['token'])[0])
  self.assertEqual(400,self.request('client/native-register',dict(provider='realvnc',addresses=['26.18.148.50']),self.pc['token'])[0])

class RealVncLaunchTest(unittest.TestCase):
 def test_viewer_receives_only_destination_and_preserves_its_auth_policy(self):
  with patch.object(real,'find_program',return_value=Path('fixture-viewer.exe')),patch.object(real.subprocess,'Popen') as start:
   self.assertTrue(real.launch({'target':'26.18.148.50:5900'})['ok'])
   self.assertEqual(['fixture-viewer.exe','26.18.148.50::5900'],start.call_args.args[0])
 def test_missing_viewer_does_not_fallback_to_incompatible_auth(self):
  with patch.object(real,'find_program',side_effect=ValueError('Missing RealVNC')),patch.object(real.subprocess,'Popen') as start:
   with self.assertRaises(ValueError):real.launch({'target':'26.18.148.50:5900'})
   start.assert_not_called()
 def test_readonly_discovery_preserves_unknown_auth_if_registry_is_protected(self):
  with patch.object(real,'find_program',return_value=Path('fixture-server.exe')),patch('winreg.OpenKey',side_effect=PermissionError('Synthetic protected key')):
   self.assertEqual({'detected':True,'authentication':'unknown'},real.inspect())
if __name__=='__main__':unittest.main()
