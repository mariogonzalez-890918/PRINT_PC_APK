"""Frozen QR origins, optional current-route policy for existing tags."""
import json
import uuid

def configuration(db):
    r=db.execute("SELECT value FROM branding WHERE key='qr_network'").fetchone()
    value=json.loads(r[0]) if r else {'enabled':False,'routes':[]}
    value.setdefault('include_existing',True)
    return value

def save(db,body):
    from ti_qr import valid_base
    value=body.get('network',{'enabled':False,'routes':[]})
    if not isinstance(value,dict) or not isinstance(value.get('enabled'),bool):raise ValueError('Configuración de rutas inválida.')
    include=value.get('include_existing',True)
    if not isinstance(include,bool):raise ValueError('Indica si las rutas aplican a QR existentes.')
    routes=value.get('routes',[])
    if value['enabled']:
        if not isinstance(routes,list) or len(routes)!=3:raise ValueError('Indica LAN, Radmin y ZeroTier en ese orden.')
        routes=[valid_base(v) for v in routes]
        if len(set(routes))!=3:raise ValueError('Las tres rutas deben ser diferentes.')
    else:routes=[]
    db.execute("INSERT INTO branding VALUES('qr_network',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(json.dumps(dict(enabled=value['enabled'],routes=routes,include_existing=include,generation=uuid.uuid4().hex)),))

def remember(db,token,base):
    value=configuration(db)
    if value['enabled'] and not value.get('generation'):
        value['generation']=uuid.uuid4().hex
        db.execute("UPDATE branding SET value=? WHERE key='qr_network'",(json.dumps(value),))
    db.execute('INSERT OR IGNORE INTO ti_qr_origins(token,base_url,network_json) VALUES(?,?,?)',(token,base,json.dumps(value) if value['enabled'] else ''))

def for_token(store,token):
    with store.service.db() as db:
        current=configuration(db)
        r=db.execute('SELECT network_json FROM ti_qr_origins WHERE token=?',(token,)).fetchone()
        frozen=json.loads(r[0]) if r and r[0] else None
        if current['enabled'] and current.get('include_existing') and db.execute('SELECT 1 FROM ti_qr_tokens WHERE token=?',(token,)).fetchone():
            is_new=bool(current.get('generation') and frozen and frozen.get('generation')==current['generation'])
            return dict(current,order=[0,1,2] if is_new else [0,2,1])
        return frozen

def health(handler,token):
    from ti_qr_lifecycle import valid
    with handler.service.db() as db:exists=valid(token) and db.execute('SELECT 1 FROM ti_qr_tokens WHERE token=?',(token,)).fetchone()
    body=json.dumps({'ready':bool(exists),'token':token if exists else None,'server_id':handler.service.server_id() if exists else None}).encode()
    handler.send_response(204 if handler.command=='OPTIONS' else 200 if exists else 404);handler.send_header('Content-Type','application/json');handler.send_header('Content-Length',str(0 if handler.command=='OPTIONS' else len(body)));handler.send_header('Cache-Control','no-store');handler.send_header('Access-Control-Allow-Origin','*');handler.send_header('Access-Control-Allow-Private-Network','true');handler.send_header('Access-Control-Allow-Methods','GET, OPTIONS');handler.end_headers()
    if handler.command!='OPTIONS':handler.wfile.write(body)
