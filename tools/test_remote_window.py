"""Headless window QA with a fake desktop; no screen/input/Windows processes."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from hub import Service,Server,digest
from remote_support import manager
from remote_stream_client import run
from PIL import Image

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='printer-tab-window-qa-') as temp:
    service=Service(temp);service.create_owner('fixture@example.test','fixture-remote-only')
    with service.db() as db:db.execute('INSERT INTO sessions VALUES(?,?)',(digest('remote-ui-fixture'),time.time()+600))
    pc=service.register_pc('PC simulada · canal continuo',[]);support=manager(service);support.report(pc['id'],True)
    image=io.BytesIO();Image.new('RGB',(800,450),'#296090').save(image,'JPEG');jpeg=image.getvalue()
    class Desktop:
        def __init__(self):self.events=[];self.profiles=[];self.released=0
        def capture(self,profile):self.profiles.append(profile);return jpeg
        def apply(self,event):self.events.append(event)
        def release(self):self.released+=1
    desktop=Desktop();stop=threading.Event();failures=[]
    server=Server(('127.0.0.1',0),service);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base='http://127.0.0.1:'+str(server.server_port)
    def pc_loop():
        try:
            while not stop.wait(.1):
                hint=support.hint(pc['id'])
                if hint:
                    worker=SimpleNamespace(home=Path(temp),stop=stop,input_lock=threading.Lock())
                    run(worker,hint,{'url':base,'server_id':service.server_id(),'token':pc['token']},desktop,SimpleNamespace(poll=lambda:None),'simulated-instance-1234')
                    break
        except Exception as e:failures.append(type(e).__name__+': '+str(e))
    agent=threading.Thread(target=pc_loop,daemon=True);agent.start()
    try:
        result=subprocess.run(['node',str(root/'tools/test_remote_window.cjs'),base,str(root/'.build/remote-window-1.0.1.png')],cwd=root,timeout=90)
        if result.returncode:raise SystemExit(result.returncode)
        agent.join(4)
        assert not failures,failures
        assert any(e.get('type')=='text' and e.get('text')=='a' for e in desktop.events),desktop.events
        assert 'text' in desktop.profiles,desktop.profiles
        assert desktop.released>0
        assert not (Path(temp)/'remote-active.json').exists()
        print('PASS synthetic agent: binary JPEG, independent input, quality profile, release on close, no desktop capture.')
    finally:
        stop.set();agent.join(4);server.shutdown();server.server_close();thread.join(3)
