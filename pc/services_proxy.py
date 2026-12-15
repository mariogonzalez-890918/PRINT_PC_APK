"""Same-origin streaming gateway. Upstream is always our supervised loopback process."""
import http.client
import urllib.parse

HOP={'connection','keep-alive','proxy-authenticate','proxy-authorization','te','trailer','transfer-encoding','upgrade','host','content-length','authorization','x-forwarded-for','x-forwarded-host','x-forwarded-proto'}

def proxy(handler,method):
    from unified_services import manager,public_urls
    if handler.path=='/servicios':
        handler.send_response(302);handler.send_header('Location','/servicios/');handler.send_header('Content-Length','0');handler.end_headers();return
    ctl=manager(handler.service)
    if not ctl.status()['configured']:handler.respond(b'<h1>Servicios pendiente de migrar</h1><p>Entra en Inventario &rarr; Servicios y migraci&oacute;n.</p>',503,'text/html');return
    if not ctl.status()['running']:
        handler.respond({'error':'Servicios está detenido. Superadministrador debe iniciarlo desde Inventario → Servicios.'},503);return
    path=handler.path[len('/servicios'):]
    if not path.startswith('/') or path.startswith('//') or urllib.parse.urlsplit(path).path.startswith('/api/printer-tab/bridge/'):
        raise PermissionError('Ruta interna no disponible desde el navegador.')
    if handler.headers.get('Transfer-Encoding'):raise ValueError('Se requiere Content-Length para enviar archivos.')
    length=int(handler.headers.get('Content-Length','0'))
    maxsize=20*1024**3 if urllib.parse.urlsplit(path).path=='/api/admin/restore' else 64*1024**2
    if not 0<=length<=maxsize:raise ValueError('El archivo excede el tamaño admitido.')
    host=handler.headers.get('Host','')
    # Restrict all proxy requests, including public static files, to this server's actual interfaces.
    if host not in {urllib.parse.urlsplit(u).netloc for u in public_urls(handler)}:raise PermissionError('Dirección de servidor no autorizada.')
    conn=http.client.HTTPConnection('127.0.0.1',ctl.port,timeout=180)
    started=False
    try:
        conn.putrequest(method,path,skip_host=True,skip_accept_encoding=True)
        for key,value in handler.headers.items():
            if key.lower() not in HOP:conn.putheader(key,value)
        conn.putheader('Host',host);conn.putheader('X-Forwarded-For',handler.client_address[0]);conn.putheader('X-Forwarded-Proto','http');conn.putheader('Content-Length',str(length));conn.endheaders()
        remaining=length
        while remaining:
            block=handler.rfile.read(min(65536,remaining))
            if not block:raise ValueError('Transferencia incompleta.')
            conn.send(block);remaining-=len(block)
        response=conn.getresponse();handler.send_response(response.status);started=True
        for key,value in response.getheaders():
            if key.lower() not in HOP:handler.send_header(key,value)
        if response.getheader('Content-Length') is not None:handler.send_header('Content-Length',response.getheader('Content-Length'))
        handler.send_header('Connection','close');handler.end_headers();handler.close_connection=True
        if method!='HEAD':
            while True:
                block=response.read(65536)
                if not block:break
                handler.wfile.write(block)
    except (OSError,http.client.HTTPException):
        handler.close_connection=True
        if not started:handler.respond({'error':'Servicios está iniciando o no responde. Revisa su estado y vuelve a intentar.'},503)
    finally:conn.close()
