"""Validate staged modern packages without installing or starting the desktop panel."""
from pathlib import Path
import hashlib
import json
import struct
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
def machine(path):
    raw=path.read_bytes();offset=struct.unpack_from('<I',raw,0x3c)[0]
    assert raw[offset:offset+4]==b'PE\0\0'
    return struct.unpack_from('<H',raw,offset+4)[0]
if len(sys.argv)>1 and sys.argv[1]=='--runtime':
    from hub import Service
    from ti_import import template
    from ti_technical import FIELDS
    from version import VERSION
    import openpyxl,qrcode
    with tempfile.TemporaryDirectory() as folder:
        service=Service(Path(folder)/'hub');service.create_owner('test@example.test','1234')
        assert len(service.ti.catalogs()['technical_fields'])==len(FIELDS)
        assert len(template(service.ti))>1000
        pc=service.register_pc('Synthetic',[]);service.save_inventory(pc['id'],{'platform':'Windows','schema_version':3,'summary':{'os':'Windows fixture'},'components':[],'peripherals':[{'kind':'Mouse','name':'Synthetic mouse','hardware_id':'HID/fixture'}]})
        assert service.ti.listing({})['total']==1
        from peripheral_review import listing,decide
        pending=listing(service.ti)['items'];assert len(pending)==1
        decide(service.ti,{'decision':'approved','items':pending},'test@example.test')
        assert service.ti.listing({})['total']==2
        from quick_assignment import assign
        from managed_updates import fleet
        assert fleet(service)['version']==VERSION=='0.9.5'
    print('Packaged runtime inventory, template, peripherals, roles and updates: OK');sys.exit(0)
for package,arch in [('package',0x8664),('package-x86',0x14c)]:
    folder=ROOT/'.build'/package
    for source in (ROOT/'pc').iterdir():
        if source.suffix in ('.py','.js','.html','.css','.svg','.png','.ico'):assert source.read_bytes()==(folder/'pc'/source.name).read_bytes(),source.name
    for name in ['PRINTER-TAB.exe','UpdateApply.exe','RecoveryApply.exe','runtime/python.exe']:assert machine(folder/name)==arch,name
    probe=folder/'pc'/'_release_probe.py'
    try:
        probe.write_bytes(Path(__file__).read_bytes())
        subprocess.run([str(folder/'runtime/python.exe'),str(probe),'--runtime'],check=True)
    finally:probe.unlink(missing_ok=True)
    helper=folder/'UpdateApply.exe';sample=ROOT/'pc/version.py';digest=hashlib.sha256(sample.read_bytes()).hexdigest()
    assert subprocess.run([str(helper),'--verify',str(sample),digest]).returncode==0
    assert subprocess.run([str(helper),'--verify',str(sample),'0'*64]).returncode==2
    print(package+': source equality, PE architecture and updater SHA256 rejection: OK')
for target,name in [('xp-package','PRINTER-TAB-XP.exe'),('windows7-package','PRINTER-TAB-Windows7.exe')]:assert machine(ROOT/'.build'/target/name)==0x14c
print('Native XP/Windows 7 x86 payloads: OK. No installation or physical printing performed.')
