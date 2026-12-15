"""Owner-authorized recovery of existing Services accounts through the private bridge."""
import hmac
import json
import urllib.error
import urllib.parse
import urllib.request
from service_bridge import key,NoRedirect

def route(handler,method):
    user=handler.principal;service=handler.service
    if user['role']!='administrador':raise PermissionError('Solo el Superadministrador de PRINTER-TAB puede recuperar el acceso de Servicios.')
    from unified_services import manager
    ctl=manager(service)
    if not ctl.status()['configured'] or not ctl.status()['running']:raise ValueError('Primero inicia Servicios con la migración registrada. No vuelvas a migrar para recuperar una cuenta.')
    payload=None
    if method=='POST':
        body=handler.body_json()
        if body.get('confirm') is not True:raise ValueError('Confirma la recuperación de acceso.')
        if not handler.server.auth_allowed(handler.client_address[0]):raise PermissionError('Demasiados intentos de verificación. Espera un minuto.')
        password=body.get('printerPassword')
        if not isinstance(password,str) or not 4<=len(password)<=200:raise ValueError('Escribe tu contraseña actual de PRINTER-TAB para autorizar.')
        from hub import password_hash
        with service.db() as db:owner=db.execute('SELECT * FROM owner WHERE email=?',(user['email'],)).fetchone()
        if not owner or not hmac.compare_digest(password_hash(password,owner['salt']),owner['password']):
            handler.server.auth_failure(handler.client_address[0]);raise PermissionError('La contraseña actual de PRINTER-TAB no coincide. La cuenta de Servicios no se modificó.')
        if body.get('action') not in ('unlock','reset'):raise ValueError('Selecciona desbloquear o establecer una contraseña nueva.')
        payload=dict(serverId=service.server_id(),email=body.get('email',''),actor=user['email'],clientIp=handler.client_address[0],action=body['action'],confirm=True)
        if body['action']=='reset':
            value=body.get('password')
            if not isinstance(value,str) or not 4<=len(value)<=256:raise ValueError('La contraseña nueva de Servicios debe tener entre 4 y 256 caracteres.')
            payload['password']=value
    secret=key(service)
    if not secret:raise ValueError('No se encontró la vinculación interna de Servicios. Revisa su estado.')
    url='http://127.0.0.1:'+str(ctl.port)+'/api/printer-tab/bridge/access'
    if method=='GET':url+='?'+urllib.parse.urlencode({'serverId':service.server_id()})
    request=urllib.request.Request(url,data=None if payload is None else json.dumps(payload).encode(),method=method,headers={'Authorization':'Bearer '+secret,'Content-Type':'application/json'})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(request,timeout=20) as response:data=response.read(128*1024)
    except urllib.error.HTTPError as error:
        try:message=json.loads(error.read(32768)).get('error','No se pudo recuperar el acceso de Servicios.')
        except ValueError:message='No se pudo recuperar el acceso de Servicios.'
        finally:error.close()
        raise ValueError(message) from None
    except (urllib.error.URLError,OSError):raise ValueError('Servicios no responde. Pulsa Iniciar Servicios y actualiza el estado.') from None
    answer=json.loads(data);answer['printerOwner']=user['email'];handler.respond(answer)
