"""Only synthetic program files; never installs, launches the panel, or reads real data."""
from pathlib import Path
import subprocess
import tempfile
import sys

root=Path(__file__).resolve().parents[1];helper=root/('.build/package-x86/RecoveryApply.exe' if '--x86' in sys.argv else '.build/package/RecoveryApply.exe')
def call(*args,ok=True):
    r=subprocess.run([str(helper),*map(str,args)],capture_output=True,timeout=30)
    output=r.stdout.decode('utf-8');error=r.stderr.decode('utf-8')
    assert (r.returncode==0)==ok,(r.returncode,output,error)
    return output
with tempfile.TemporaryDirectory(prefix='printer-tab-recovery-test-') as folder:
    base=Path(folder);app=base/'Pastelería'/'PRINTER-TAB';(app/'pc').mkdir(parents=True)
    data=base/'JADPrint';data.mkdir();(data/'hub.sqlite3').write_bytes(b'unchanged account inventory')
    (app/'PRINTER-TAB.exe').write_bytes(b'synthetic old executable, never executed');(app/'pc/version.py').write_text("VERSION='0.9.3'",encoding='utf-8')
    call('--snapshot',app,'0.9.4');assert call('--check',app)=='0.9.3'
    call('--snapshot',app,'0.9.2',ok=False);assert call('--check',app)=='0.9.3'
    (app/'PRINTER-TAB.exe').write_bytes(b'new program');(app/'pc/version.py').write_text("VERSION='0.9.4'",encoding='utf-8')
    with (app/'PRINTER-TAB.exe').open('rb') as locked:
        call('--restore-only',app,ok=False)
    assert (app/'PRINTER-TAB.exe').read_bytes()==b'new program'
    call('--restore-only',app);assert (app/'PRINTER-TAB.exe').read_bytes()==b'synthetic old executable, never executed'
    assert call('--version',app)=='0.9.3';assert (data/'hub.sqlite3').read_bytes()==b'unchanged account inventory'
    store=app.parent/'PRINTER-TAB-rollback';stage=store/(store/'latest.txt').read_text().strip();(stage/'PRINTER-TAB.exe').write_bytes(b'corrupt backup');(app/'PRINTER-TAB.exe').write_bytes(b'current untouched')
    call('--restore-only',app,ok=False);assert (app/'PRINTER-TAB.exe').read_bytes()==b'current untouched'
print('Recovery OK: actual version, anti-downgrade, snapshot, restore, Unicode path, checksum rejection and untouched account/inventory. No installation or panel launch.')
