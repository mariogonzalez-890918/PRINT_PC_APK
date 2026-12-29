"""Included TightVNC lifecycle; no execution on import. Credentials use stdin."""
import ctypes,hashlib,json,os,socket,struct,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def component(name='tvnviewer.exe'):
    meta=json.loads((ROOT/'vnc/components.json').read_text('utf-8'));arch='x64' if struct.calcsize('P')==8 else 'x86'
    path=ROOT/'vnc'/name
    if path.is_symlink() or path.parent.is_junction() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=meta[arch]['files'][name]:raise ValueError('Componente VNC no verificado. Instala el paquete completo actualizado.')
    return path

def helper(action,password,**data):
    try:
        result=subprocess.run([str(ROOT/'PRINTER-TAB.exe'),'--vnc-'+action],input=json.dumps(dict(data,password=password)).encode(),capture_output=True,timeout=70,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode:raise ValueError()
        return result.stdout
    except Exception:raise ValueError('Windows no pudo configurar VNC. Se conserva cualquier servidor VNC externo; revisa permisos y vuelve a intentar.') from None

def installed():
    for variable in ('ProgramW6432','ProgramFiles','ProgramFiles(x86)'):
        if os.environ.get(variable):
            path=Path(os.environ[variable])/'TightVNC/tvnserver.exe'
            if path.is_file() and not path.is_symlink() and not path.parent.is_junction():return path
    raise ValueError('No hay servidor TightVNC instalado.')

def configure_machine(password):
    from native_client import command,local_addresses
    import ipaddress
    if os.name!='nt' or not ctypes.windll.shell32.IsUserAnAdmin():raise ValueError('Windows necesita autorización de administrador para preparar VNC una vez.')
    msi=component('TightVNC.msi');component()
    try:installed();has_tight=True
    except ValueError:has_tight=False
    if not has_tight:
        try:
            with socket.create_connection(('127.0.0.1',5900),timeout=.3):occupied=True
        except OSError:occupied=False
        if occupied:raise ValueError('Ya existe un servicio en el puerto VNC 5900. Vincúlalo desde Opciones avanzadas; no se instaló otro servidor encima.')
    helper('configure',password) # fail closed: authentication set, listener disabled
    system=Path(os.environ['SystemRoot'])/'System32'
    outcome=subprocess.run([str(system/'msiexec.exe'),'/i',str(msi),'/qn','/norestart','ADDLOCAL=Server','SERVER_REGISTER_AS_SERVICE=1','SERVER_ADD_FIREWALL_EXCEPTION=0','VIEWER_ADD_FIREWALL_EXCEPTION=0','SET_ACCEPTRFBCONNECTIONS=1','VALUE_OF_ACCEPTRFBCONNECTIONS=0','SET_ACCEPTHTTPCONNECTIONS=1','VALUE_OF_ACCEPTHTTPCONNECTIONS=0'],capture_output=True,timeout=120,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if outcome.returncode not in (0,3010):raise ValueError('Windows Installer no completó VNC. Código '+str(outcome.returncode))
    exe=installed();ips=local_addresses();scopes=['LocalSubnet','10.0.0.0/8','26.0.0.0/8']
    scopes.extend(str(ipaddress.ip_network(ip+'/24',strict=False)) for ip in ips)
    try:command(str(system/'netsh.exe'),['advfirewall','firewall','delete','rule','name=PRINTER-TAB VNC LAN VPN'])
    except ValueError:pass
    command(ROOT/'PRINTER-TAB.exe',['--vnc-firewall',str(exe),','.join(dict.fromkeys(scopes))])
    helper('enable',password)
    deadline=time.monotonic()+10
    while time.monotonic()<deadline:
        try:
            with socket.create_connection(('127.0.0.1',5900),timeout=.3):return ips
        except OSError:time.sleep(.2)
    raise ValueError('VNC no confirmó el puerto 5900. No se marcó el equipo como preparado.')

def launch(value):
    component();ip=value['target'].rsplit(':',1)[0];password=value['password']
    # The temporary vendor-format file is user-only and is removed at viewer exit.
    # Never expose the destination credential in arguments, URLs, or logs.
    process=subprocess.Popen([str(ROOT/'PRINTER-TAB.exe'),'--vnc-viewer'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),close_fds=True)
    try:process.stdin.write(json.dumps({'host':ip,'port':value['port'],'password':password}).encode()+b'\n');process.stdin.close()
    except Exception:process.kill();raise ValueError('No se pudo abrir el visor VNC.') from None
    return {'ok':True,'message':'Se abrió el visor VNC incluido. Para archivos entre PCs usa el botón de archivos de su barra.'}
