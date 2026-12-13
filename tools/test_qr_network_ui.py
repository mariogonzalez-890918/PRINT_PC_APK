from pathlib import Path
import subprocess,sys,tempfile,threading,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from hub import Service,Server
from ti_qr import blank_labels,save_settings
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as folder:
    s=Service(folder);s.create_owner('network@example.test','1234')
    base='http://192.178.0.220:8765';old=blank_labels(s.ti,dict(count=1,base_url=base))['labels'][0]['url'].split('/')[-1]
    save_settings(s.ti,dict(base_url=base,network=dict(enabled=True,include_existing=False,routes=[base,'http://26.18.148.82:8765','http://10.82.173.226:8765'])))
    new=blank_labels(s.ti,dict(count=1,base_url=base))['labels'][0]['url'].split('/')[-1]
    with s.db() as db:
        db.execute('DELETE FROM ti_qr_origins WHERE token=?',(old,));db.execute("DELETE FROM branding WHERE key IN ('ti_qr_url','qr_network')")
    server=Server(('127.0.0.1',0),s);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:subprocess.run(['node',str(root/'tools/test_qr_network_ui.cjs'),'http://127.0.0.1:'+str(server.server_port),old,new,s.server_id()],check=True,timeout=90)
    finally:server.shutdown();server.server_close();thread.join(3)
