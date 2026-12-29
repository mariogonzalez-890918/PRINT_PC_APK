"""Validate the exact staged Windows runtime, without running any GUI/service."""
import argparse,json,pathlib,subprocess,sys
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'pc'))
from version import VERSION

def verify(package,architecture,version=VERSION):
    package=pathlib.Path(package).resolve()
    result=subprocess.run([str(package/'runtime/python.exe'),'-X','utf8',str(package/'pc/install_check.py'),'--version',version],capture_output=True,text=True,encoding='utf-8',timeout=30)
    if result.returncode:raise ValueError('Falló la comprobación del paquete '+package.name+': '+result.stdout+result.stderr)
    data=json.loads(result.stdout)
    if data['bits']!=({'x64':64,'x86':32}[architecture]):raise ValueError('Arquitectura del runtime incorrecta.')
    print('Paquete verificado: '+package.name+' '+version+' '+architecture)
    return data
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('package');p.add_argument('--architecture',choices=['x64','x86'],required=True);a=p.parse_args();verify(a.package,a.architecture)
