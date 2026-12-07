"""Fetch official update metadata through verified HTTPS, without requiring API quota."""
import json
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request

LIMIT=1024*1024

def fetch(url):
    from update_transport import open_official
    request=urllib.request.Request(url,headers={'User-Agent':'PRINTER-TAB-managed-update','Accept':'application/json'})
    with open_official(request,timeout=20) as response:raw=response.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError('El catálogo oficial excede el límite de tamaño.')
    try:return json.loads(raw)
    except (ValueError,UnicodeError,RecursionError) as error:raise ValueError('El servidor devolvió un catálogo inválido en '+urllib.parse.urlsplit(url).hostname+'.') from error

def describe(error,host,v,direct=False):
    if isinstance(error,urllib.error.HTTPError):
        code=error.code
        if code==404:return ('No hay catálogo directo para v'+v+'.') if direct else 'La publicación v'+v+' no existe o no es pública en GitHub.'
        if code==429 or code==403 and error.headers.get('X-RateLimit-Remaining')=='0':return 'GitHub limitó las consultas de esta conexión (HTTP '+str(code)+'). Reintenta más tarde o utiliza una versión con catálogo directo.'
        if code in (401,403):return host+' rechazó la consulta (HTTP '+str(code)+'). Revisa el acceso HTTPS desde el servidor y su proxy.'
        if code==407:return 'El proxy requiere autenticación (HTTP 407). Configura la salida HTTPS del servidor para PRINTER-TAB.'
        return host+' devolvió HTTP '+str(code)+'. Reintenta la consulta más tarde.'
    reason=getattr(error,'reason',error)
    if isinstance(reason,ssl.SSLCertVerificationError):
        native=getattr(reason,'winhttp_code',None)
        return ('Windows/WinHTTP también rechazó el certificado HTTPS de '+host+' (código '+str(native)+').' if native else 'No se pudo verificar el certificado HTTPS de '+host+'.')+' Revisa fecha/hora, certificados de Windows y el proxy del servidor.'
    if isinstance(reason,socket.gaierror):return 'El servidor no pudo resolver '+host+'. Revisa DNS y conexión a Internet.'
    if isinstance(reason,(TimeoutError,socket.timeout)):return 'Se agotó el tiempo de conexión HTTPS con '+host+'. Revisa la salida a Internet del servidor.'
    return 'No se pudo conectar por HTTPS con '+host+'. Revisa Internet, proxy y permisos de salida del servidor.'

def read(v):
    from managed_updates import version,REPO,package
    version(v)
    direct='https://github.com/'+REPO+'/releases/download/v'+v+'/update-manifest-'+v+'.json'
    try:
        data=fetch(direct)
    except (urllib.error.URLError,TimeoutError) as error:
        first=describe(error,'github.com',v,True)
        if isinstance(error,urllib.error.HTTPError):error.close()
    else:
        if not isinstance(data,dict) or data.get('repository')!=REPO or data.get('tag_name')!='v'+v or data.get('draft') is not False or data.get('prerelease') is not False:raise ValueError('El catálogo directo no corresponde a una versión estable oficial.')
        assets=data.get('assets')
        if not isinstance(assets,list) or len(assets)>32 or not all(isinstance(a,dict) for a in assets):raise ValueError('Lista de paquetes oficiales inválida.')
        for arch in ('x64','x86'):package(assets,v,arch)
        return assets
    api='https://api.github.com/repos/'+REPO+'/releases/tags/v'+v
    try:data=fetch(api)
    except (urllib.error.URLError,TimeoutError) as error:
        message=describe(error,'api.github.com',v)
        if isinstance(error,urllib.error.HTTPError):error.close()
        raise ValueError(message+' Consulta alternativa: '+first) from None
    if not isinstance(data,dict) or data.get('draft') is not False or data.get('prerelease') is not False or data.get('tag_name')!='v'+v:raise ValueError('Solo se admiten versiones estables publicadas.')
    assets=data.get('assets',[])
    if not isinstance(assets,list) or not all(isinstance(a,dict) for a in assets):raise ValueError('Lista de paquetes oficiales inválida.')
    return assets
