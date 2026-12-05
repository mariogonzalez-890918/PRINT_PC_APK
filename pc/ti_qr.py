"""Capability URLs reveal only the label's explicitly public read-only fields."""
import html
import ipaddress
import re
import secrets
import urllib.parse
from datetime import datetime,timezone
from network_config import normalize_url

def initialize(store):
    with store.db() as db:db.execute('CREATE TABLE IF NOT EXISTS ti_qr_tokens(token TEXT PRIMARY KEY,asset_id TEXT NOT NULL UNIQUE REFERENCES ti_assets(id))')

def settings(store,port):
    with store.service.db() as db:r=db.execute("SELECT value FROM branding WHERE key='ti_qr_url'").fetchone()
    return {'base_url':r[0] if r else '', 'addresses':store.service.registration_urls(port)}

def save_settings(store,body):
    base=valid_base(body.get('base_url',''))
    with store.db() as db:db.execute("INSERT INTO branding VALUES('ti_qr_url',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(base,))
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

def labels(store,body):
    import qrcode
    ids=body.get('ids')
    if not isinstance(ids,list) or not 1<=len(ids)<=50 or not all(isinstance(i,str) for i in ids):raise ValueError('Selecciona de 1 a 50 unidades.')
    base=valid_base(body.get('base_url',''));result=[]
    with store.db() as db:
        for ident in dict.fromkeys(ids):
            asset=store.row(db,ident)
            row=db.execute('SELECT token FROM ti_qr_tokens WHERE asset_id=?',(ident,)).fetchone()
            token=row[0] if row else secrets.token_urlsafe(12)
            if not row:db.execute('INSERT INTO ti_qr_tokens VALUES(?,?)',(token,ident))
            url=base+'/q/'+token
            qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,border=4);qr.add_data(url);qr.make(fit=True)
            latest=db.execute('SELECT max(received) FROM ti_audit_links WHERE asset_id=?',(ident,)).fetchone()[0]
            updated=max(asset['updated_at'],datetime.fromtimestamp(latest,timezone.utc).isoformat()) if latest else asset['updated_at']
            result.append(dict(id=ident,url=url,matrix=qr.get_matrix(),sku=asset['sku'],patrimonial_id=asset['patrimonial_id'],equipment_type=asset['equipment_type'],description=asset['description'],branch=asset['branch'],updated_at=updated))
    return {'labels':result}

def public_page(store,token):
    if not re.fullmatch(r'[A-Za-z0-9_-]{16}',token):return None
    with store.service.db() as db:
        r=db.execute('SELECT asset_id FROM ti_qr_tokens WHERE token=?',(token,)).fetchone()
        if not r:return None
        asset=store.row(db,r[0]);latest=db.execute('SELECT max(received) FROM ti_audit_links WHERE asset_id=?',(r[0],)).fetchone()[0]
    updated=max(asset['updated_at'],datetime.fromtimestamp(latest,timezone.utc).isoformat()) if latest else asset['updated_at']
    esc=lambda s:html.escape(str(s),quote=True)
    pairs=[('Tipo de equipo',asset['equipment_type']),('SKU',asset['sku']),('Sucursal',asset['branch'] or 'Sin sucursal'),('Usuario responsable',asset['responsible'] or 'Sin asignar'),('Estado',asset['state'])]
    fields=''.join('<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>' for k,v in pairs)
    return ('<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Ficha de equipo · PRINTER-TAB</title><link rel="stylesheet" href="/ti.css"></head><body><header><span class="brand">PRINTER-TAB · Inventario de TI</span></header><main style="max-width:750px"><section class="panel"><p class="eyebrow">FICHA DE SOLO LECTURA</p><h1 class="qr-description">'+esc(asset['description'] or 'Sin descripción')+'</h1><dl class="detail-grid">'+fields+'<div><dt>Día de actualización</dt><dd><time datetime="'+esc(updated)+'">'+esc(updated)+' (UTC)</time></dd></div></dl><p class="muted">Información actual del inventario.</p></section><footer>Aplicaciones gestionadas, desarrolladas y administradas por Área de TI GMP · sistemas@grupomipan.com</footer></main><script src="/ti-public.js"></script></body></html>').encode()
