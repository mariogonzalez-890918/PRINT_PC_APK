"""Read-only installed-package preflight. Never starts application services."""
import argparse,importlib,json,pathlib,sys,traceback

def check(root,version):
    root=pathlib.Path(root).resolve();runtime=root/'runtime';pc=root/'pc'
    config=runtime/'python313._pth'
    lines=[line.strip() for line in config.read_text('utf-8-sig').splitlines() if line.strip() and not line.lstrip().startswith('#')]
    if '..\\pc' not in lines or 'import site' not in lines:raise ValueError('La configuración de Python no incluye la carpeta pc y las dependencias.')
    if pc not in [pathlib.Path(p).resolve() for p in sys.path]:raise ValueError('Python no cargó la ruta de módulos de PRINTER-TAB.')
    for name in ('hub','agent','ti_qr','managed_updates','native_auto','vnc_client','native_support','panel_updates','realvnc_client','openpyxl','qrcode'):
        module=importlib.import_module(name);location=pathlib.Path(module.__file__).resolve()
        if not location.is_relative_to(root):raise ValueError('Dependencia ajena al paquete: '+name)
    actual=importlib.import_module('version').VERSION
    if actual!=version:raise ValueError('Versión del paquete incorrecta: '+actual)
    return {'ok':True,'version':actual,'bits':64 if sys.maxsize>2**32 else 32}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--log');parser.add_argument('--version',required=True);args=parser.parse_args()
    try:result=check(pathlib.Path(__file__).resolve().parents[1],args.version);text=json.dumps(result);code=0
    except Exception:text=traceback.format_exc();code=1
    if args.log:
        log=pathlib.Path(args.log);log.parent.mkdir(parents=True,exist_ok=True);log.write_text(text+'\n','utf-8')
    print(text);return code
if __name__=='__main__':sys.exit(main())
