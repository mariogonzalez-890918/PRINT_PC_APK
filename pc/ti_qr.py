"""Capability URLs reveal only the label's explicitly public read-only fields."""
import html
import json
from contextlib import nullcontext
import ipaddress
import re
import secrets
import urllib.parse
from datetime import datetime,timezone
from network_config import normalize_url

def initialize(store):
    from ti_qr_lifecycle import initialize as lifecycle
    lifecycle(store)

def settings(store,port):
    with store.service.db() as db:r=db.execute("SELECT value FROM branding WHERE key='ti_qr_url'").fetchone()
    with store.service.db() as db:untracked=db.execute('SELECT count(*) FROM ti_qr_tokens q LEFT JOIN ti_qr_origins o ON o.token=q.token WHERE o.token IS NULL').fetchone()[0]
    from qr_network import configuration
    with store.service.db() as db:network=configuration(db)
    return {'network':network,'base_url':r[0] if r else '', 'addresses':store.service.registration_urls(port),'legacy_count':untracked}

def save_settings(store,body):
    base=valid_base(body.get('base_url',''))
    with store.db() as db:
        previous=db.execute("SELECT value FROM branding WHERE key='ti_qr_url'").fetchone()
        missing=db.execute('SELECT count(*) FROM ti_qr_tokens q LEFT JOIN ti_qr_origins o ON o.token=q.token WHERE o.token IS NULL').fetchone()[0]
        if missing:
            legacy=valid_base(body.get('legacy_base_url') or (previous[0] if previous else ''))
            db.execute('INSERT OR IGNORE INTO ti_qr_origins(token,base_url) SELECT token,? FROM ti_qr_tokens',(legacy,))
        from qr_network import save
        save(db,body)
        db.execute("INSERT INTO branding VALUES('ti_qr_url',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(base,))
    return {'ok':True}

def valid_base(value):
    if not isinstance(value,str) or len(value)>200:raise ValueError('Dirección QR inválida.')
    base=normalize_url(value);parsed=urllib.parse.urlsplit(base)
    host=parsed.hostname
    if host.lower().rstrip('.')=='localhost' or host.lower().endswith('.localhost'):raise ValueError('No imprimas localhost: utiliza una dirección LAN/VPN accesible desde los móviles.')
    try:
        address=ipaddress.ip_address(host)
        if address.is_loopback or address.is_unspecified or address.is_link_local:raise ValueError('Usa una dirección LAN/VPN del servidor, no loopback ni enlace local.')
    except ValueError as e:
        if ':' in host or re.fullmatch('[0-9.]+',host):raise e
        if not re.fullmatch(r'[a-zA-Z0-9.-]+',host):raise ValueError('Nombre de servidor inválido.') from None
    return base

def labels(store,body,db=None):
    import qrcode
    ids=body.get('ids')
    if not isinstance(ids,list) or not 1<=len(ids)<=50 or not all(isinstance(i,str) for i in ids):raise ValueError('Selecciona de 1 a 50 unidades.')
    base=valid_base(body.get('base_url',''));result=[]
    with (store.db() if db is None else nullcontext(db)) as db:
        for ident in dict.fromkeys(ids):
            asset=store.row(db,ident)
            row=db.execute("SELECT token FROM ti_qr_tokens WHERE asset_id=? ORDER BY CASE status WHEN 'active' THEN 0 ELSE 1 END,updated_at,token LIMIT 1",(ident,)).fetchone()
            token=row[0] if row else secrets.token_urlsafe(12)
            if not row:db.execute("INSERT INTO ti_qr_tokens(token,asset_id,status,updated_at) VALUES(?,?,?,?)",(token,ident,'suspended' if asset['state']=='Baja' else 'active',asset['updated_at']))
            origin=db.execute('SELECT base_url FROM ti_qr_origins WHERE token=?',(token,)).fetchone()
            if origin:origin=origin[0]
            elif row:
                previous=db.execute("SELECT value FROM branding WHERE key='ti_qr_url'").fetchone()
                if not previous:raise ValueError('Este QR ya existe y no tiene dirección histórica guardada. Indica la dirección de los QR ya impresos en Etiquetas QR antes de reimprimirlo.')
                origin=valid_base(previous[0])
            else:origin=base
            if row:db.execute('INSERT OR IGNORE INTO ti_qr_origins(token,base_url) VALUES(?,?)',(token,origin))
            else:
                from qr_network import remember
                remember(db,token,origin)
            url=origin+'/q/'+token
            qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,border=4);qr.add_data(url);qr.make(fit=True)
            latest=db.execute('SELECT max(received) FROM ti_audit_links WHERE asset_id=?',(ident,)).fetchone()[0]
            updated=max(asset['updated_at'],datetime.fromtimestamp(latest,timezone.utc).isoformat()) if latest else asset['updated_at']
            result.append(dict(id=ident,url=url,matrix=qr.get_matrix(),sku=asset['sku'],patrimonial_id=asset['patrimonial_id'],equipment_type=asset['equipment_type'],description=asset['description'],branch=asset['branch'],updated_at=updated))
    return {'labels':result}

def blank_labels(store,body,db=None):
    import qrcode
    from ti_inventory import number,now
    count=number(body.get('count',1),'Cantidad',1,500);base=valid_base(body.get('base_url',''));items=[]
    with (store.db() if db is None else nullcontext(db)) as db:
        for _ in range(count):
            token=secrets.token_urlsafe(12);db.execute("INSERT INTO ti_qr_tokens(token,status,updated_at) VALUES(?,'inactive',?)",(token,now()))
            from qr_network import remember
            remember(db,token,base)
            url=base+'/q/'+token;qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,border=4);qr.add_data(url);qr.make(fit=True)
            items.append(dict(url=url,matrix=qr.get_matrix()))
    return {'labels':items}

def public_page(store,token):
    from ti_qr_lifecycle import valid,public_data
    if not valid(token):return None
    from qr_network import for_token
    network=for_token(store,token)
    network_attr=''
    if network:
        network=dict(network,server_id=store.service.server_id())
        network_attr=' data-qr-network="'+html.escape(json.dumps(network),quote=True)+'"'
    data=public_data(store,token);asset=data['asset'];esc=lambda s:html.escape(str(s),quote=True)
    if asset:
        pairs=[('SKU',asset['sku']),('Tipo de equipo',asset['equipment_type']),('Marca',asset['brand']),('Modelo',asset['model']),('Nombre del equipo',asset['description'] or 'Sin nombre'),('Sucursal',asset['branch'] or 'Sin sucursal'),('Área',asset['area'] or 'Sin área'),('Estado',asset['state']),('Usuario responsable',asset['responsible'] or 'Sin asignar')]
        fields=''.join('<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>' for k,v in pairs)
        content='<p class="eyebrow">FICHA DE SOLO LECTURA</p><h1 class="qr-description">'+esc(asset['description'] or 'Sin nombre')+'</h1><dl class="detail-grid">'+fields+'<div><dt>Día de actualización</dt><dd><time datetime="'+esc(asset['updated_at'])+'">'+esc(asset['updated_at'])+' (UTC)</time></dd></div></dl>'
    else:content='<h1>QR '+esc(data['status_label'])+'</h1><p>Esta etiqueta requiere autorización para activarse o asignarse. Si el activo fue dado de baja o eliminado, su QR queda suspendido para poder reutilizarlo.</p>'
    management='''<details id="qrManagement"><summary>Gestionar QR con clave</summary><p>Solo Administrador o Superadministrador. El acceso dura 10 minutos y se limita a esta etiqueta.</p><p id="qrMessage" role="status"></p><form id="qrAccess"><label>Correo de Administrador o Superadministrador<input name="email" type="email" required autocomplete="username"></label><label>Clave<input name="password" type="password" required minlength="4" maxlength="200" autocomplete="current-password"></label><button>Validar credenciales</button></form><div id="qrManageFields" hidden><p id="qrLinked"></p><div class="actions"><button id="qrActivate">Activar QR vinculado</button><button id="qrInactive" class="secondary">Inactivar QR</button><button id="qrSuspend" class="secondary">Suspender QR</button><button id="qrLogout" class="secondary">Cerrar acceso</button></div><details><summary>Asignar a un equipo registrado</summary><label>Buscar por SKU, nombre o serie<input id="qrSearch" maxlength="200" type="search"></label><button id="qrFind" class="secondary">Buscar equipos</button><label>Equipo<select id="qrExisting"></select></label><button id="qrBind">Asignar QR a este equipo</button></details><details><summary>Registrar equipo nuevo y activar QR</summary><form id="qrCreate" class="form-grid"><label>Categoría *<select name="category_id" required></select></label><label>Tipo de equipo *<select name="type_id" required></select></label><label>Marca *<input name="brand" list="qrBrands" maxlength="120" required><datalist id="qrBrands"></datalist></label><label>Modelo *<input name="model" list="qrModels" maxlength="120" required><datalist id="qrModels"></datalist></label><label>Nombre del equipo *<input name="description" maxlength="2000" required></label><label>Sucursal<select name="branch_id"></select></label><label>Área<input name="area" maxlength="120"></label><label>Usuario responsable<input name="responsible" maxlength="120"></label><label>Número de serie<input name="serial_number" maxlength="160"></label><label>Estado *<select name="state" required></select></label><button>Registrar equipo y activar QR</button></form></details></div></details>'''
    return ('<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Ficha de equipo · PRINTER-TAB</title><link rel="stylesheet" href="/ti.css"></head><body><header><span class="brand">PRINTER-TAB · Inventario de TI</span></header><main id="qrRoot" style="max-width:750px" data-status="'+esc(data['status'])+'"'+network_attr+'><section class="panel">'+content+'<p class="muted">Estado del QR: '+esc(data['status_label'])+'</p></section><section class="panel">'+management+'</section><footer>Aplicaciones gestionadas, desarrolladas y administradas por Área de TI GMP · sistemas@grupomipan.com</footer></main><script src="/ti-public.js"></script>'+('<script src="/qr-network.js"></script>' if network else '')+'</body></html>').encode()


def label_batch(store,body):
    from ti_inventory import number
    total=number(body.get('total',500),'Total de etiquetas',1,500)
    ids=body.get('ids',[])
    if not isinstance(ids,list) or not all(isinstance(i,str) for i in ids) or len(ids)>500:raise ValueError('Selecciona hasta 500 equipos para el lote.')
    ids=list(dict.fromkeys(ids))
    if len(ids)>total:raise ValueError('Hay más equipos seleccionados que etiquetas solicitadas. Reduce la selección o aumenta el total.')
    base=valid_base(body.get('base_url',''));items=[]
    with store.db() as db:
        for offset in range(0,len(ids),50):items.extend(labels(store,{'ids':ids[offset:offset+50],'base_url':base},db=db)['labels'])
        pending=total-len(items)
        if pending:items.extend(blank_labels(store,{'count':pending,'base_url':base},db=db)['labels'])
    return {'labels':items,'assigned_count':len(ids),'pending_count':pending,'total':total}
