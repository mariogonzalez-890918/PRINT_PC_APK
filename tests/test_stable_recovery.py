from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]

@unittest.skipUnless(__import__('os').name=='nt','Herramienta Windows')
class StableRecovery(unittest.TestCase):
    def test_snapshot_and_restore_only_on_temporary_program_files(self):
        helper=ROOT/'.build/downloads/recovery-stable/RecoveryApply.exe'
        with tempfile.TemporaryDirectory(prefix='printer-tab-recovery-qa-') as temp:
            root=Path(temp);app=root/'program';(app/'pc').mkdir(parents=True)
            (app/'pc/version.py').write_text("VERSION='0.9.5'\n",encoding='utf-8');(app/'PRINTER-TAB.exe').write_bytes(b'fixture old program; never executed')
            userdata=root/'user-data.txt';userdata.write_text('conservar inventario',encoding='utf-8')
            def run(*args):
                result=subprocess.run([str(helper),*map(str,args)],capture_output=True,encoding='utf-8',timeout=30)
                self.assertEqual(result.returncode,0,result.stderr);return result.stdout
            self.assertEqual(run('--version',app),'0.9.5');run('--snapshot',app,'0.9.6')
            (app/'pc/version.py').write_text("VERSION='0.9.6'\n",encoding='utf-8');(app/'PRINTER-TAB.exe').write_bytes(b'fixture new program; never executed')
            self.assertEqual(run('--check',app),'0.9.5');run('--restore-only',app)
            self.assertEqual(run('--version',app),'0.9.5');self.assertEqual((app/'PRINTER-TAB.exe').read_bytes(),b'fixture old program; never executed');self.assertEqual(userdata.read_text('utf-8'),'conservar inventario')

if __name__=='__main__':unittest.main()
