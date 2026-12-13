from pathlib import Path
import tempfile,unittest,sys,subprocess,os,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from unittest.mock import patch
import app_paths
class PathsTest(unittest.TestCase):
    def test_repair_only_matches_actual_windows_current_user_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            good=Path(folder)/'Pastelería'/'AppData'/'Local';good.mkdir(parents=True)
            broken=str(good).encode('utf-8').decode('latin1')
            with patch.object(app_paths,'_environment',return_value=broken),patch.object(app_paths,'_known_folder',return_value=good):self.assertEqual(app_paths.data_home(),good/'JADPrint')
            other=Path(folder)/'Other';other.mkdir()
            with patch.object(app_paths,'_environment',return_value=broken),patch.object(app_paths,'_known_folder',return_value=other):self.assertEqual(app_paths.local_app_data(),Path(broken))
    def test_existing_folder_is_never_silently_changed(self):
        with tempfile.TemporaryDirectory() as folder:
            value=Path(folder)/'PastelerÃía';value.mkdir()
            with patch.object(app_paths,'_environment',return_value=str(value)),patch.object(app_paths,'_known_folder',side_effect=AssertionError('Must not choose another folder')):self.assertEqual(app_paths.local_app_data(),value)

    def test_real_runtime_creates_and_reads_account_in_accented_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            profile=Path(folder)/'Pastelería';profile.mkdir();env=dict(os.environ,LOCALAPPDATA=str(profile));main=Path(__file__).resolve().parents[1]/'pc/main.py'
            result=subprocess.run([sys.executable,str(main),'configure-hub','--headless'],input=json.dumps(dict(email='accent@example.test',password='1234')),capture_output=True,text=True,encoding='utf-8',env=env,timeout=20)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertTrue((profile/'JADPrint/hub/hub.sqlite3').exists())
            result=subprocess.run([sys.executable,str(main),'status','--headless'],capture_output=True,text=True,encoding='utf-8',env=env,timeout=20);self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertEqual(json.loads(result.stdout)['email'],'accent@example.test')
