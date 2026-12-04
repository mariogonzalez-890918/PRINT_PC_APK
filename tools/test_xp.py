"""Native XP protocol smoke test against an isolated hub; never prints."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import threading
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from hub import Service,Server
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='printer-tab-xp-protocol-') as temp:
    folder=Path(temp);service=Service(folder/'hub');service.create_owner('xp@example.test','1234')
    pc=service.register_pc('XP fixture',[]);source=service.register_pc('Source fixture',['PDF fixture'])
    with service.db() as db:
        printer=db.execute('SELECT id FROM printers WHERE pc=?',(source['id'],)).fetchone()[0]
        db.execute('INSERT INTO grants VALUES(?,?)',(pc['id'],printer))
    server=Server(('127.0.0.1',0),service);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    profile=folder/'profile';profile.mkdir();document=folder/'synthetic.pdf';document.write_bytes(b'%PDF-1.4 synthetic XP upload - no physical print')
    try:
        process=subprocess.run([str(root/'.build/xp-tests.exe'),'http://127.0.0.1:'+str(server.server_port),service.server_id(),pc['token'],pc['id'],str(profile),printer,str(document)],capture_output=True,timeout=45)
        if process.returncode:raise RuntimeError(process.stderr.decode(errors='replace'))
        print(process.stdout.decode(errors='replace').strip())
        with service.db() as db:
            jobs=db.execute('SELECT * FROM jobs').fetchall();assert len(jobs)==1 and jobs[0]['status']=='queued'
            assert db.execute('SELECT count(*) FROM printers WHERE pc=?',(pc['id'],)).fetchone()[0]==1
        assert not (profile/'envio.json').exists()
        print('Hub received one queued PDF; synthetic source has no running agent and no physical printing.')
    finally:
        server.shutdown();server.server_close();thread.join(3)
