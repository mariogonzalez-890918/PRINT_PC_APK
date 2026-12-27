"""Fetch unmodified official native components. Never installs or executes them."""
import hashlib,json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
meta=json.loads((ROOT/'tools/native-components.json').read_text('utf-8'))
folder=ROOT/'.build/native';folder.mkdir(exist_ok=True)
for arch in ('x64','x86','android'):
    item=meta[arch];target=folder/arch/('RustDesk.apk' if arch=='android' else 'RustDesk.exe');target.parent.mkdir(exist_ok=True)
    if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest()!=item['sha256']:
        url='https://github.com/rustdesk/rustdesk/releases/download/'+meta['version']+'/'+item['name']
        with urllib.request.urlopen(url,timeout=240) as response:data=response.read(100*1024*1024)
        if hashlib.sha256(data).hexdigest()!=item['sha256']:raise ValueError('Componente nativo no verificado: '+arch)
        target.write_bytes(data)
    print('RustDesk '+meta['version']+' '+arch+': SHA256 verificado.',flush=True)
notices=ROOT/'vendor/rustdesk';notices.mkdir(exist_ok=True)
url='https://raw.githubusercontent.com/rustdesk/rustdesk/1.5.5/LICENCE'
with urllib.request.urlopen(url,timeout=30) as response:license=response.read()
if b'GNU AFFERO GENERAL PUBLIC LICENSE' not in license:raise ValueError('Falta licencia del componente nativo.')
(notices/'LICENSE.txt').write_bytes(license)
(notices/'SOURCE.txt').write_text('RustDesk 1.5.5, unmodified official binaries.\nLicense: GNU AGPL v3.\nCorresponding source and build instructions: https://github.com/rustdesk/rustdesk/tree/1.5.5\nObtain with git clone --recurse-submodules --branch 1.5.5 https://github.com/rustdesk/rustdesk.git\nRelease binaries: https://github.com/rustdesk/rustdesk/releases/tag/1.5.5\nPinned SHA256: tools/native-components.json\nPRINTER-TAB is a separate controller using the documented CLI and URI interface.\n','utf-8')
