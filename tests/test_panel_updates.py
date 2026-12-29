"""Synthetic panel updater integration. Fake installers are never executed."""
import hashlib,json,os,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_remote_support as fixture
import managed_updates as updates
import panel_updates as panel

@unittest.skipUnless(os.name=='nt','Windows updater')
class PanelUpdateTest(unittest.TestCase):
 setUp=fixture.RemoteSupportTest.setUp
 tearDown=fixture.RemoteSupportTest.tearDown
 request=fixture.RemoteSupportTest.request
 def prepare(self):
  home=Path(self.temp.name)/'isolated-client/agent';home.mkdir(parents=True);config=dict(id=self.pc['id'],token=self.pc['token'],url=self.base,server_id=self.service.server_id());(home/'agent.json').write_text(json.dumps(config))
  task=dict(id='12345678-1234-1234-1234-123456789abc',version='9.0.0')
  with self.service.db() as db:db.execute('INSERT INTO managed_updates VALUES(?,?,?,?,?,?,?)',(task['id'],self.pc['id'],task['version'],'queued','fixture',time.time(),time.time()))
  directory=home.parent/'updates'/task['id'];directory.mkdir(parents=True);installer=directory/'installer.exe';installer.write_bytes(b'synthetic fixture only, never executed')
  record=dict(task,installer=str(installer.resolve()),sha256=hashlib.sha256(installer.read_bytes()).hexdigest(),server_id=config['server_id'],ready=False)
  return home,task,record
 def test_panel_poll_downloads_when_no_print_agent_is_running(self):
  home,task,record=self.prepare()
  with patch.object(updates,'stage',return_value=record) as stage:
   self.assertTrue(panel.poll(home,{'agent_pid':0})['downloaded']);self.assertTrue(panel.poll(home,{'agent_pid':0})['ready']);stage.assert_called_once()
  self.assertEqual('ready',updates.pending(self.service,self.pc['id'])['status'])
  with patch.object(updates,'stage') as stage:self.assertTrue(panel.poll(home,{'agent_pid':0})['ready']);stage.assert_not_called()
 def test_running_agent_must_acknowledge_pause_before_install(self):
  home,task,record=self.prepare()
  with patch.object(updates,'stage',return_value=record):self.assertFalse(panel.poll(home,{'agent_pid':os.getpid()})['ready'])
  self.assertFalse(panel.poll(home,{'agent_pid':os.getpid()})['ready'])
  self.assertTrue((home/'update-pause-request.json').exists());self.assertTrue(panel.agent_pause(home));self.assertTrue(panel.poll(home,{'agent_pid':os.getpid()})['ready'])
 def test_open_operation_window_defers_without_claiming_completion(self):
  home,task,record=self.prepare()
  with patch.object(updates,'stage',return_value=record):self.assertFalse(panel.poll(home,{'ui_busy':True})['ready'])
  self.assertEqual('deferred',updates.pending(self.service,self.pc['id'])['status'])
 def test_failed_installer_is_reported_not_repeated(self):
  home,task,record=self.prepare();record['ready']=True;(home/'update-ready.json').write_text(json.dumps(record));(Path(record['installer']).parent/'apply-result.json').write_text('{"exit_code":1}')
  with patch.object(updates,'stage') as stage:self.assertFalse(panel.poll(home,{})['ready']);stage.assert_not_called()
  self.assertIsNone(updates.pending(self.service,self.pc['id']));self.assertFalse((home/'update-ready.json').exists())
 def test_only_actual_version_report_marks_update_completed(self):
  home,task,record=self.prepare();self.assertIsNotNone(updates.pending(self.service,self.pc['id']))
  self.assertEqual(200,self.request('pc/update-poll',dict(updates.heartbeat(home),app_version='9.0.0'),self.pc['token'])[0]);self.assertIsNone(updates.pending(self.service,self.pc['id']))
 def test_cannot_use_tablet_or_anonymous_token_for_pc_update_poll(self):
  home,task,record=self.prepare();self.assertEqual(403,self.request('pc/update-poll',updates.heartbeat(home),token='invalid-fixture')[0])
 def test_update_pause_expires_and_releases_claims(self):
  home,task,record=self.prepare();(home/'update-pause-request.json').write_text(json.dumps({'id':task['id'],'expires':time.time()-1}));self.assertFalse(panel.agent_pause(home));self.assertFalse((home/'update-pause-ack.json').exists())
 def test_stale_ack_from_another_process_cannot_allow_install(self):
  home,task,record=self.prepare();(home/'update-ready.json').write_text(json.dumps(record));(home/'update-pause-ack.json').write_text(json.dumps({'id':task['id'],'pid':999999,'updated':time.time()}));self.assertFalse(panel.poll(home,{'agent_pid':os.getpid()})['ready'])
 def test_unconfirmed_print_job_defers_update_and_leaves_agent_running(self):
  home,task,record=self.prepare();(home/'inflight.json').write_text('{}')
  with patch.object(updates,'stage',return_value=record):self.assertFalse(panel.poll(home,{'agent_pid':os.getpid()})['ready'])
  self.assertFalse((home/'update-pause-request.json').exists());self.assertEqual('deferred',updates.pending(self.service,self.pc['id'])['status'])
 def test_start_failure_clears_pause_and_reports_error(self):
  home,task,record=self.prepare();(home/'update-ready.json').write_text(json.dumps(record));(home/'update-pause-request.json').write_text('{}');self.assertTrue(panel.mark_apply(home,{'status':'error','message':'Synthetic blocked helper'})['ok']);self.assertFalse((home/'update-ready.json').exists());self.assertFalse((home/'update-pause-request.json').exists());self.assertIsNone(updates.pending(self.service,self.pc['id']))
if __name__=='__main__':unittest.main()
