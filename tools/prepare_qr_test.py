"""Development-only decoder: verify rendered labels independently of the encoder."""
import base64
import hashlib
import io
import json
from pathlib import Path
import tarfile
import urllib.request
ROOT=Path(__file__).resolve().parents[1]
target=ROOT/'.build/qr-test/jsQR.js';manifest=ROOT/'tools/qr-test-components.json'
if target.exists() and manifest.exists() and hashlib.sha256(target.read_bytes()).hexdigest()==json.loads(manifest.read_text())['file_sha256']:
    print('Independent QR test decoder verified from cache.');raise SystemExit(0)
with urllib.request.urlopen('https://registry.npmjs.org/jsqr/1.4.0',timeout=30) as r:meta=json.load(r)
with urllib.request.urlopen(meta['dist']['tarball'],timeout=60) as r:data=r.read()
expected=meta['dist']['integrity'];actual='sha512-'+base64.b64encode(hashlib.sha512(data).digest()).decode()
if expected!=actual or manifest.exists() and json.loads(manifest.read_text())['integrity']!=actual:raise ValueError('Decoder integrity mismatch')
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:code=archive.extractfile('package/dist/jsQR.js').read()
target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(code)
manifest.write_text(json.dumps({'name':'jsqr','version':'1.4.0','url':meta['dist']['tarball'],'integrity':actual,'file_sha256':hashlib.sha256(code).hexdigest(),'scope':'development tests only; not shipped'},indent=2)+'\n',encoding='utf-8')
print('Independent QR decoder prepared; npm integrity verified.')
