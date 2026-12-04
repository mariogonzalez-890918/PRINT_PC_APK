"""Native XP protocol smoke test against an isolated hub; never prints."""
from pathlib import Path
import json
import argparse
import subprocess
import sys
import tempfile
import threading
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from hub import Service,Server,digest
from registration import make_registration
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--windows7',action='store_true');args=parser.parse_args()
test_binary='win7-tests.exe' if args.windows7 else 'xp-tests.exe'
with tempfile.TemporaryDirectory(prefix='printer-tab-xp-protocol-') as temp:
    folder=Path(temp);service=Service(folder/'hub');service.create_owner('xp@example.test','1234')
    pc=service.register_pc('XP fixture',[]);source=service.register_pc('Source fixture',['PDF fixture'])
    with service.db() as db:
        printer=db.execute('SELECT id FROM printers WHERE pc=?',(source['id'],)).fetchone()[0]
        db.execute('INSERT INTO grants VALUES(?,?)',(pc['id'],printer))
    server=Server(('127.0.0.1',0),service);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    profile=folder/'profile';profile.mkdir();document=folder/'synthetic.pdf';document.write_bytes(b'%PDF-1.4 synthetic XP upload - no physical print')
    code='XP-PROBE-ONLY'
    with service.db() as db:db.execute('INSERT INTO codes VALUES(?,?,?)',(digest(code),'pc',time.time()+120))
    registration=make_registration('xp@example.test',code,'pc',['http://127.0.0.1:1'],service.server_id())
    try:
        process=subprocess.run([str(root/'.build'/test_binary),'http://127.0.0.1:'+str(server.server_port),service.server_id(),pc['token'],pc['id'],str(profile),printer,str(document),registration],capture_output=True,timeout=45)
        if process.returncode:raise RuntimeError(process.stderr.decode(errors='replace'))
        print(process.stdout.decode(errors='replace').strip())
        with service.db() as db:
            assert db.execute('SELECT count(*) FROM codes WHERE code=?',(digest(code),)).fetchone()[0]==1
            jobs=db.execute('SELECT * FROM jobs').fetchall();assert len(jobs)==1 and jobs[0]['status']=='queued'
            assert db.execute('SELECT count(*) FROM printers WHERE pc=?',(pc['id'],)).fetchone()[0]==1
        assert not (profile/'envio.json').exists()
        print('Probe preserved registration code; route identity, UTF-8, one queued PDF and encrypted profile: OK. No physical printing.')
    finally:
        server.shutdown();server.server_close();thread.join(3)
