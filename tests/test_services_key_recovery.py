"""Recovery of existing legacy keys; all data and credentials are synthetic."""
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/'.build/services-app'

class KeyRecovery(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='printer-tab-key-qa-');self.addCleanup(self.temp.cleanup);self.home=Path(self.temp.name)/'Datos-ServiciosMiPan'
        result=subprocess.run(['node','--disable-warning=ExperimentalWarning','tests/unified-seed.mjs'],input=json.dumps({'home':str(self.home),'password':secrets.token_urlsafe(24)}),encoding='utf-8',capture_output=True,cwd=ROOT/'services')
        self.assertEqual(result.returncode,0,result.stderr)
        self.keyfile=self.home/'data/.clave-servidor';self.key=self.keyfile.read_bytes();self.keyfile.unlink();self.database=self.home/'data/servicios.sqlite';self.before=hashlib.sha256(self.database.read_bytes()).hexdigest()
    def recover(self):
        result=subprocess.run([str(APP/'runtime/node.exe'),'--disable-warning=ExperimentalWarning',str(APP/'portable/recover-key.mjs')],input=json.dumps({'home':str(self.home)}),encoding='utf-8',capture_output=True,timeout=90,cwd=APP)
        self.assertEqual(hashlib.sha256(self.database.read_bytes()).hexdigest(),self.before)
        self.assertNotIn(self.key.hex(),result.stdout)
        return result,json.loads(result.stdout)
    def test_original_configuration_recovers_exact_key_without_touching_database(self):
        (self.home/'config.json').write_text(json.dumps({'settingsKey':self.key.hex()}),'utf-8')
        result,answer=self.recover();self.assertEqual(result.returncode,0,answer);self.assertEqual(answer['method'],'configuration');self.assertEqual(self.keyfile.read_bytes(),self.key)
    def test_wrong_configuration_never_creates_a_new_key(self):
        (self.home/'config.json').write_text(json.dumps({'settingsKey':secrets.token_hex(32)}),'utf-8')
        result,answer=self.recover();self.assertNotEqual(result.returncode,0);self.assertFalse(self.keyfile.exists());self.assertIn('error',answer)
    def test_verifies_alternative_configurations_against_existing_ciphertext(self):
        (self.home/'config.json').write_text(json.dumps({'settingsKey':secrets.token_hex(32)}),'utf-8')
        (self.home/'config.json.bak').write_text(json.dumps({'settingsKey':self.key.hex()}),'utf-8')
        result,answer=self.recover();self.assertEqual(result.returncode,0,answer);self.assertEqual(self.keyfile.read_bytes(),self.key)
    def test_missing_configuration_requests_backup_and_keeps_database_intact(self):
        result,answer=self.recover();self.assertNotEqual(result.returncode,0);self.assertFalse(self.keyfile.exists());self.assertIn('respaldo',answer['error'])

if __name__=='__main__':unittest.main()
