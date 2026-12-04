"""Download pinned build tools and the XP PDF engine into the local build cache."""
from pathlib import Path,PurePosixPath
import concurrent.futures
import hashlib
import io
import json
import subprocess
import urllib.request
import zipfile
ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.build/xp-tools'
URLS={
 'tinycc.zip':'https://download.savannah.gnu.org/releases/tinycc/tcc-0.9.27-win32-bin.zip',
 'sumatra.zip':'https://www.sumatrapdfreader.org/dl/rel/3.1.2/SumatraPDF-3.1.2.zip',
 '7zr.exe':'https://www.7-zip.org/a/7zr.exe',
 'nsis.7z':'https://github.com/electron-userland/electron-builder-binaries/releases/download/nsis-3.0.4.1/nsis-3.0.4.1.7z'}

def fetch(item):
 name,url=item
 request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.sumatrapdfreader.org/'})
 with urllib.request.urlopen(request,timeout=60) as response:data=response.read()
 return name,url,data

def extract(data,folder):
 folder.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(io.BytesIO(data)) as archive:
  for item in archive.infolist():
   part=PurePosixPath(item.filename)
   if part.is_absolute() or '..' in part.parts or ':' in item.filename or ((item.external_attr>>16)&0o170000)==0o120000:raise RuntimeError('Unsafe archive entry')
  archive.extractall(folder)

def main():
 CACHE.mkdir(parents=True,exist_ok=True)
 manifest_path=ROOT/'tools/xp-components.json'
 expected=json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(fetch,URLS.items()))
 manifest={}
 for name,url,data in results:
  sha=hashlib.sha256(data).hexdigest()
  if name in expected and expected[name]['sha256']!=sha:raise RuntimeError('Hash mismatch: '+name)
  manifest[name]={'url':url,'sha256':sha}
  if name=='tinycc.zip':extract(data,CACHE)
  elif name=='sumatra.zip':extract(data,CACHE/'sumatra')
  else:(CACHE/name).write_bytes(data)
 subprocess.run([str(CACHE/'7zr.exe'),'x',str(CACHE/'nsis.7z'),'-o'+str(CACHE/'nsis-electron'),'-y'],check=True,stdout=subprocess.DEVNULL)
 manifest_path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
 print('XP build components verified and prepared.')

if __name__=='__main__':main()
