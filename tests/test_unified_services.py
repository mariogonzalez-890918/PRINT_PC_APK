import hashlib
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from unified_services import inspect,migrate,stopped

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

if __name__=='__main__':unittest.main()
