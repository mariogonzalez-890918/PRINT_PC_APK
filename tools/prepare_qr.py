"""Pinned pure Python QR dependency for both bundled Windows runtimes."""
from pathlib import Path
import hashlib
import io
import json
import urllib.request
import zipfile
ROOT=Path(__file__).resolve().parents[1]
with urllib.request.urlopen('https://pypi.org/pypi/qrcode/8.2/json',timeout=30) as r:metadata=json.load(r)
wheel=next(w for w in metadata['urls'] if w['filename'].endswith('py3-none-any.whl'))
with urllib.request.urlopen(wheel['url'],timeout=60) as r:data=r.read()
sha=hashlib.sha256(data).hexdigest()
manifest=ROOT/'tools/qr-components.json'
if sha!=wheel['digests']['sha256'] or manifest.exists() and json.loads(manifest.read_text())['sha256']!=sha:raise ValueError('QR wheel SHA256 mismatch')
with zipfile.ZipFile(io.BytesIO(data)) as archive:
    for runtime in ('python','python-x86'):
        root=ROOT/'.build'/runtime
        if not (root/'python.exe').exists():continue
        for name in archive.namelist():
            parts=Path(name).parts
            if '..' in parts or Path(name).is_absolute():raise ValueError('Unsafe wheel path')
            if name.endswith('/'):continue
            target=root/'Lib/site-packages'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.read(name))
manifest.write_text(json.dumps({'package':'qrcode','version':'8.2','url':wheel['url'],'sha256':sha},indent=2)+'\n',encoding='utf-8')
print('qrcode 8.2: hashes verified; prepared available x64/x86 runtimes.')
