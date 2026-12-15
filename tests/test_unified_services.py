import hashlib
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from unified_services import inspect,migrate,stopped,MigrationLock
import unified_services

class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.source=self.root/'Datos-ServiciosMiPan';data=self.source/'data';data.mkdir(parents=True);(data/'.clave-servidor').write_bytes(bytes(range(32)))
        with closing(sqlite3.connect(data/'servicios.sqlite')) as db,db:
            db.executescript((Path(__file__).resolve().parents[1]/'services/portable/schema.sql').read_text('utf-8'));db.execute('PRAGMA user_version=1')
            db.execute('INSERT INTO Role(id,name) VALUES(?,?)',('ADMIN','Administrador'))
            db.execute('INSERT INTO User(id,email,name,passwordHash,roleId) VALUES(?,?,?,?,?)',('user','test@example.test','Usuario conservado','hash original','ADMIN'))
        self.home=self.root/'JADPrint'/'hub';self.home.mkdir(parents=True)
    def test_complete_copy_preserves_key_rows_files_and_source(self):
        data=self.source/'data';(data/'documents').mkdir();(data/'documents'/'historico.pdf').write_bytes(b'%PDF-1.4 original');(data/'evidence').mkdir();(data/'evidence'/'anterior.png').write_bytes(b'foto original')
        before=inspect(self.source);report=migrate(self.home,self.source,before['fingerprint'],'MIGRAR');target=Path(report['destination'])
        self.assertEqual(inspect(self.source)['fingerprint'],before['fingerprint']);self.assertEqual(inspect(target)['ledger'],before['ledger'])
        self.assertEqual((target/'data/.clave-servidor').read_bytes(),bytes(range(32)));self.assertEqual((target/'data/documents/historico.pdf').read_bytes(),b'%PDF-1.4 original')
        self.assertTrue((self.home/'services-module.json').is_file());self.assertEqual(report['counts']['User'],1)
        with self.assertRaises(ValueError):migrate(self.home,self.source,before['fingerprint'],'MIGRAR')
    def test_stale_preview_does_not_migrate(self):
        before=inspect(self.source)
        with closing(sqlite3.connect(self.source/'data/servicios.sqlite')) as db,db:db.execute("UPDATE User SET name='Cambio posterior'")
        with self.assertRaisesRegex(ValueError,'cambiaron'):migrate(self.home,self.source,before['fingerprint'],'MIGRAR')
        self.assertFalse((self.home.parent/'services').exists())
    def test_running_server_is_rejected_without_terminating_process(self):
        (self.source/'.servidor.lock').write_text(str(os.getpid()))
        with self.assertRaisesRegex(ValueError,'sigue abierto'):inspect(self.source)
        self.assertTrue(os.getpid()>0)
    def test_missing_key_or_symlink_is_not_replaced(self):
        key=self.source/'data/.clave-servidor';key.unlink()
        with self.assertRaises(ValueError):inspect(self.source)
        self.assertFalse(key.exists());self.assertFalse((self.home.parent/'services').exists())
    def test_requires_explicit_confirmation(self):
        before=inspect(self.source)
        with self.assertRaises(ValueError):migrate(self.home,self.source,before['fingerprint'],'')
        self.assertFalse((self.home.parent/'services').exists())
    def test_windows_directory_rename_denied_still_activates_verified_copy(self):
        before=inspect(self.source);replace=os.replace;directory_calls=[]
        def denied_directory(src,dst):
            if Path(src).is_dir():
                directory_calls.append(str(src));raise PermissionError(5,'Acceso denegado')
            return replace(src,dst)
        with patch('unified_services.os.replace',side_effect=denied_directory):report=migrate(self.home,self.source,before['fingerprint'],'MIGRAR')
        self.assertEqual(directory_calls,[]);self.assertEqual(inspect(Path(report['destination']))['ledger'],before['ledger']);self.assertEqual(inspect(self.source)['fingerprint'],before['fingerprint'])
    def test_existing_services_directory_is_preserved(self):
        existing=self.home.parent/'services';existing.mkdir();(existing/'keep.txt').write_text('datos anteriores','utf-8');before=inspect(self.source)
        report=migrate(self.home,self.source,before['fingerprint'],'MIGRAR');self.assertNotEqual(Path(report['destination']),existing);self.assertEqual((existing/'keep.txt').read_text('utf-8'),'datos anteriores')
    def test_failed_activation_reuses_verified_copy_without_overwriting_source(self):
        before=inspect(self.source);atomic=unified_services.atomic
        def deny_configuration(path,value):
            if Path(path)==self.home/'services-module.json':raise PermissionError(5,'Acceso denegado')
            return atomic(path,value)
        with patch('unified_services.atomic',side_effect=deny_configuration):
            with self.assertRaisesRegex(ValueError,'copia verificada'):migrate(self.home,self.source,before['fingerprint'],'MIGRAR')
        copies=[p for p in self.home.parent.glob('services-*') if p.is_dir()];self.assertEqual(len(copies),1);digest=hashlib.sha256((copies[0]/'data/servicios.sqlite').read_bytes()).hexdigest()
        report=migrate(self.home,self.source,before['fingerprint'],'MIGRAR');self.assertEqual(Path(report['destination']),copies[0]);self.assertEqual(hashlib.sha256((copies[0]/'data/servicios.sqlite').read_bytes()).hexdigest(),digest);self.assertEqual(inspect(self.source)['fingerprint'],before['fingerprint'])
    def test_parallel_migration_is_rejected(self):
        before=inspect(self.source)
        with MigrationLock(self.home):
            with self.assertRaisesRegex(ValueError,'en curso'):migrate(self.home,self.source,before['fingerprint'],'MIGRAR')
        self.assertFalse((self.home/'services-module.json').exists())
    def test_interrupted_copy_can_resume_in_same_owned_directory(self):
        before=inspect(self.source);copy=unified_services.shutil.copy2
        def interrupt_copy(src,dst):raise PermissionError(5,'Acceso denegado temporal')
        with patch('unified_services.shutil.copy2',side_effect=interrupt_copy):
            with self.assertRaises(PermissionError):migrate(self.home,self.source,before['fingerprint'],'MIGRAR')
        copies=[p for p in self.home.parent.glob('services-*') if p.is_dir()];self.assertEqual(len(copies),1);self.assertFalse((self.home/'services-module.json').exists())
        report=migrate(self.home,self.source,before['fingerprint'],'MIGRAR');self.assertEqual(Path(report['destination']),copies[0]);self.assertEqual(inspect(self.source)['fingerprint'],before['fingerprint']);self.assertEqual(inspect(copies[0])['ledger'],before['ledger'])

if __name__=='__main__':unittest.main()
