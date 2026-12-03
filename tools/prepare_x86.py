"""Prepare pinned official Windows x86 components without installing system packages."""
import concurrent.futures
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import struct
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.build'

def fetch(url):
    request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.sumatrapdfreader.org/'})
    with urllib.request.urlopen(request,timeout=60) as response:return response.read()

def wheel(project,version,tag):
    metadata=json.loads(fetch('https://pypi.org/pypi/'+project+'/'+version+'/json'))
    matches=[f for f in metadata['urls'] if f['filename'].endswith(tag+'.whl')]
    if len(matches)!=1:raise RuntimeError('Wheel ambiguo: '+project)
    entry=matches[0];data=fetch(entry['url'])
    if hashlib.sha256(data).hexdigest()!=entry['digests']['sha256']:raise RuntimeError('Hash de wheel incorrecto')
    return entry['url'],data

def extract(data,folder):
    folder.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for item in archive.infolist():
            path=PurePosixPath(item.filename)
            if path.is_absolute() or '..' in path.parts or ':' in item.filename or ((item.external_attr>>16)&0o170000)==0o120000:raise RuntimeError('Ruta de archivo no admitida')
        archive.extractall(folder)

def main():
    python_url='https://www.python.org/ftp/python/3.13.9/python-3.13.9-embeddable-win32.zip'
    sumatra_url='https://www.sumatrapdfreader.org/dl/rel/3.6.1/SumatraPDF-3.6.1.zip'
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        jobs=[pool.submit(lambda url=url:(url,fetch(url))) for url in (python_url,sumatra_url)]
        jobs += [pool.submit(wheel,*args) for args in [('pillow','12.0.0','cp313-cp313-win32'),('openpyxl','3.1.5','py2.py3-none-any'),('et-xmlfile','2.0.0','py3-none-any')]]
        results=[job.result() for job in jobs]
    runtime=CACHE/'python-x86';engine=CACHE/'sumatra-x86'
    extract(results[0][1],runtime);extract(results[1][1],engine)
    for _,data in results[2:]:extract(data,runtime/'Lib/site-packages')
    (runtime/'python313._pth').write_text('python313.zip\n.\nLib/site-packages\nimport site\n',encoding='ascii')
    (engine/'COPYING').write_bytes((CACHE/'sumatra/COPYING').read_bytes())
    sources=[{'url':url,'sha256':hashlib.sha256(data).hexdigest()} for url,data in results]
    (ROOT/'tools/x86-components.json').write_text(json.dumps(sources,indent=2)+'\n',encoding='utf-8')
    for path in list(runtime.rglob('*.exe'))+list(runtime.rglob('*.dll'))+list(runtime.rglob('*.pyd'))+list(engine.glob('*.exe')):
        data=path.read_bytes();pe=struct.unpack_from('<I',data,0x3c)[0]
        if struct.unpack_from('<H',data,pe+4)[0]!=0x14c:raise RuntimeError('No es x86: '+str(path))
    print('Python, Pillow y Sumatra x86 preparados; hashes y arquitectura verificados.')

if __name__=='__main__':main()
