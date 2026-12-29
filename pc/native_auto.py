"""Two-phase automatic setup. Elevation never receives account/device tokens."""
import json,math,os,re,secrets,time
from pathlib import Path
from remote_vault import protect
import native_client as native
import vnc_client as vnc
from version import VERSION

PURPOSE=b'PRINTER-TAB-native-install-job-v1:'

def paths(home):return home/'agent/native-auto-progress.json',home/'agent/native-host.bin'
def read_json(path):return json.loads(path.read_text('utf-8')) if path.exists() else {}
def record(home,**data):
    from agent import atomic_json
    path,_=paths(home);path.parent.mkdir(parents=True,exist_ok=True);atomic_json(path,dict(data,version=VERSION,updated=time.time()))
    if data.get('state') in ('awaiting_admin','installing','cancelled','error','ready','disabled'):
        try:
            from agent import api
            api(read_json(home/'agent/agent.json'),'client/native-auto-status',{'state':data['state']},timeout=3)
        except Exception:pass
    return data
def existing_provider():
    try:vnc.installed();return True
    except ValueError:return False

def cleanup(home,path):
    if not path:return
    value=Path(path)
    if value.name!='request.bin' or not re.fullmatch('[0-9a-f]{32}',value.parent.name) or value.parent.parent.absolute()!=(home/'agent/native-auto-jobs').absolute():return
    if any(p.is_symlink() or p.is_junction() for p in [value,*value.parents]):return
    value.unlink(missing_ok=True)
    try:value.parent.rmdir()
    except OSError:pass

def begin(home,sid,force=False):
    from agent import api
    path=home/'agent/agent.json'
    if not path.exists():return {'state':'unlinked','message':'El soporte se habilitará automáticamente al vincular esta PC.'}
    config=read_json(path);progress_path,state_path=paths(home)
    if read_json(home/'agent/native-auto-disabled.json').get('disabled'):return {'state':'disabled','message':'Se conserva el soporte desactivado por el usuario.'}
    state=native.read_sealed(state_path,native.HOST_ENTROPY)
    if state and state.get('device')!=config.get('id'):return {'state':'blocked','message':'La configuración nativa pertenece a otra vinculación; no se modificó.'}
    if not state or not state.get('ready'):
        from realvnc_client import inspect
        if inspect()['detected']:
            status=api(config,'client/native-status',timeout=6)
            if not status.get('supports_realvnc'):return {'state':'waiting_server','message':'Actualiza primero el servidor a 1.1.2 para vincular RealVNC sin pedir contraseña VNC.'}
            if status.get('registered'):return {'state':'previous','message':'Se conserva el registro anterior. Retíralo en la consola antes de cambiar el proveedor a RealVNC.'}
            return native.adopt_realvnc(home,config)
    if state and state.get('provider') not in ('vnc','realvnc'):
        if existing_provider():return {'state':'external','message':'Se conserva el servidor VNC existente. Puedes vincularlo desde Opciones avanzadas sin cambiar su configuración.'}
        status=api(config,'client/native-status',timeout=6)
        if not status.get('supports_vnc'):return {'state':'waiting_server','message':'Actualiza primero el servidor para habilitar VNC.'}
        if config.get('server_id') and status.get('server_id')!=config['server_id']:raise ValueError('Cambió el servidor de esta vinculación.')
        archive=home/'agent/native-host-rustdesk.bin'
        if not archive.exists():native.write_sealed(archive,state,native.HOST_ENTROPY)
        state=dict(state,ready=False,provider='vnc',version='2.8.91');native.write_sealed(state_path,state,native.HOST_ENTROPY)
    if state and state.get('ready') is True:
        if state.get('registration_pending'):
            status=api(config,'client/native-status',timeout=6)
            if state.get('server_id') and status.get('server_id')!=state['server_id']:raise ValueError('El servidor cambió; no se envió la credencial nativa a otra cuenta.')
            api(config,'client/native-register',state,timeout=8);state['registration_pending']=False;native.write_sealed(state_path,state,native.HOST_ENTROPY)
        return {'state':'ready','message':'Soporte nativo preparado. No requiere volver a instalar ni autorizar.'}
    progress=read_json(progress_path)
    if not force and progress.get('device')==config.get('id'):
        if progress.get('state') in ('awaiting_admin','installing') and time.time()-progress.get('updated',0)<600:return {'state':'busy','message':'El soporte automático se está preparando o espera autorización de Windows.'}
        if progress.get('version')==VERSION and progress.get('state') in ('cancelled','error'):return {'state':'pending','message':'El soporte requiere autorización de Windows. Puedes reintentar la configuración automática desde Soporte técnico.'}
    if not state and existing_provider():return {'state':'external','message':'Ya existe un servidor TightVNC de otra configuración. Se conserva sin cambiar sus accesos.'}
    try:status=api(config,'client/native-status',timeout=6)
    except Exception as error:
        if getattr(error,'status',0)==404:raise ValueError('Actualiza primero el servidor a 1.0.3 o posterior para la preparación automática.') from None
        raise
    if not status.get('supports_vnc'):return {'state':'waiting_server','message':'Actualiza primero el servidor para habilitar VNC.'}
    if not status.get('auto_setup'):raise ValueError('Actualiza primero el servidor para habilitar la preparación automática.')
    if not state and status.get('registered'):return {'state':'previous','message':'Se conserva el registro nativo anterior. No se reactiva una configuración retirada automáticamente.'}
    identity=status['server_id']
    if config.get('server_id') and config['server_id']!=identity:raise ValueError('El servidor no corresponde a la vinculación de esta PC.')
    if not isinstance(sid,str) or not re.fullmatch(r'S-1-[0-9-]{3,180}',sid):raise ValueError('Windows no informó un usuario válido para la preparación.')
    vnc.component();vnc.component('TightVNC.msi') # Verify before requesting elevation.
    password=state['password'] if state else secrets.token_urlsafe(27)
    if not re.fullmatch(r'[A-Za-z0-9_-]{24,80}',password):return {'state':'manual','message':'Se conserva la credencial nativa existente; requiere preparación administrada.'}
    ident=secrets.token_hex(16);folder=home/'agent/native-auto-jobs'/ident
    for parent in [folder,*folder.parents]:
        if parent.exists() and (parent.is_symlink() or parent.is_junction()):raise ValueError('Ruta enlazada no admitida para preparar soporte.')
    folder.mkdir(parents=True)
    acl=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32/icacls.exe'
    native.command(acl,[str(folder),'/inheritance:r','/grant:r','*'+sid+':(OI)(CI)F','*S-1-5-18:(OI)(CI)F','*S-1-5-32-544:(OI)(CI)F'])
    payload={'job':ident,'password':password,'device':config['id'],'server_id':identity,'expires':time.time()+600}
    request=folder/'request.bin';request.write_bytes(protect(json.dumps(payload).encode(),PURPOSE+ident.encode(),machine=True))
    native.write_sealed(state_path,{'device':config['id'],'password':password,'addresses':[],'ready':False,'version':'2.8.91','provider':'vnc','auto_created':not bool(state)},native.HOST_ENTROPY)
    record(home,state='awaiting_admin',job=str(request),device=config['id'])
    return {'state':'needs_setup','job':str(request),'message':'Configurando soporte nativo automáticamente. Windows puede solicitar autorización de administrador.'}

def job(path):
    path=Path(path)
    if not path.is_absolute() or path.name!='request.bin' or not re.fullmatch('[0-9a-f]{32}',path.parent.name) or path.parent.parent.name!='native-auto-jobs':raise ValueError('Solicitud de instalación nativa inválida.')
    for parent in [path,*path.parents]:
        if parent.is_symlink() or parent.is_junction():raise ValueError('Solicitud enlazada no admitida.')
    if not 1<=path.stat().st_size<=8192:raise ValueError('Solicitud de instalación fuera de límite.')
    value=json.loads(protect(path.read_bytes(),PURPOSE+path.parent.name.encode(),True))
    expires=value.get('expires');password=value.get('password')
    if value.get('job')!=path.parent.name or type(expires) not in (float,int) or not math.isfinite(expires) or not 0<expires-time.time()<=600 or not isinstance(password,str) or not re.fullmatch('[A-Za-z0-9_-]{24,80}',password):raise ValueError('La solicitud de instalación venció o no es válida.')
    return value

def privileged(path):
    value=job(path);native.configure_machine(value['password'],'vnc')
    return {'ok':True} # No credentials, paths or account data cross the elevated process.

def finish(home,path):
    from agent import api
    progress=read_json(paths(home)[0])
    if progress.get('job')!=str(path):raise ValueError('La instalación no pertenece a esta sesión de Windows.')
    value=job(path);config=read_json(home/'agent/agent.json')
    if config.get('id')!=value['device']:raise ValueError('Cambió la vinculación durante la preparación; no se registró en otra cuenta.')
    if config.get('server_id') and config['server_id']!=value['server_id']:raise ValueError('Cambió el servidor durante la preparación; no se registró en otra cuenta.')
    state={'device':config['id'],'server_id':value['server_id'],'password':value['password'],'addresses':native.local_addresses(),'version':'2.8.91','provider':'vnc','ready':True,'registration_pending':True}
    native.write_sealed(paths(home)[1],state,native.HOST_ENTROPY)
    status=api(config,'client/native-status',timeout=6)
    if status.get('server_id')!=value['server_id']:raise ValueError('Cambió el servidor; no se enviaron credenciales a otra cuenta.')
    api(config,'client/native-register',state,timeout=8)
    state['registration_pending']=False;native.write_sealed(paths(home)[1],state,native.HOST_ENTROPY)
    record(home,state='ready',device=config['id'])
    cleanup(home,path)
    return {'state':'ready','message':'Soporte remoto preparado y registrado automáticamente. Ya puedes conectar.'}

def failed(home,outcome):
    if outcome not in ('cancelled','error'):raise ValueError('Estado automático inválido.')
    previous=read_json(paths(home)[0]);record(home,state=outcome,device=previous.get('device'))
    cleanup(home,previous.get('job'))
    state=native.read_sealed(paths(home)[1],native.HOST_ENTROPY)
    if state and state.get('ready') and state.get('registration_pending'):return {'state':'waiting_server','message':'El componente ya está instalado. El registro se reintentará automáticamente cuando responda el servidor.'}
    if outcome=='cancelled' and state and state.get('auto_created') and not state.get('ready') and not existing_provider():paths(home)[1].unlink(missing_ok=True)
    return {'state':outcome,'message':'La preparación quedó pendiente de autorización de Windows.' if outcome=='cancelled' else 'No se completó la preparación automática. Revisa permisos y conexión al servidor; puedes reintentar desde Soporte técnico.'}

def run(home,data):
    action=data.get('action')
    if action=='begin':return begin(home,data.get('sid'),data.get('force') is True)
    if action=='finish':return finish(home,data.get('job'))
    if action=='failed':return failed(home,data.get('state'))
    if action=='progress':
        previous=read_json(paths(home)[0])
        if data.get('state')!='installing' or previous.get('state')!='awaiting_admin':raise ValueError('Estado automático fuera de secuencia.')
        return record(home,state='installing',job=previous['job'],device=previous.get('device'))
    raise ValueError('Acción automática no válida.')
