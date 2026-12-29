"""Native provider lifecycle. Imported without starting/installing any program."""
import base64,ctypes,hashlib,ipaddress,json,os,secrets,socket,struct,subprocess,time
from pathlib import Path
from remote_vault import protect
from native_support import addresses

ROOT=Path(__file__).resolve().parent.parent
ENTROPY=b'PRINTER-TAB-native-operator-v1'
HOST_ENTROPY=b'PRINTER-TAB-native-host-v1'

def read_sealed(path,entropy):
    if not path.exists():return None
    try:return json.loads(protect(path.read_bytes(),entropy,True))
    except Exception:raise ValueError('Windows no pudo abrir la configuración protegida de soporte de este usuario.') from None

def write_sealed(path,value,entropy):
    path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_name(path.name+'.'+secrets.token_hex(8)+'.tmp')
    try:temp.write_bytes(protect(json.dumps(value).encode(),entropy));os.replace(temp,path)
    finally:temp.unlink(missing_ok=True)

def component():
    path=ROOT/'native/RustDesk.exe';manifest=ROOT/'native/components.json'
    if not path.is_file() or not manifest.is_file():raise ValueError('Instala el paquete completo 1.0.2 para incluir el componente nativo.')
    meta=json.loads(manifest.read_text('utf-8'));arch='x64' if struct.calcsize('P')==8 else 'x86'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=meta[arch]['sha256']:raise ValueError('El componente nativo no coincide con su versión oficial. Reinstala PRINTER-TAB.')
    return path

def local_addresses():
    found=[]
    for item in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET):
        ip=ipaddress.IPv4Address(item[4][0])
        if not (ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast) and str(ip) not in found:found.append(str(ip))
    return addresses(found[:8])

def command(exe,args,timeout=20):
    try:
        result=subprocess.run([str(exe),*args],capture_output=True,timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode:raise ValueError()
        return result.stdout.decode('utf-8',errors='replace').strip()
    except Exception:raise ValueError('El componente nativo no confirmó la configuración. Revisa su instalación y los permisos de administrador.') from None

def installed():
    for key in ('ProgramW6432','ProgramFiles','ProgramFiles(x86)'):
        base=os.environ.get(key)
        if base:
            path=Path(base)/'RustDesk/rustdesk.exe'
            if path.is_file() and not path.is_symlink() and not path.parent.is_junction():return path
    raise ValueError('RustDesk no quedó instalado. Revisa los permisos y vuelve a preparar este equipo.')

def wait_listener():
    deadline=time.monotonic()+10
    while time.monotonic()<deadline:
        try:
            with socket.create_connection(('127.0.0.1',21118),timeout=.3):return
        except OSError:time.sleep(.2)
    raise ValueError('El componente no abrió el puerto 21118. Revisa su servicio y vuelve a preparar esta PC; no se marcó como preparada en la consola.')

def configure_machine(password,provider='rustdesk'):
    if provider=='vnc':
        from vnc_client import configure_machine as configure_vnc
        return configure_vnc(password)
    if os.name!='nt' or not ctypes.windll.shell32.IsUserAnAdmin():raise ValueError('Abre PRINTER-TAB como administrador una vez para preparar el componente de esta PC.')
    exe=component();command(exe,['--silent-install'],90);exe=installed()
    # Dedicated direct-LAN/VPN configuration; no public rendezvous/login dependency.
    command(exe,['--option','direct-server','N'])
    options={'custom-rendezvous-server':'127.0.0.1:21116','relay-server':'127.0.0.1:21117','approve-mode':'password','verification-method':'use-permanent-password','enable-privacy-mode':'N','enable-block-input':'N','allow-remote-config-modification':'N','enable-terminal':'N','enable-remote-restart':'Y','direct-access-port':'21118'}
    command(exe,['--password',password])
    for key,value in options.items():command(exe,['--option',key,value])
    ips=local_addresses()
    # Only local subnets and the VPN ranges in this installation; never an Any-IP rule.
    scopes=['LocalSubnet','10.0.0.0/8','26.0.0.0/8']
    scopes.extend(str(ipaddress.ip_network(ip+'/24',strict=False)) for ip in ips)
    rule='PRINTER-TAB Soporte nativo LAN VPN'
    # Replace only this product's rule, never an existing Windows/user rule.
    try:command('netsh.exe',['advfirewall','firewall','delete','rule','name='+rule])
    except ValueError:pass
    command(ROOT/'PRINTER-TAB.exe',['--native-firewall',str(exe),','.join(dict.fromkeys(scopes))])
    command(exe,['--option','direct-server','Y']);wait_listener()
    return ips

def prepare(home,provider='vnc'):
    from agent import api
    config_path=home/'agent/agent.json'
    if not config_path.exists():raise ValueError('Primero vincula esta PC a PRINTER-TAB.')
    config=json.loads(config_path.read_text('utf-8'))
    # Validate registration before installing or changing local remote-access settings.
    api(config,'client/printers',timeout=5)
    state_path=home/'agent/native-host.bin';state=read_sealed(state_path,HOST_ENTROPY)
    if state and state.get('device')!=config.get('id'):raise ValueError('El soporte pertenece a otra vinculación. Desactívalo antes de registrar esta PC otra vez.')
    password=state['password'] if state else secrets.token_urlsafe(27)
    ips=local_addresses()
    state={'device':config['id'],'password':password,'addresses':ips,'version':'1.5.5','ready':False}
    write_sealed(state_path,state,HOST_ENTROPY)
    ips=configure_machine(password,provider);state['addresses']=ips;state['provider']=provider;state['version']='2.8.91' if provider=='vnc' else '1.5.5'
    state['ready']=True;write_sealed(state_path,state,HOST_ENTROPY)
    api(config,'client/native-register',state,timeout=8)
    (home/'agent/native-auto-disabled.json').unlink(missing_ok=True)
    return {'ok':True,'message':'Soporte nativo preparado y registrado. Conexión directa LAN/VPN; conserva el indicador del componente.','addresses':ips}

def disable(home):
    from agent import atomic_json
    (home/'agent').mkdir(parents=True,exist_ok=True)
    config_path=home/'agent/agent.json'
    config=json.loads(config_path.read_text('utf-8')) if config_path.exists() else {}
    atomic_json(home/'agent/native-auto-disabled.json',{'device':config.get('id'),'disabled':True})
    host=read_sealed(home/'agent/native-host.bin',HOST_ENTROPY)
    if host and host.get('provider')=='realvnc':
        if config:
            from agent import api
            api(config,'client/native-auto-status',{'state':'disabled'},timeout=4)
        return {'ok':True,'message':'RealVNC retirado del acceso desde PRINTER-TAB. Su servicio y sus sesiones se administran en RealVNC; no se modificó su configuración.'}
    if host and host.get('provider')=='vnc':
        from vnc_client import helper
        helper('disable',host['password'])
    else:
        exe=installed();command(exe,['--option','direct-server','N'])
    command('netsh.exe',['advfirewall','firewall','delete','rule','name=PRINTER-TAB Soporte nativo LAN VPN'])
    command('netsh.exe',['advfirewall','firewall','delete','rule','name=PRINTER-TAB VNC LAN VPN'])
    (home/'agent/native-host.bin').unlink(missing_ok=True)
    if config:
        try:
            from agent import api
            api(config,'client/native-auto-status',{'state':'disabled'},timeout=4)
        except Exception:pass
    return {'ok':True,'message':'Acceso directo nativo desactivado en esta PC. Retira también su registro en la consola si vas a asignarla otra vez.'}

def reachable(ips,port=21118):
    from concurrent.futures import ThreadPoolExecutor,as_completed
    candidates=addresses(ips)
    def probe(ip):
        try:
            with socket.create_connection((ip,port),timeout=.7):return ip+':'+str(port)
        except OSError:return None
    # Probe all registered LAN/VPN routes together, rather than accumulating
    # a separate timeout for each unavailable adapter. No credentials sent here.
    with ThreadPoolExecutor(max_workers=len(candidates)) as pool:
        for result in as_completed([pool.submit(probe,ip) for ip in candidates]):
            target=result.result()
            if target:return target
    raise ValueError('No se puede llegar al componente nativo. Verifica que ambos equipos compartan LAN o VPN y que esté preparado el puerto 21118.')


def adopt_realvnc(home,config=None):
    from agent import api
    from realvnc_client import inspect
    if not inspect()['detected']:raise ValueError('No se detectó RealVNC Server en esta PC.')
    path=home/'agent/agent.json'
    if config is None:
        if not path.exists():raise ValueError('Vincula primero esta PC.')
        config=json.loads(path.read_text('utf-8'))
    status=api(config,'client/native-status',timeout=6)
    if not status.get('supports_realvnc'):raise ValueError('Actualiza primero el servidor a 1.1.2 para registrar RealVNC sin contraseña.')
    if config.get('server_id') and status['server_id']!=config['server_id']:raise ValueError('El servidor cambió.')
    state={'device':config['id'],'server_id':status['server_id'],'provider':'realvnc','version':'RealVNC existente','addresses':local_addresses(),'ready':True,'external':True}
    api(config,'client/native-register',state,timeout=8)
    current=read_sealed(home/'agent/native-host.bin',HOST_ENTROPY)
    if current and current.get('provider')!='realvnc' and not (home/'agent/native-host-before-realvnc.bin').exists():write_sealed(home/'agent/native-host-before-realvnc.bin',current,HOST_ENTROPY)
    write_sealed(home/'agent/native-host.bin',state,HOST_ENTROPY)
    (home/'agent/native-auto-disabled.json').unlink(missing_ok=True)
    return {'state':'ready','ok':True,'message':'RealVNC existente vinculado. No se creó ni se pidió una contraseña VNC; el acceso se resuelve en tu visor habitual.'}


def bridge(home,data):
    from agent import api
    from network_config import normalize_url
    from transport import verify
    op=data.get('action');cache=home/'native-operator.bin'
    if op=='inspect-vnc':
        from realvnc_client import inspect
        return inspect()
    if op=='adopt-realvnc':return adopt_realvnc(home)
    if op=='adopt-vnc':
        config_path=home/'agent/agent.json'
        if not config_path.exists():raise ValueError('Vincula primero esta PC.')
        config=json.loads(config_path.read_text('utf-8'));secret=data.get('password','')
        if not isinstance(secret,str) or not 4<=len(secret)<=8 or not secret.isascii() or any(ord(c)<33 for c in secret):raise ValueError('Escribe de 4 a 8 caracteres de tu contraseña VNC existente.')
        status=api(config,'client/native-status',timeout=6)
        if not status.get('supports_vnc'):raise ValueError('Actualiza primero el servidor.')
        if config.get('server_id') and status['server_id']!=config['server_id']:raise ValueError('El servidor cambió.')
        ips=local_addresses();reachable(ips,5900)
        state={'device':config['id'],'server_id':status['server_id'],'password':secret,'addresses':ips,'provider':'vnc','version':'VNC existente','ready':True,'external':True}
        api(config,'client/native-register',state,timeout=8);write_sealed(home/'agent/native-host.bin',state,HOST_ENTROPY)
        (home/'agent/native-auto-disabled.json').unlink(missing_ok=True)
        return {'ok':True,'message':'Servidor VNC existente registrado. No se cambió su configuración; la contraseña se comprobará al conectar.'}
    if op=='prepare':return prepare(home)
    if op=='disable':return disable(home)
    if op=='forget':
        config=read_sealed(cache,ENTROPY)
        try:
            if config:api(config,'remote/native-logout',{},timeout=5)
        finally:cache.unlink(missing_ok=True)
        return {'ok':True}
    if op=='login':
        cache.unlink(missing_ok=True)
        url=normalize_url(data.get('url',''));identity=verify(url,None,4)
        config={'url':url,'server_id':identity,'token':''}
        reply=api(config,'remote/native-login',{'email':data.get('email'),'password':data.get('password'),'remember':True},timeout=8);config['token']=reply['token']
        fleet=api(config,'admin/remote/native-fleet',timeout=8)
        config['email']=data.get('email','');write_sealed(cache,config,ENTROPY)
        return dict(fleet,email=config['email'],url=config['url'])
    config=read_sealed(cache,ENTROPY)
    if not config:raise ValueError('Inicia sesión con tu correo de TI y contraseña de SOPORTE REMOTO.')
    if data.get('server_id') and data['server_id']!=config.get('server_id'):raise ValueError('El enlace pertenece a otro servidor. Inicia sesión en la cuenta correcta.')
    if op=='list':return dict(api(config,'admin/remote/native-fleet',timeout=8),email=config.get('email',''),url=config['url'])
    if op=='remove':return api(config,'admin/remote/native-remove',{'device':data.get('device')},timeout=8)
    if op=='connect':
        value=api(config,'admin/remote/native-open',{'device':data.get('device'),'files':data.get('files') is True},timeout=8)
        target=reachable(value['addresses'],value.get('port',21118))
        if value.get('provider')=='realvnc':
            from realvnc_client import launch
            return launch(dict(value,target=target))
        if value.get('provider')=='vnc':
            from vnc_client import launch
            return launch(dict(value,target=target))
        exe=component()
        try:subprocess.Popen([str(exe),'--file-transfer' if value['files'] else '--connect',target,'--password',value['password']],cwd=exe.parent,close_fds=True)
        except Exception:raise ValueError('No se pudo abrir la ventana del componente nativo.') from None
        return {'ok':True,'message':'Se abrió el cliente nativo para '+value['name']+'. Revisa su ventana para confirmar la conexión.'}
    raise ValueError('Operación nativa no válida.')

def refresh(home,config,api):
    state=read_sealed(Path(home)/'native-host.bin',HOST_ENTROPY)
    if not state or state.get('ready') is not True:return
    if state.get('device')!=config.get('id'):return
    if state.get('server_id') and state['server_id']!=config.get('server_id'):return
    state['addresses']=local_addresses();api(config,'client/native-register',state,timeout=5)
