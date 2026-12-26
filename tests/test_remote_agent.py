import base64
from pathlib import Path
import sys
import tempfile
import threading
import types
import unittest
from unittest.mock import MagicMock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from remote_agent import RemoteWorker
from remote_desktop import WindowsDesktop,Input

class RemoteAgentTest(unittest.TestCase):
    def test_support_beacon_runs_without_waiting_for_print_loop(self):
        contacted=threading.Event()
        def api(config,path,**kwargs):
            self.assertEqual('pc/remote/hint?admin=1',path);contacted.set();return {'session':None}
        with tempfile.TemporaryDirectory() as temp,patch('remote_agent.subprocess.Popen') as native:
            worker=RemoteWorker(temp,api);worker.capable=True
            worker.watch({'url':'http://127.0.0.1:1'})
            self.assertTrue(contacted.wait(1));worker.close();native.assert_not_called()

    def test_no_capture_before_authorization_or_without_visible_notice(self):
        with tempfile.TemporaryDirectory() as temp,patch('remote_desktop.WindowsDesktop') as desktop,patch('remote_agent.subprocess.Popen') as popen:
            worker=RemoteWorker(temp,lambda *a,**k:{'stop':True});worker.work({'id':'fixture','mode':'view','actor':'fixture@example.test'},{})
            desktop.assert_not_called();popen.assert_not_called()
            process=MagicMock();process.poll.return_value=0;popen.return_value=process
            worker.api=lambda *a,**k:{'events':[]};worker.work({'id':'fixture','mode':'view','actor':'fixture@example.test'},{})
            desktop.assert_not_called()

    def test_same_sequence_is_applied_once_and_inputs_release_on_disconnect(self):
        frames=[];desktop=MagicMock();desktop.capture.return_value=b'fixture-only-image'
        replies=[{'events':[{'seq':1,'type':'key','key':'ControlLeft','down':True}]},
                 {'events':[{'seq':1,'type':'key','key':'ControlLeft','down':True},{'seq':2,'type':'text','text':'x'}]}, {'stop':True}]
        def api(config,path,body,**kwargs):frames.append(body);return replies.pop(0)
        def launch(args,**kwargs):Path(args[6]).write_text('ready');process=MagicMock();process.poll.return_value=None;return process
        with tempfile.TemporaryDirectory() as temp,patch('remote_desktop.WindowsDesktop',return_value=desktop),patch('remote_agent.subprocess.Popen',side_effect=launch):
            worker=RemoteWorker(temp,api);worker.stop.wait=lambda seconds:False
            worker.work({'id':'fixture','mode':'control','actor':'fixture@example.test'},{})
            self.assertEqual([0,1,2],[body['ack'] for body in frames]);self.assertEqual(2,desktop.apply.call_count);desktop.release.assert_called_once()
            self.assertEqual([],list(Path(temp).iterdir()))

    def test_windows_input_adapter_without_executing_windows_input(self):
        desktop=WindowsDesktop.__new__(WindowsDesktop);desktop.keys=set();desktop.buttons=set();sent=[]
        desktop.send=lambda value:sent.append(value)
        desktop.apply({'type':'key','key':'ControlRight','down':True})
        self.assertEqual(1,sent[0].value.key.flags);self.assertIn('ControlRight',desktop.keys)
        desktop.apply({'type':'pointer','x':.5,'y':1,'action':'down','button':0})
        self.assertEqual(65535,sent[-1].value.mouse.dy);self.assertIn(0,desktop.buttons)
        desktop.apply({'type':'text','text':'ñ'});self.assertEqual(6,sent[-1].value.key.flags)
        desktop.release();self.assertFalse(desktop.keys);self.assertFalse(desktop.buttons)

if __name__=='__main__':unittest.main()
