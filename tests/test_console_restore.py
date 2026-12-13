import hashlib,io,json,threading,time,unittest
from pathlib import Path
import test_ti_inventory as fixtures
from hub import Service
from backup_config import server_backup,read_backup
from console_restore import preview,restore,previous
from ti_qr import labels,blank_labels
from maintenance import Gate,Busy
from access_control import save_user,login

class ConsoleRestoreTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    create=fixtures.TIInventoryTest.create
    def test_restore_preserves_credentials_and_new_qrs_suspends_missing_assets(self):
        old=self.create(description='Asset en respaldo');content=server_backup(self.service.home)
        newer=self.create(description='Creado después');tag=labels(self.store,dict(ids=[newer],base_url='http://10.82.173.226:8765'))['labels'][0];token=tag['url'].split('/')[-1]
        free=blank_labels(self.store,dict(count=1,base_url='http://10.82.173.226:8765'))['labels'][0]['url'].split('/')[-1]
        before=self.service.owner_email();v=preview(self.service,content);self.assertEqual(v['counts']['assets'],1);self.assertEqual(self.store.listing({})['total'],2)
        restore(self.service,content,v['sha256'],'RESTAURAR');self.assertEqual(self.service.owner_email(),before);self.assertEqual(self.store.listing({})['total'],1);self.assertEqual(self.store.listing({})['items'][0]['id'],old)
        with self.service.db() as db:
            row=db.execute('SELECT * FROM ti_qr_tokens WHERE token=?',(token,)).fetchone();self.assertEqual(row['status'],'suspended');self.assertIsNone(row['asset_id']);self.assertEqual(db.execute('SELECT base_url FROM ti_qr_origins WHERE token=?',(token,)).fetchone()[0],'http://10.82.173.226:8765')
            self.assertIsNotNone(db.execute('SELECT * FROM ti_qr_tokens WHERE token=?',(free,)).fetchone())
        self.assertTrue(login(self.service,self.actor,'1234')['token']);self.assertTrue(read_backup(previous(self.service)).startswith(b'SQLite format'))
    def test_invalid_or_other_account_never_replaces_current(self):
        self.create();content=server_backup(self.service.home)
        for digest,confirmation in [('wrong','RESTAURAR'),(hashlib.sha256(content).hexdigest(),'NO')]:
            with self.assertRaises(ValueError):restore(self.service,content,digest,confirmation)
        with self.assertRaises(ValueError):preview(self.service,b'not a zip')
        other=Service(self.service.home/'other');other.create_owner('different@example.test','1234')
        with self.assertRaises(ValueError):preview(self.service,server_backup(other.home))
        self.assertEqual(self.store.listing({})['total'],1)
    def test_pending_print_job_blocks_restore(self):
        content=server_backup(self.service.home)
        with self.service.db() as db:db.execute("INSERT INTO jobs(id,status) VALUES('synthetic-pending','claimed')")
        with self.assertRaises(ValueError):restore(self.service,content,hashlib.sha256(content).hexdigest(),'RESTAURAR')
        with self.service.db() as db:self.assertEqual(db.execute("SELECT status FROM jobs WHERE id='synthetic-pending'").fetchone()[0],'claimed')

class RestoreAccessTest(unittest.TestCase):
    setUp=fixtures.TIHttpTest.setUp
    tearDown=fixtures.TIHttpTest.tearDown
    request=fixtures.TIHttpTest.request
    def test_nonowners_cannot_restore_or_download_safety_copy(self):
        for role in ('auditor','sistemas','administrador_ti'):
            email=role+'@example.test';save_user(self.service,dict(email=email,name=role,role=role,password='1234'));token=login(self.service,email,'1234')['token']
            for path in ('/api/admin/backup-preview','/api/admin/backup-restore'):self.assertEqual(self.request(path,token,{})[0],403)
            self.assertEqual(self.request('/api/admin/backup-before-restore.zip',token)[0],403)

class MaintenanceTest(unittest.TestCase):
    def test_new_requests_blocked_and_old_requests_drain(self):
        gate=Gate();started=threading.Event();done=threading.Event()
        def writer():
            started.set()
            with gate.enter(True):done.set()
        with gate.enter():
            t=threading.Thread(target=writer);t.start();started.wait(1)
            deadline=time.monotonic()+1
            while not gate.writer and time.monotonic()<deadline:time.sleep(.01)
            with self.assertRaises(Busy):
                with gate.enter():pass
            self.assertFalse(done.is_set())
        t.join(2);self.assertTrue(done.is_set())
