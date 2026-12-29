"""Pinned VNC build dependencies. Download/extract only; never install or launch."""
import hashlib,json,urllib.request,zipfile,io,ctypes as C,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];cache=ROOT/'.build/vnc';cache.mkdir(exist_ok=True)
meta=json.loads((ROOT/'tools/vnc-components.json').read_text('utf-8'))
def fetch(url,path,digest):
 if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
  with urllib.request.urlopen(url,timeout=120) as r:data=r.read(80*1024*1024)
  if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Dependencia VNC no verificada: '+path.name)
  path.write_bytes(data)
for arch in ('x64','x86'):
 entry=meta[arch];msi=cache/('tightvnc-'+arch+'.msi');fetch(entry['url'],msi,entry['files']['TightVNC.msi'])
 out=cache/arch;out.mkdir(exist_ok=True)
 if not (out/'tvnviewer.exe').exists():
  api=C.WinDLL('msi');U=C.c_uint;api.MsiOpenDatabaseW.argtypes=[C.c_wchar_p,C.c_wchar_p,C.POINTER(U)];api.MsiDatabaseOpenViewW.argtypes=[U,C.c_wchar_p,C.POINTER(U)];api.MsiViewFetch.argtypes=[U,C.POINTER(U)];api.MsiRecordReadStream.argtypes=[U,U,C.c_void_p,C.POINTER(U)];api.MsiRecordGetStringW.argtypes=[U,U,C.c_wchar_p,C.POINTER(U)]
  def query(db,sql):
   view=U();assert not api.MsiDatabaseOpenViewW(db,sql,C.byref(view));assert not api.MsiViewExecute(view,0);row=U()
   while not api.MsiViewFetch(view,C.byref(row)):
    yield row.value;api.MsiCloseHandle(row)
   api.MsiCloseHandle(view)
  def text(row,field):
   value=C.create_unicode_buffer(1000);size=U(1000);assert not api.MsiRecordGetStringW(row,field,value,C.byref(size));return value.value
  db=U();assert not api.MsiOpenDatabaseW(str(msi),None,C.byref(db))
  files={text(r,1):text(r,2).split('|')[-1] for r in query(db,'SELECT `File`,`FileName` FROM `File`')}
  for r in query(db,'SELECT `Name`,`Data` FROM `_Streams`'):
   if not text(r,1).endswith('.cab'):continue
   data=bytearray()
   while True:
    chunk=C.create_string_buffer(65536);size=U(len(chunk));assert not api.MsiRecordReadStream(r,2,chunk,C.byref(size));data.extend(chunk.raw[:size.value])
    if not size.value:break
   cab=cache/(arch+'.cab');cab.write_bytes(data);subprocess.run([r'C:\Windows\System32\expand.exe','-F:*',str(cab),str(out)],check=True,capture_output=True)
   for f in list(out.iterdir()):
    if f.name in files:f.rename(out/files[f.name])
  api.MsiCloseHandle(db)
 if hashlib.sha256((out/'tvnviewer.exe').read_bytes()).hexdigest()!=entry['files']['tvnviewer.exe']:raise ValueError('Visor VNC no verificado.')
 print('TightVNC '+meta['version']+' '+arch+': verificado.',flush=True)
fetch(meta['android']['url'],cache/'droidvnc.apk',meta['android']['sha256'])
print('Componente Android VNC verificado.',flush=True)
