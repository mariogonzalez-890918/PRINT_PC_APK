"""Automatic setup over a temporary real hub; provider, UAC and ACL calls mocked."""
import json,os,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_remote_support as fixtures
import native_auto as auto
import native_client as native
from native_support import directory
from remote_vault import protect

@unittest.skipUnless(os.name=='nt','Windows DPAPI')
class AutoTest(unittest.TestCase):
    def setUp(self):
        fixtures.RemoteSupportTest.setUp(self)
        self.home=Path(self.temp.name)/'automatic-user';(self.home/'agent').mkdir(parents=True)
        self.config=dict(id=self.pc['id'],token=self.pc['token'],url=self.base,server_id=self.service.server_id())
        (self.home/'agent/agent.json').write_text(json.dumps(self.config),'utf-8')
        self.component=patch.object(auto.vnc,'component',return_value=Path('synthetic-component.exe'));self.component.start()
        self.acl=patch.object(native,'command',return_value='');self.mock_acl=self.acl.start()
        self.existing=patch.object(auto,'existing_provider',return_value=False);self.existing.start()
        self.real=patch('realvnc_client.inspect',return_value={'detected':False,'authentication':'unknown'});self.real.start()
        self.suspend=[]
    def tearDown(self):
        self.real.stop();self.component.stop();self.acl.stop();self.existing.stop();fixtures.RemoteSupportTest.tearDown(self)
    def begin(self):return auto.begin(self.home,'S-1-5-21-1-2-3-1001')
    def test_full_auto_flow_keeps_tokens_out_of_elevation_and_preserves_existing_password(self):
        result=self.begin();self.assertEqual(result['state'],'needs_setup');path=Path(result['job']);value=auto.job(path)
        self.assertEqual(set(value),{'job','password','device','server_id','expires'})
        self.assertNotIn(self.pc['token'],json.dumps(value));self.assertNotIn(self.password,json.dumps(value));self.assertNotIn(value['password'].encode(),path.read_bytes())
        self.assertIn('*S-1-5-21-1-2-3-1001:(OI)(CI)F',self.mock_acl.call_args.args[1])
        self.assertEqual(self.begin()['state'],'busy')
        auto.run(self.home,{'action':'progress','state':'installing'});self.assertEqual(self.begin()['state'],'busy')
        with patch.object(native,'configure_machine') as install:
            self.assertTrue(auto.privileged(path)['ok']);install.assert_called_once_with(value['password'],'vnc')
        with patch.object(native,'local_addresses',return_value=['10.82.173.55']):self.assertEqual(auto.finish(self.home,str(path))['state'],'ready')
        self.assertFalse(path.exists());self.assertTrue(next(r for r in directory(self.service).fleet()['devices'] if r['id']==self.pc['id'])['native_ready'])
        state=native.read_sealed(self.home/'agent/native-host.bin',native.HOST_ENTROPY);self.assertEqual(state['password'],value['password'])
        self.assertEqual(self.begin()['state'],'ready');self.assertEqual(native.read_sealed(self.home/'agent/native-host.bin',native.HOST_ENTROPY)['password'],value['password'])
    def test_declined_windows_consent_does_not_loop_or_leave_reusable_request(self):
        result=self.begin();path=Path(result['job']);auto.failed(self.home,'cancelled')
        self.assertFalse(path.exists());self.assertFalse((self.home/'agent/native-host.bin').exists());self.assertEqual(self.begin()['state'],'pending')
        value=auto.begin(self.home,'S-1-5-21-1-2-3-1001',True);self.assertEqual(value['state'],'needs_setup')
    def test_disabled_and_unlinked_devices_never_install(self):
        (self.home/'agent/native-auto-disabled.json').write_text('{"disabled":true}')
        self.assertEqual(self.begin()['state'],'disabled');(self.home/'agent/agent.json').unlink();self.assertEqual(self.begin()['state'],'unlinked')
        self.mock_acl.assert_not_called()
    def test_external_installation_and_previous_removed_record_are_not_overwritten(self):
        with patch.object(auto,'existing_provider',return_value=True):self.assertEqual(self.begin()['state'],'external')
        directory(self.service).register(self.pc['id'],dict(addresses=['10.82.173.55'],password='old-fixture-native-password',version='1.5.5'))
        self.assertEqual(self.begin()['state'],'previous');self.mock_acl.assert_not_called()
    def test_expired_or_bad_job_never_reaches_privileged_machine_configuration(self):
        result=self.begin();path=Path(result['job']);data=auto.job(path);data['expires']=time.time()-1
        path.write_bytes(protect(json.dumps(data).encode(),auto.PURPOSE+path.parent.name.encode(),machine=True))
        with patch.object(native,'configure_machine') as install:
            with self.assertRaises(ValueError):auto.privileged(path)
            with self.assertRaises(ValueError):auto.privileged(path.parent/'other.bin')
            install.assert_not_called()
    def test_changed_registration_cannot_receive_secret_from_previous_account(self):
        result=self.begin();path=Path(result['job']);self.config['id']='another-device';(self.home/'agent/agent.json').write_text(json.dumps(self.config),'utf-8')
        with self.assertRaises(ValueError):auto.finish(self.home,str(path))
        with self.service.db() as db:self.assertEqual(db.execute('SELECT count(*) FROM native_endpoints').fetchone()[0],0)
    def test_server_status_cannot_mark_unregistered_device_as_ready(self):
        book=directory(self.service);book.preparation(self.pc['id'],{'state':'ready'})
        row=next(r for r in book.fleet()['devices'] if r['id']==self.pc['id']);self.assertFalse(row['native_ready'])
    def test_failure_cleanup_cannot_delete_unrelated_files(self):
        file=self.home/'keep.txt';file.write_text('keep');auto.cleanup(self.home,str(file));self.assertEqual(file.read_text(),'keep')
    def test_registration_retries_without_reinstallation_after_network_loss(self):
        import agent
        original=agent.api;result=self.begin();path=Path(result['job']);password=auto.job(path)['password']
        def unavailable(config,route,*args,**kwargs):
            if route=='client/native-register':raise OSError('Synthetic network outage')
            return original(config,route,*args,**kwargs)
        with patch('agent.api',side_effect=unavailable),patch.object(native,'local_addresses',return_value=['10.82.173.55']):
            with self.assertRaises(OSError):auto.finish(self.home,str(path))
        self.assertEqual(auto.failed(self.home,'error')['state'],'waiting_server')
        with patch.object(native,'configure_machine') as machine:
            self.assertEqual(self.begin()['state'],'ready');machine.assert_not_called()
        state=native.read_sealed(self.home/'agent/native-host.bin',native.HOST_ENTROPY);self.assertEqual(state['password'],password);self.assertFalse(state['registration_pending'])
    def test_privileged_operation_still_requires_windows_administrator(self):
        result=self.begin();self.mock_acl.reset_mock()
        with patch.object(native.ctypes.windll.shell32,'IsUserAnAdmin',return_value=0):
            with self.assertRaises(ValueError):auto.privileged(result['job'])
        self.mock_acl.assert_not_called()
    def test_upgrade_to_vnc_preserves_legacy_secret_and_archive(self):
        old={'device':self.pc['id'],'password':'synthetic-existing-credential-123456','addresses':['26.18.148.50'],'version':'1.5.5','ready':True}
        native.write_sealed(self.home/'agent/native-host.bin',old,native.HOST_ENTROPY)
        directory(self.service).register(self.pc['id'],old)
        result=self.begin();self.assertEqual('needs_setup',result['state'])
        self.assertEqual(old['password'],auto.job(result['job'])['password'])
        self.assertEqual(old,native.read_sealed(self.home/'agent/native-host-rustdesk.bin',native.HOST_ENTROPY))
        with patch.object(native,'local_addresses',return_value=['26.18.148.50']):auto.finish(self.home,result['job'])
        row=next(r for r in directory(self.service).fleet()['devices'] if r['id']==self.pc['id']);self.assertEqual('vnc',row['provider'])
    def test_old_hub_cannot_relabel_legacy_endpoint_as_vnc(self):
        old={'device':self.pc['id'],'password':'synthetic-existing-credential-123456','ready':True}
        native.write_sealed(self.home/'agent/native-host.bin',old,native.HOST_ENTROPY)
        with patch('agent.api',return_value={'auto_setup':True,'server_id':self.service.server_id()}):self.assertEqual('waiting_server',self.begin()['state'])
        self.assertEqual(old,native.read_sealed(self.home/'agent/native-host.bin',native.HOST_ENTROPY));self.mock_acl.assert_not_called()
    def test_existing_external_vnc_is_not_overwritten_during_upgrade(self):
        old={'device':self.pc['id'],'password':'synthetic-existing-credential-123456','ready':True}
        native.write_sealed(self.home/'agent/native-host.bin',old,native.HOST_ENTROPY)
        with patch.object(auto,'existing_provider',return_value=True):self.assertEqual('external',self.begin()['state'])
        self.assertEqual(old,native.read_sealed(self.home/'agent/native-host.bin',native.HOST_ENTROPY));self.mock_acl.assert_not_called()
    def test_older_server_has_clear_message_and_cannot_start_elevation(self):
        from agent import ApiFailure
        with patch('agent.api',side_effect=ApiFailure(404,'Synthetic missing route')):
            with self.assertRaises(ValueError) as error:self.begin()
        self.assertIn('servidor',str(error.exception));self.assertIn('1.0.3',str(error.exception));self.mock_acl.assert_not_called()

if __name__=='__main__':unittest.main()
