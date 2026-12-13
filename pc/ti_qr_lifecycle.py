"""Reusable QR labels and short-lived credentials scoped to a single physical label."""
import hashlib
import hmac
import json
import re
import secrets
import time
from ti_inventory import now,norm,text,SELECT

STATES={'active':'Activo','inactive':'Por activar','suspended':'Suspendido'}

def valid(token):return isinstance(token,str) and re.fullmatch(r'[A-Za-z0-9_-]{16}',token) is not None

def initialize(store):
    with store.db() as db:
        columns={r[1] for r in db.execute('PRAGMA table_info(ti_qr_tokens)')}
        if columns and 'status' not in columns:db.execute('ALTER TABLE ti_qr_tokens RENAME TO ti_qr_tokens_old')
        db.execute("""CREATE TABLE IF NOT EXISTS ti_qr_tokens(token TEXT PRIMARY KEY,asset_id TEXT REFERENCES ti_assets(id) ON DELETE SET NULL,
          status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','inactive','suspended')),revision INTEGER NOT NULL DEFAULT 1,
          updated_at TEXT NOT NULL DEFAULT '',updated_by TEXT NOT NULL DEFAULT '')""")
        if columns and 'status' not in columns:
            db.execute("""INSERT INTO ti_qr_tokens(token,asset_id,status,updated_at) SELECT q.token,a.id,
              CASE WHEN a.id IS NULL OR a.state='Baja' THEN 'suspended' ELSE 'active' END,?
              FROM ti_qr_tokens_old q LEFT JOIN ti_assets a ON a.id=q.asset_id""",(now(),));db.execute('DROP TABLE ti_qr_tokens_old')
        db.execute('CREATE INDEX IF NOT EXISTS ti_qr_asset ON ti_qr_tokens(asset_id)')
        db.execute("CREATE TABLE IF NOT EXISTS ti_qr_origins(token TEXT PRIMARY KEY REFERENCES ti_qr_tokens(token),base_url TEXT NOT NULL,network_json TEXT NOT NULL DEFAULT '')")
        if 'network_json' not in {r[1] for r in db.execute('PRAGMA table_info(ti_qr_origins)')}:db.execute("ALTER TABLE ti_qr_origins ADD COLUMN network_json TEXT NOT NULL DEFAULT ''")
        db.execute('''CREATE TABLE IF NOT EXISTS ti_qr_events(id INTEGER PRIMARY KEY,token TEXT NOT NULL,action TEXT NOT NULL,
          from_asset TEXT,to_asset TEXT,actor TEXT NOT NULL,created_at TEXT NOT NULL)''')
        db.execute('''CREATE TABLE IF NOT EXISTS ti_qr_sessions(key TEXT PRIMARY KEY,token TEXT NOT NULL,actor TEXT NOT NULL,
          stamp TEXT NOT NULL,expires REAL NOT NULL)''')

def event(db,token,action,old,new,actor):db.execute('INSERT INTO ti_qr_events(token,action,from_asset,to_asset,actor,created_at) VALUES(?,?,?,?,?,?)',(token,action,old,new,actor,now()))

def suspend(db,asset,actor,detach=False):
    for row in db.execute('SELECT * FROM ti_qr_tokens WHERE asset_id=?',(asset,)).fetchall():
        target=None if detach else asset
        db.execute("UPDATE ti_qr_tokens SET asset_id=?,status='suspended',revision=revision+1,updated_at=?,updated_by=? WHERE token=?",(target,now(),actor,row['token']))
        event(db,row['token'],'Suspender por eliminación' if detach else 'Suspender por baja',asset,target,actor)

def record(db,token):
    r=db.execute('SELECT * FROM ti_qr_tokens WHERE token=?',(token,)).fetchone()
    return dict(r) if r else dict(token=token,asset_id=None,status='inactive',revision=0,updated_at='',updated_by='')

def public_data(store,token,db=None):
    if not valid(token):raise ValueError('QR inválido.')
    if db is None:
        with store.service.db() as connection:return public_data(store,token,connection)
    row=record(db,token);asset=None
    if not row['asset_id'] and row['status']=='active':row['status']='suspended'
    if row['asset_id']:
        a=store.row(db,row['asset_id'])
        if a['state']=='Baja':row['status']='suspended'
        elif a['state']=='Inactivo':row['status']='inactive'
        elif row['status']=='active':
            asset={k:a[k] for k in ('sku','equipment_type','brand','model','description','branch','area','responsible','state','updated_at')}
            latest=db.execute('SELECT max(received) FROM ti_audit_links WHERE asset_id=?',(a['id'],)).fetchone()[0]
            if latest:
                from datetime import datetime,timezone
                asset['updated_at']=max(asset['updated_at'],datetime.fromtimestamp(latest,timezone.utc).isoformat())
    label='Inactivo' if row['status']=='inactive' and row['asset_id'] else STATES[row['status']]
    return dict(status=row['status'],status_label=label,revision=row['revision'],asset=asset)

def credentials(db,email):
    row=db.execute('SELECT * FROM owner WHERE email=?',(email,)).fetchone()
    if row:return dict(row,role='administrador')
    row=db.execute("SELECT * FROM staff_users WHERE email=? AND enabled=1 AND role='administrador_ti'",(email,)).fetchone()
    return dict(row) if row else None

def stamp(row):return hashlib.sha256((row['salt']+'|'+row['password']+'|'+row['role']).encode()).hexdigest()

def login(store,token,body):
    from hub import password_hash,digest
    if not valid(token):raise ValueError('QR inválido.')
    email=text(body.get('email',''),'Correo',200,True).lower();password=body.get('password','')
    if not isinstance(password,str) or not 4<=len(password)<=200:raise PermissionError('Se requieren credenciales de Administrador o Superadministrador.')
    with store.db() as db:
        row=credentials(db,email)
        if not row or not hmac.compare_digest(password_hash(password,row['salt']),row['password']):
            time.sleep(1);raise PermissionError('Credenciales incorrectas o perfil sin autorización para gestionar QR.')
        if not db.execute('SELECT 1 FROM ti_qr_tokens WHERE token=?',(token,)).fetchone():
            db.execute("INSERT INTO ti_qr_tokens(token,status,updated_at,updated_by) VALUES(?,'inactive',?,?)",(token,now(),email));event(db,token,'Registrar QR por activar',None,None,email)
        scope=secrets.token_urlsafe(32);db.execute('DELETE FROM ti_qr_sessions WHERE expires<?',(time.time(),))
        db.execute('INSERT INTO ti_qr_sessions VALUES(?,?,?,?,?)',(digest(scope),token,email,stamp(row),time.time()+600))
        return dict(scope=scope,role=row['role'],minutes=10)

def authorize(db,token,scope):
    from hub import digest
    row=db.execute('SELECT * FROM ti_qr_sessions WHERE key=? AND token=? AND expires>?',(digest(scope),token,time.time())).fetchone()
    identity=credentials(db,row['actor']) if row else None
    if not identity or not hmac.compare_digest(row['stamp'],stamp(identity)):raise PermissionError('Valida otra vez las credenciales de Administrador o Superadministrador para este QR.')
    return row['actor']

def authenticated(store,token,scope,kind,query=''):
    with store.db() as db:
        authorize(db,token,scope)
        if kind=='catalogs':
            result={k:[dict(r) for r in db.execute('SELECT * FROM ti_'+k+' ORDER BY name')] for k in ('categories','types','brands','models','branches')}
            from ti_catalog import STATES as ASSET_STATES
            result['states']=[v for v in ASSET_STATES if v!='Baja'];return result
        if kind=='assets':
            q='%'+text(query,'Búsqueda',200)+'%'
            rows=[dict(r) for r in db.execute(SELECT+" WHERE a.state NOT IN ('Baja','Inactivo') AND (a.sku LIKE ? OR a.description LIKE ? OR a.serial_number LIKE ?) ORDER BY a.description,a.sku LIMIT 50",(q,q,q))]
            return {'items':[{k:r[k] for k in ('id','sku','description','branch','area','state','brand','model')} for r in rows]}
        row=record(db,token);asset=store.row(db,row['asset_id']) if row['asset_id'] else None
        return dict(public_data(store,token,db),linked_asset=dict(id=asset['id'],sku=asset['sku'],description=asset['description'],state=asset['state']) if asset else None)

def manage(store,token,scope,body):
    action=body.get('action')
    if action not in ('bind','create','activate','inactive','suspend','logout'):raise ValueError('Acción QR inválida.')
    with store.db() as db:
        actor=authorize(db,token,scope);row=record(db,token)
        if action=='logout':
            from hub import digest
            db.execute('DELETE FROM ti_qr_sessions WHERE key=?',(digest(scope),));return {'ok':True}
        if not isinstance(body.get('revision'),int) or body['revision']!=row['revision']:raise ValueError('El QR cambió. Actualiza la ficha antes de guardar.')
        target=row['asset_id'];status=row['status']
        if action=='create':
            b=body.get('asset')
            if not isinstance(b,dict):raise ValueError('Captura el nuevo equipo.')
            name=text(b.get('description',''),'Nombre del equipo',2000,True);brand=text(b.get('brand',''),'Marca',120,True);model=text(b.get('model',''),'Modelo',120,True)
            brand_id=store.named(db,'brands',brand);db.execute('INSERT OR IGNORE INTO ti_models(brand_id,name,name_key) VALUES(?,?,?)',(brand_id,model,norm(model)))
            model_id=db.execute('SELECT id FROM ti_models WHERE brand_id=? AND name_key=?',(brand_id,norm(model))).fetchone()[0]
            values={k:b.get(k,'') for k in ('category_id','type_id','branch_id','area','responsible','serial_number','state')}
            values.update(description=name,brand_id=brand_id,model_id=model_id,kind='Activo inventariable',connection='No aplica',cost='0')
            target=store.create(values,actor,db=db)['ids'][0];status='active'
        elif action=='bind':
            target=body.get('asset_id')
            if not isinstance(target,str) or len(target)!=36:raise ValueError('Selecciona un activo registrado.')
            status='active'
        elif action=='activate':
            if not target:raise ValueError('Asigna un equipo existente o registra uno nuevo.')
            asset=store.row(db,target)
            if asset['state'] in ('Baja','Inactivo'):
                if body.get('reactivate_asset') is not True:raise ValueError('Confirma también la reactivación del equipo dado de baja.')
                db.execute("UPDATE ti_assets SET state=?,retired_at='',updated_at=?,version=version+1 WHERE id=?",('Activo' if asset['state']=='Inactivo' else 'Operativo',now(),target))
                store.event(db,target,'Reactivación','Reactivación autorizada desde QR',actor,asset,store.row(db,target))
            status='active'
        elif action=='inactive':status='inactive'
        elif action=='suspend':status='suspended'
        if status=='inactive' and target and store.row(db,target)['state']=='Baja':raise ValueError('El equipo está de baja. Reactívalo o reasigna su QR.')
        if status=='active':
            if not target or store.row(db,target)['state'] in ('Baja','Inactivo'):raise ValueError('Elige un activo vigente; el equipo seleccionado está dado de baja.')
        db.execute('UPDATE ti_qr_tokens SET asset_id=?,status=?,revision=revision+1,updated_at=?,updated_by=? WHERE token=?',(target,status,now(),actor,token))
        event(db,token,action,row['asset_id'],target,actor)
        return public_data(store,token,db)
