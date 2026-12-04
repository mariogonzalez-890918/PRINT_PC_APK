"""Prepare the Windows 7 PDF engine; the native build uses the shared XP toolchain."""
from pathlib import Path
import hashlib
import io
import json
import struct
import urllib.request
import zipfile
ROOT=Path(__file__).resolve().parents[1]
URL='https://www.sumatrapdfreader.org/dl/rel/3.6.1/SumatraPDF-3.6.1.zip'
folder=ROOT/'.build/xp-tools/win7-engine'
manifest=ROOT/'tools/windows7-components.json'
request=urllib.request.Request(URL,headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.sumatrapdfreader.org/'})
with urllib.request.urlopen(request,timeout=60) as response:data=response.read()
sha=hashlib.sha256(data).hexdigest()
if manifest.exists() and json.loads(manifest.read_text())['sha256']!=sha:raise RuntimeError('PDF engine hash mismatch')
with zipfile.ZipFile(io.BytesIO(data)) as archive:
    names=[n for n in archive.namelist() if n.lower().endswith('.exe')]
    if len(names)!=1:raise RuntimeError('Unexpected PDF engine archive')
    exe=archive.read(names[0])
    pe=struct.unpack_from('<I',exe,0x3c)[0]
    if struct.unpack_from('<H',exe,pe+4)[0]!=0x14c:raise RuntimeError('PDF engine must be x86')
    if struct.unpack_from('<HH',exe,pe+24+48)>(6,1):raise RuntimeError('PDF engine PE minimum exceeds Windows 7')
folder.mkdir(parents=True,exist_ok=True);(folder/'SumatraPDF.exe').write_bytes(exe)
manifest.write_text(json.dumps({'url':URL,'sha256':sha,'exe_sha256':hashlib.sha256(exe).hexdigest()},indent=2)+'\n',encoding='utf-8')
print('Windows 7 PDF engine prepared and verified.')
