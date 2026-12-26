"""Pin and verify pure-Python WebSocket wheels for both embedded runtimes."""
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile
ROOT=Path(__file__).resolve().parents[1];manifest=ROOT/'tools/remote-transport-components.json'
old={p['package']:p for p in json.loads(manifest.read_text())} if manifest.exists() else {}
items=[]
for package in ('simple-websocket','wsproto','h11'):
    previous=old.get(package);version=previous['version'] if previous else ''
    with urllib.request.urlopen('https://pypi.org/pypi/'+package+('/'+version if version else '')+'/json',timeout=30) as response:meta=json.load(response)
    wheel=next(w for w in meta['urls'] if w['filename'].endswith('py3-none-any.whl'))
    with urllib.request.urlopen(wheel['url'],timeout=60) as response:data=response.read()
    sha=hashlib.sha256(data).hexdigest()
    if sha!=wheel['digests']['sha256'] or previous and sha!=previous['sha256']:raise ValueError('Dependencia remota no verificada.')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            path=Path(name)
            if path.is_absolute() or '..' in path.parts:raise ValueError('Ruta de wheel no permitida.')
            if name.endswith('/'):continue
            for runtime in ('python','python-x86'):
                target=ROOT/'.build'/runtime/'Lib/site-packages'/path
                target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.read(name))
    items.append({'package':package,'version':meta['info']['version'],'url':wheel['url'],'sha256':sha})
manifest.write_text(json.dumps(items,indent=2)+'\n',encoding='utf-8')
print('WebSocket: '+', '.join(p['package']+' '+p['version'] for p in items)+'; hashes verificados.')
