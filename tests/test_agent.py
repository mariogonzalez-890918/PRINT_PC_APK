import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
import threading
import time
from concurrent.futures import Future
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
import agent

class AgentTest(unittest.TestCase):
    def test_upgraded_agent_uploads_extended_inventory_without_manual_request(self):
        class EndLoop(BaseException):pass
        snapshot={'platform':'Windows','schema_version':3,'summary':{'os':'Windows'},'components':[]}
        submitted=[]
        def fake_api(config,path,body=None,**kwargs):
            if path=='pc/heartbeat':return {}
            if path=='pc/inventory':submitted.append(body);return {'ok':True}
            if path=='pc/claim':raise EndLoop()
            raise AssertionError(path)
        def immediate(function,*args):
            future=Future();future.set_result(function(*args));return future
        pool=MagicMock();pool.submit.side_effect=immediate
        with tempfile.TemporaryDirectory() as temp:
            home=Path(temp);(home/'agent.json').write_text(json.dumps({'url':'http://127.0.0.1:9999','email':'test@example.test'}))
            kernel=MagicMock();kernel.GetLastError.return_value=0
            monitor=MagicMock();monitor.poll.return_value=(None,'Consulta local pendiente')
            with patch.object(agent,'api',side_effect=fake_api),patch('inventory.collect_windows',return_value=snapshot),patch.object(agent,'printers',return_value=[]),patch.object(agent,'PrinterMonitor',return_value=monitor),patch.object(agent,'ThreadPoolExecutor',return_value=pool),patch('windows_bridge.start',side_effect=RuntimeError('Bridge disabled in test')),patch('ctypes.windll.kernel32',kernel):
                with self.assertRaises(EndLoop):agent.run(home,interactive=False)
            self.assertEqual(snapshot,submitted[0]['inventory']);self.assertIsNone(submitted[0]['request'])
            self.assertEqual(3,json.loads((home/'inventory-schema.json').read_text())['schema'])

    def test_slow_heartbeat_does_not_delay_claiming(self):
        entered=threading.Event();release=threading.Event();claimed=[]
        def fake_api(config,path,body=None,**kwargs):
            if path=='pc/heartbeat':
                entered.set();release.wait(5);return {}
            if path=='pc/claim':
                self.assertTrue(entered.wait(1));self.assertFalse(release.is_set())
                claimed.append(time.monotonic());raise KeyboardInterrupt()
            raise AssertionError(path)
        with tempfile.TemporaryDirectory() as temp:
            home=Path(temp);(home/'agent.json').write_text(json.dumps({'url':'http://127.0.0.1:9999','email':'test@example.test'}))
            kernel=MagicMock();kernel.GetLastError.return_value=0
            monitor=MagicMock();monitor.poll.return_value=(None,'Actualizando')
            try:
                with patch.object(agent,'api',side_effect=fake_api),patch.object(agent,'PrinterMonitor',return_value=monitor),patch('windows_bridge.start',side_effect=RuntimeError('Disabled in test')),patch('ctypes.windll.kernel32',kernel):
                    agent.run(home,interactive=False)
            finally:release.set()
        self.assertEqual(1,len(claimed))

    def test_background_route_does_not_overwrite_newer_print_route(self):
        config={'url':'http://127.0.0.1:1'};future=Future()
        future.set_result(({'ok':True},{'url':'http://127.0.0.1:2'},config['url']))
        config['url']='http://127.0.0.1:3'
        self.assertTrue(agent.metadata_result(config,future)['ok'])
        self.assertEqual('http://127.0.0.1:3',config['url'])

    def test_pending_inventory_upload_does_not_block_print_or_acknowledge_it_early(self):
        pending=Future();printed=[];claims=[]
        snapshot={'schema_version':3,'summary':{'os':'Windows'},'components':[]}
        def fake_api(config,path,body=None,**kwargs):
            if path=='pc/heartbeat':return {'inventory_request':'request-1'}
            if path=='pc/claim':
                claims.append(path)
                if len(claims)==1:return {'job':{'id':'job-1','name':'Synthetic'}}
                raise KeyboardInterrupt()
            if path=='pc/finish':return {'ok':True}
            raise AssertionError(path)
        def immediate(function,*args):
            if function is agent.metadata_request and args[1]=='pc/inventory':
                self.assertEqual('request-1',args[2]['request']);return pending
            future=Future();future.set_result(function(*args));return future
        def fake_print(config,job,home,monitor):
            self.assertFalse(pending.done())
            self.assertTrue((home/'inflight.json').exists())
            self.assertFalse((home/'inventory-schema.json').exists())
            printed.append(job['id']);return 'submitted','Synthetic driver only'
        pool=MagicMock();pool.submit.side_effect=immediate
        with tempfile.TemporaryDirectory() as temp:
            home=Path(temp);(home/'agent.json').write_text(json.dumps({'url':'http://127.0.0.1:9999','email':'test@example.test'}))
            kernel=MagicMock();kernel.GetLastError.return_value=0
            monitor=MagicMock();monitor.poll.return_value=([], '')
            with patch.object(agent,'api',side_effect=fake_api),patch.object(agent,'execute_print',side_effect=fake_print),patch('inventory.collect_windows',return_value=snapshot),patch.object(agent,'ThreadPoolExecutor',return_value=pool),patch.object(agent,'PrinterMonitor',return_value=monitor),patch('windows_bridge.start',side_effect=RuntimeError('Disabled in test')),patch('ctypes.windll.kernel32',kernel):
                agent.run(home,interactive=False)
            self.assertEqual(['job-1'],printed);self.assertFalse((home/'inflight.json').exists())

    def test_discovery_uses_isolated_native_enumeration_and_friendly_timeout(self):
        with patch.object(agent.subprocess,'run',return_value=types.SimpleNamespace(returncode=0,stdout=json.dumps({'printers':['bixo','Impresora áé']}).encode())) as run:
            self.assertEqual(['bixo','Impresora áé'],agent.printers())
            self.assertTrue(run.call_args.args[0][1].endswith('windows_printers.py'));self.assertEqual(8,run.call_args.kwargs['timeout'])
            self.assertNotIn('powershell.exe',run.call_args.args[0])
        with patch.object(agent.subprocess,'run',side_effect=subprocess.TimeoutExpired('native-enumeration',8)):
            with self.assertRaisesRegex(RuntimeError,'Cola de impresión'):agent.printers()

    def test_inventory_retry_keeps_request_and_waits_without_stalling_claims(self):
        clock=[0];uploads=[];claims=[]
        snapshot={'schema_version':3,'summary':{'os':'Windows'},'components':[]}
        def fake_api(config,path,body=None,**kwargs):
            if path=='pc/heartbeat':return {'inventory_request':'original-request'}
            if path=='pc/inventory':
                uploads.append((clock[0],body))
                if len(uploads)==1:raise OSError('Synthetic disconnect')
                return {'ok':True}
            if path=='pc/claim':
                claims.append(clock[0])
                if len(claims)>3:raise KeyboardInterrupt()
                return {'job':None}
            raise AssertionError(path)
        def immediate(function,*args):
            future=Future()
            try:future.set_result(function(*args))
            except Exception as error:future.set_exception(error)
            return future
        pool=MagicMock();pool.submit.side_effect=immediate
        with tempfile.TemporaryDirectory() as temp:
            home=Path(temp);(home/'agent.json').write_text(json.dumps({'url':'http://127.0.0.1:9999','email':'test@example.test'}))
            kernel=MagicMock();kernel.GetLastError.return_value=0
            monitor=MagicMock();monitor.poll.return_value=([], '')
            with patch.object(agent,'api',side_effect=fake_api),patch('inventory.collect_windows',return_value=snapshot),patch.object(agent,'ThreadPoolExecutor',return_value=pool),patch.object(agent,'PrinterMonitor',return_value=monitor),patch.object(agent.time,'monotonic',side_effect=lambda:clock[0]),patch.object(agent.time,'sleep',side_effect=lambda _:clock.__setitem__(0,clock[0]+10)),patch('windows_bridge.start',side_effect=RuntimeError('Disabled in test')),patch('ctypes.windll.kernel32',kernel):
                agent.run(home,interactive=False)
            self.assertEqual([0,30],[item[0] for item in uploads])
            self.assertEqual(['original-request']*2,[item[1]['request'] for item in uploads])
            self.assertEqual(3,json.loads((home/'inventory-schema.json').read_text())['schema'])

    def test_discovery_empty_is_valid_but_invalid_response_is_not(self):
        for payload,code in [(b'{"printers":[]}',0),(b'{"error":"spooler unavailable"}',1),(b'not json',0)]:
            with patch.object(agent.subprocess,'run',return_value=types.SimpleNamespace(returncode=code,stdout=payload)):
                if payload==b'{"printers":[]}':self.assertEqual([],agent.printers())
                else:
                    with self.assertRaises(RuntimeError):agent.printers()
        names=['Physical Bixo']+['PRINTER-TAB - proxy '+str(i) for i in range(201)]
        with patch.object(agent.subprocess,'run',return_value=types.SimpleNamespace(returncode=0,stdout=json.dumps({'printers':names}).encode())):
            self.assertEqual(['Physical Bixo'],agent.printers())
            self.assertEqual(names,agent.printers(include_managed=True))

    def test_print_command_passes_printer_name_as_one_argument_and_cleans_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            job={'id':'test-id','mime':'application/pdf','printer_name':'EPSON & Caja "1"',
                 'copies':2,'scale':'noscale','color':'monochrome','paper':'driver'}
            with patch.object(agent,'api',return_value=b'%PDF-1.4'),patch.object(agent,'printers',return_value=[job['printer_name']]),patch.object(agent.Path,'is_file',return_value=True),patch.object(agent.subprocess,'run',return_value=types.SimpleNamespace(returncode=0)) as run:
                status,message=agent.execute_print({},job,home)
                self.assertEqual('submitted',status)
                args=run.call_args.args[0]
                self.assertEqual(job['printer_name'],args[2])
                self.assertIn('2x,noscale,monochrome',args)
                self.assertNotIn('shell',run.call_args.kwargs)
            self.assertEqual([],list((home/'work').iterdir()))

    def test_timeout_is_uncertain_and_never_claims_physical_success(self):
        job={'id':'test-id','mime':'application/pdf','printer_name':'BIXOLON',
             'copies':1,'scale':'fit','color':'color','paper':'A4'}
        with tempfile.TemporaryDirectory() as tmp,patch.object(agent,'api',return_value=b'%PDF-1.4'),patch.object(agent,'printers',return_value=['BIXOLON']),patch.object(agent.Path,'is_file',return_value=True),patch.object(agent.subprocess,'run',side_effect=subprocess.TimeoutExpired('engine',180)):
            status,message=agent.execute_print({},job,Path(tmp))
            self.assertEqual('unknown',status)
            self.assertIn('cola de Windows',message)

    def test_recent_positive_discovery_avoids_enumeration_but_cache_miss_checks_windows(self):
        job={'id':'test-cache','mime':'application/pdf','printer_name':'BIXOLON',
             'copies':1,'scale':'fit','color':'color','paper':'driver'}
        monitor=MagicMock()
        with tempfile.TemporaryDirectory() as tmp,patch.object(agent,'api',return_value=b'%PDF-1.4'),patch.object(agent,'printers',return_value=[]) as discover,patch.object(agent.Path,'is_file',return_value=True),patch.object(agent.subprocess,'run',return_value=types.SimpleNamespace(returncode=0)) as engine:
            monitor.recent.return_value=['BIXOLON']
            self.assertEqual('submitted',agent.execute_print({},job,Path(tmp),monitor)[0]);discover.assert_not_called()
            for names in (None,[],['Another printer']):
                monitor.recent.return_value=names
                with self.assertRaisesRegex(ValueError,'ya no está instalada'):agent.execute_print({},job,Path(tmp),monitor)
            self.assertEqual(3,discover.call_count);self.assertEqual(1,engine.call_count)
            self.assertEqual([],list((Path(tmp)/'work').iterdir()))
