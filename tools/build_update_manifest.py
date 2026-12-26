"""Generate the direct official catalog consumed by the existing updater."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'pc'))
from version import VERSION
from managed_updates import REPO,package

def build():
    assets=[]
    for suffix in ('','-x86'):
        name='PRINTER-TAB-Instalador-'+VERSION+suffix+'.exe';path=ROOT/'dist'/name
        assets.append({'name':name,'state':'uploaded','size':path.stat().st_size,'digest':'sha256:'+hashlib.sha256(path.read_bytes()).hexdigest(),'browser_download_url':'https://github.com/'+REPO+'/releases/download/v'+VERSION+'/'+name})
    for arch in ('x64','x86'):package(assets,VERSION,arch)
    result={'repository':REPO,'tag_name':'v'+VERSION,'draft':False,'prerelease':False,'assets':assets}
    path=ROOT/'dist'/('update-manifest-'+VERSION+'.json');path.write_text(json.dumps(result,indent=2)+'\n','utf-8')
    print('Catálogo directo preparado: '+path.name)

if __name__=='__main__':build()
