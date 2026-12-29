"""Fleet policy integration: no real executable download/installation occurs."""
import sys,json,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_ti_inventory as fixtures
import managed_updates as updates

class FleetPolicyTest(unittest.TestCase):
 setUp=fixtures.TIHttpTest.setUp
 tearDown=fixtures.TIHttpTest.tearDown
 request=fixtures.TIHttpTest.request
 def assets(self):
  return [dict(name='PRINTER-TAB-Instalador-2.0.0'+suffix+'.exe',state='uploaded',size=1,digest='sha256:'+'0'*64,browser_download_url='https://github.com/'+updates.REPO+'/releases/download/v2.0.0/PRINTER-TAB-Instalador-2.0.0'+suffix+'.exe') for suffix in ('','-x86')]
 def report(self,pc,**changes):
  body=dict(app_version='0.8.0',architecture='x86',update_capable=True,server_host=False);body.update(changes);return self.request('/api/pc/heartbeat',pc['token'],body)
 def enable(self,**extra):
  with patch.object(updates,'release_assets',return_value=self.assets()):
   return updates.set_policy(self.service,dict(enabled=True,version='2.0.0',**extra))
 def test_bulk_includes_known_offline_pc_without_live_reachability_probe(self):
  pc=self.service.register_pc('Offline compatible PC',[]);self.report(pc);result=self.enable();self.assertEqual(1,result['scheduled']);self.assertEqual('2.0.0',updates.pending(self.service,pc['id'])['version'])
 def test_unknown_and_new_devices_receive_goal_on_next_old_client_heartbeat(self):
  pc=self.service.register_pc('Not yet reported',[]);self.assertEqual(0,self.enable()['scheduled']);status,raw,_=self.report(pc);self.assertEqual(200,status);self.assertEqual('2.0.0',json.loads(raw)['update']['version'])
  later=self.service.register_pc('Registered after enabling policy',[]);status,raw,_=self.report(later);self.assertEqual('2.0.0',json.loads(raw)['update']['version'])
 def test_repeated_heartbeats_and_button_do_not_duplicate_tasks(self):
  pc=self.service.register_pc('One task only',[]);self.report(pc);self.enable();self.report(pc);self.assertEqual(0,self.enable()['scheduled'])
  with self.service.db() as db:self.assertEqual(1,db.execute('SELECT count(*) FROM managed_updates WHERE device=?',(pc['id'],)).fetchone()[0])
 def test_server_legacy_disabled_and_current_are_not_installed(self):
  for name,body in [('server',{'server_host':True}),('legacy',{'update_capable':False}),('current',{'app_version':'2.0.0'}),('newer',{'app_version':'3.0.0'}),('disabled',{})]:
   pc=self.service.register_pc(name,[]);self.report(pc,**body)
   if name=='disabled':
    with self.service.db() as db:db.execute('UPDATE devices SET enabled=0 WHERE id=?',(pc['id'],))
  self.assertEqual(0,self.enable()['scheduled'])
 def test_failed_install_does_not_loop_until_admin_explicitly_retries(self):
  pc=self.service.register_pc('Failure fixture',[]);self.report(pc);self.enable();task=updates.pending(self.service,pc['id']);updates.status(self.service,pc['id'],dict(id=task['id'],status='error',message='Synthetic failure'));self.report(pc);self.assertIsNone(updates.pending(self.service,pc['id']));self.assertEqual(1,self.enable(retry_failed=True)['scheduled'])
 def test_disable_stops_future_assignments_but_preserves_already_sent(self):
  pc=self.service.register_pc('Queued remains',[]);self.report(pc);self.enable();updates.set_policy(self.service,{'enabled':False});self.assertIsNotNone(updates.pending(self.service,pc['id']));later=self.service.register_pc('Later not queued',[]);self.report(later);self.assertIsNone(updates.pending(self.service,later['id']))
 def test_policy_requires_admin_and_bad_release_never_persists(self):
  self.assertEqual(403,self.request('/api/admin/updates/policy','not-a-token',{'enabled':True,'version':'2.0.0'})[0])
  from access_control import save_user,login
  save_user(self.service,dict(email='staff@example.test',name='Systems fixture',role='sistemas',password='test-password'))
  staff=login(self.service,'staff@example.test','test-password')['token']
  self.assertEqual(403,self.request('/api/admin/updates/policy',staff,{'enabled':True,'version':'2.0.0'})[0])
  with patch.object(updates,'release_assets',return_value=[]):
   with self.assertRaises(ValueError):updates.set_policy(self.service,{'enabled':True,'version':'2.0.0'})
  with self.service.db() as db:self.assertFalse(updates.policy_state(db)['enabled'])
  with patch.object(updates,'release_assets',return_value=self.assets()):
   status,raw,_=self.request('/api/admin/updates/policy','admin-fixture',{'enabled':True,'version':'2.0.0'})
  self.assertEqual(200,status);self.assertTrue(json.loads(raw)['ok'])
  status,raw,_=self.request('/api/admin/updates','admin-fixture');self.assertEqual(200,status);self.assertEqual('2.0.0',json.loads(raw)['policy']['version'])
 def test_policy_survives_service_restart_and_waits_for_actual_version(self):
  from hub import Service
  pc=self.service.register_pc('Restart fixture',[]);self.report(pc);self.enable();reopened=Service(self.service.home);self.assertIsNotNone(updates.pending(reopened,pc['id']));updates.report_version(reopened,pc['id'],dict(app_version='2.0.0',architecture='x86',update_capable=True));self.assertIsNone(updates.pending(reopened,pc['id']))

if __name__=='__main__':unittest.main()
