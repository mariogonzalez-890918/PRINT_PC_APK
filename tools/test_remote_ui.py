"""Temporary synthetic server and browser; never starts a desktop/notice process."""
import base64
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from hub import Service,Server,digest
from remote_support import manager
from PIL import Image,ImageDraw

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='printer-tab-remote-ui-') as temp:
    service=Service(temp);service.create_owner('fixture@example.test','fixture-remote-only')
    with service.db() as db:db.execute('INSERT INTO sessions VALUES(?,?)',(digest('remote-ui-fixture'),time.time()+600))
    pc=service.register_pc('PC de prueba · sin escritorio real',[]);manager(service).report(pc['id'],True,admin_capable=True)
    from native_support import directory
    directory(service).register(pc['id'],dict(addresses=['10.82.173.55'],password='native-ui-target-fixture-only',version='fixture; no real provider'))
    image=Image.new('RGB',(800,450),'#e6edf6');ImageDraw.Draw(image).text((40,40),'PRINTER-TAB / QA / SIMULATED DESKTOP',fill='black')
    content=io.BytesIO();image.save(content,'JPEG')
    fixture=Path(temp)/'frame.json';fixture.write_text(__import__('json').dumps({'device':pc['id'],'token':pc['token'],'frame':base64.b64encode(content.getvalue()).decode()}))
    server=Server(('127.0.0.1',0),service);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        result=subprocess.run(['node',str(root/'tools/test_remote_ui.cjs'),'http://127.0.0.1:'+str(server.server_port),str(fixture),str(root/'.build/beta6-support-ui.png')],cwd=root,timeout=120)
        if result.returncode:raise SystemExit(result.returncode)
    finally:server.shutdown();server.server_close();thread.join(3)
