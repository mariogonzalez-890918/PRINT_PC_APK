from pathlib import Path
import subprocess,sys,tempfile,threading,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from hub import Service,Server,digest
from backup_config import server_backup
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as folder:
    service=Service(folder);service.create_owner('backup-ui@example.test','1234')
    pc=service.register_pc('PC en respaldo',[]);service.save_inventory(pc['id'],{'platform':'Windows','summary':{},'components':[]})
    (root/'.build/console-restore-ui.zip').write_bytes(server_backup(service.home))
    extra=service.register_pc('PC posterior',[]);service.save_inventory(extra['id'],{'platform':'Windows','summary':{},'components':[]})
    with service.db() as db:db.execute('INSERT INTO sessions VALUES(?,?)',(digest('restore-ui-fixture'),time.time()+600))
    server=Server(('127.0.0.1',0),service);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:subprocess.run(['node',str(root/'tools/test_console_restore_ui.cjs'),'http://127.0.0.1:'+str(server.server_port),str(root/'.build/console-restore-ui.zip')],check=True,timeout=90)
    finally:server.shutdown();server.server_close();thread.join(3)
