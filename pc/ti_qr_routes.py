import urllib.parse
from ti_qr_lifecycle import valid,login,authenticated,manage

def route(handler,method,path):
    pieces=path.removeprefix('/api/qr/').split('/')
    if len(pieces)!=2 or not valid(pieces[0]):raise ValueError('Ruta QR inválida.')
    token,operation=pieces;store=handler.service.ti
    if method=='POST' and operation=='login':result=login(store,token,handler.body_json())
    elif method=='POST' and operation=='manage':result=manage(store,token,handler.token(),handler.body_json())
    elif method=='GET' and operation in ('state','catalogs','assets'):
        query=urllib.parse.parse_qs(urllib.parse.urlsplit(handler.path).query)
        if any(len(values)!=1 for values in query.values()):raise ValueError('Filtro QR repetido.')
        result=authenticated(store,token,handler.token(),operation,query.get('q',[''])[0])
    else:raise ValueError('Operación QR inválida.')
    handler.respond(result)
