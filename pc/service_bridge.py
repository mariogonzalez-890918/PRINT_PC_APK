"""Scoped, local server-to-server bridge. Never changes the asset ledger."""
import hashlib
import hmac
import json
import secrets
import urllib.error
import urllib.parse
import urllib.request

KEY='maintenance_bridge_key'

def initialize(service):
    with service.db() as db:
        db.execute('CREATE TABLE IF NOT EXISTS ti_service_links(asset_id TEXT PRIMARY KEY,local_id TEXT NOT NULL UNIQUE,archived INTEGER NOT NULL DEFAULT 0)')
        if 'archived' not in {r[1] for r in db.execute('PRAGMA table_info(ti_service_links)')}:db.execute('ALTER TABLE ti_service_links ADD COLUMN archived INTEGER NOT NULL DEFAULT 0')

def key(service,create=False):
    with service.lock,service.db() as db:
        row=db.execute('SELECT value FROM branding WHERE key=?',(KEY,)).fetchone()
        if not row and create:
            value=secrets.token_urlsafe(32)
            db.execute('INSERT INTO branding VALUES(?,?)',(KEY,value))
            return value
        return row[0] if row else ''

def snapshot(service):
    from ti_inventory import SELECT
    with service.db() as db:
        rows=[dict(r) for r in db.execute(SELECT+' ORDER BY a.id LIMIT 5001')]
        if len(rows)>5000:raise ValueError('La integración admite hasta 5,000 activos por servidor.')
        aliases={}
        for r in db.execute('SELECT asset_id,sku FROM ti_sku_aliases ORDER BY sku'):
            aliases.setdefault(r[0],[]).append(r[1])
        deleted=[dict(r) for r in db.execute('SELECT asset_id AS id,sku FROM ti_deletions ORDER BY asset_id')]
    allowed=('id','sku','patrimonial_id','description','category','equipment_type','kind','brand','model','serial_number','branch','area','location','responsible','state','specifications','cpu','ram_type','disk_type','disk_connection','os_name','os_version','antivirus','office_type','office_version','ram_gb','storage_gb','connection','purchase_date','next_review','version')
    return {'protocol':1,'serverId':service.server_id(),'assets':[{**{k:a.get(k) for k in allowed},'aliases':aliases.get(a['id'],[])} for a in rows],'deletedAssets':deleted}

def external_route(handler,method,path):
    # This endpoint has no browser CORS exception and accepts no account/device token.
    expected=key(handler.service)
    if handler.headers.get('Origin') or not expected or not hmac.compare_digest(handler.token(),expected):
        raise PermissionError('Clave de integración inválida.')
    if method=='GET' and path=='/api/service-bridge/assets':handler.respond(snapshot(handler.service));return
    if method=='POST' and path=='/api/service-bridge/links':
        body=handler.body_json(1024*1024);links=body.get('links')
        if not isinstance(links,list) or len(links)>5000:raise ValueError('Vinculaciones inválidas.')
        import uuid
        with handler.service.ti.db() as db:
            for link in links:
                ident=str(uuid.UUID(link['assetId']));local=str(uuid.UUID(link['localId']))
                if not db.execute('SELECT 1 FROM ti_assets WHERE id=?',(ident,)).fetchone() and not db.execute('SELECT 1 FROM ti_deletions WHERE asset_id=?',(ident,)).fetchone():raise ValueError('Activo no encontrado.')
                old=db.execute('SELECT local_id FROM ti_service_links WHERE asset_id=?',(ident,)).fetchone()
                if old and old[0]!=local:raise ValueError('El activo ya está vinculado a otra ficha. Se conserva la vinculación anterior.')
                db.execute('INSERT OR IGNORE INTO ti_service_links(asset_id,local_id) VALUES(?,?)',(ident,local))
        handler.respond({'ok':True});return
    if method=='POST' and path=='/api/service-bridge/update':handler.respond(update(handler.service,handler.body_json()));return
    raise ValueError('Consulta de integración inexistente.')

def update(service,body):
    from ti_inventory import norm,now,text
    from ti_technical import FIELDS,canonical
    fields=body.get('fields');ident=body.get('id')
    editable={'description','patrimonial_id','serial_number','category','equipment_type','kind','brand','model','branch','area','location','responsible','state','specifications','connection','purchase_date',*(k for k,_,_ in FIELDS),'active'}
    if not isinstance(fields,dict) or not fields or not set(fields)<=editable:raise ValueError('Campos de sincronización inválidos. SKU y próxima revisión se gestionan desde Printer Tab.')
    with service.ti.db() as db:
        if not db.execute('SELECT 1 FROM ti_service_links WHERE asset_id=?',(ident,)).fetchone():raise PermissionError('Este activo no está vinculado a Mantenimientos.')
        old=service.ti.row(db,ident)
        def equivalent(k,v):
            if k=='active':return (old['state'] not in ('Baja','Inactivo'))==(str(v)=='1')
            return str(old.get(k) or '')==str(v or '')
        if all(equivalent(k,v) for k,v in fields.items()):return {'asset':old}
        service.ti.version(old,body)
        retire=fields.get('active')=='0' or fields.get('state')=='Baja'
        if not retire or any(not equivalent(k,v) for k,v in fields.items() if k not in ('active','state')):
            if fields.get('active')=='1' and old['state'] in ('Baja','Inactivo'):raise ValueError('Activa el equipo desde Printer Tab; no se reactiva automáticamente desde Mantenimientos.')
            if old['state']=='Inactivo' and fields.get('state','Inactivo')!='Inactivo':raise ValueError('La activación se realiza desde Printer Tab.')
            b={**old,**{k:v for k,v in fields.items() if k!='active' and not(retire and k=='state')},'cost':str(old['cost_cents']/100),'reason':'Cambio sincronizado desde Mantenimientos'}
            if 'branch' in fields:
                branch=text(fields['branch'],'Sucursal',120,True)
                matches=[r['id'] for r in db.execute('SELECT id,name FROM ti_branches') if canonical(r['name'])==canonical(branch)]
                if len(matches)>1:raise ValueError('Hay sucursales equivalentes duplicadas en Printer Tab. Revisa el catálogo sin fusionar registros automáticamente.')
                b['branch_id']=matches[0] if matches else service.ti.named(db,'branches',branch)
            if 'category' in fields or 'equipment_type' in fields:
                category=db.execute('SELECT id FROM ti_categories WHERE name_key=?',(norm(b['category']),)).fetchone()
                if not category:raise ValueError('La categoría debe existir en Printer Tab.')
                kind=db.execute('SELECT id FROM ti_types WHERE category_id=? AND name_key=?',(category[0],norm(b['equipment_type']))).fetchone()
                if not kind:raise ValueError('El tipo debe pertenecer a la categoría de Printer Tab.')
                b.update(category_id=category[0],type_id=kind[0])
            if 'brand' in fields or 'model' in fields:
                brand=service.ti.named(db,'brands',text(b['brand'],'Marca',120,True));model=text(b['model'],'Modelo',160,True)
                db.execute("INSERT OR IGNORE INTO ti_models(brand_id,name,name_key,specifications) VALUES(?,?,?,'')",(brand,model,norm(model)))
                b.update(brand_id=brand,model_id=db.execute('SELECT id FROM ti_models WHERE brand_id=? AND name_key=?',(brand,norm(model))).fetchone()[0])
            service.ti.edit(b,'Integración Mantenimientos',db=db)
        if retire and old['state']!='Baja':
            from ti_qr_lifecycle import suspend
            suspend(db,ident,'Integración Mantenimientos')
            db.execute("UPDATE ti_assets SET state='Baja',retired_at=?,updated_at=?,version=version+1 WHERE id=?",(now(),now(),ident))
            service.ti.event(db,ident,'Baja','Baja replicada desde Mantenimientos; se conserva el historial.','Integración Mantenimientos',old,service.ti.row(db,ident))
        return {'asset':service.ti.row(db,ident)}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def admin_route(handler,endpoint,method):
    service=handler.service
    if endpoint=='service-bridge':
        if method=='POST':
            if handler.principal['role']!='administrador':raise PermissionError('Solo el superadministrador puede vincular los sistemas.')
            if handler.body_json().get('confirm') is not True:raise ValueError('Confirma la vinculación.')
            handler.respond({'key':key(service,True),'serverId':service.server_id()});return
        handler.respond({'configured':bool(key(service)),'serverId':service.server_id(),'printerPort':handler.server.server_port,'servicesPort':8090});return
    if endpoint=='service-history' and method=='GET':
        query=urllib.parse.parse_qs(urllib.parse.urlsplit(handler.path).query)
        if set(query)!={'id'} or len(query['id'])!=1:raise ValueError('Selecciona un activo.')
        asset=service.ti.detail(query['id'][0])['asset']
        if handler.principal['role']=='auditor' and asset['state']=='Inactivo':raise PermissionError('Activo no disponible para este perfil.')
        secret=key(service)
        if not secret:raise ValueError('Primero vincula Mantenimientos desde este apartado.')
        with service.db() as db:row=db.execute("SELECT value FROM branding WHERE key='maintenance_bridge_services_port'").fetchone()
        port=int(row[0]) if row else 8090
        if not 1024<=port<=65535:raise ValueError('Puerto de Mantenimientos inválido.')
        url='http://127.0.0.1:'+str(port)+'/api/printer-tab/bridge/history?'+urllib.parse.urlencode({'serverId':service.server_id(),'assetId':asset['id']})
        req=urllib.request.Request(url,headers={'Authorization':'Bearer '+secret})
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
            with opener.open(req,timeout=12) as response:
                data=response.read(2*1024*1024+1)
                if len(data)>2*1024*1024:raise ValueError('El historial excede el tamaño admitido.')
                result=json.loads(data)
        except (urllib.error.URLError,TimeoutError,OSError,json.JSONDecodeError):
            raise ValueError('Servicios no responde o no está vinculado. Revisa su estado dentro de Inventario → Servicios y la revisión de equipos.') from None
        handler.respond(result);return
    raise ValueError('Operación de integración inexistente.')
