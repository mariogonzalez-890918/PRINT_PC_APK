"""Explicit console approval for new peripheral assets; observations remain intact."""
import hashlib
import json
from ti_inventory import now

def source_id(device,item):
    kind=str(item.get('kind') or '').strip()[:400]
    hardware=str(item.get('hardware_id') or item.get('name') or kind).strip()[:400]
    return device+'/peripheral/'+hashlib.sha256((kind+'|'+hardware).encode()).hexdigest()[:24]

def observe(db,source,device,item,received):
    encoded=json.dumps(item,ensure_ascii=False,sort_keys=True)
    db.execute('INSERT INTO ti_peripheral_review(source,device,payload,received) VALUES(?,?,?,?) ON CONFLICT(source) DO UPDATE SET payload=excluded.payload,received=excluded.received',(source,device,encoded,received))
    return db.execute('SELECT decision FROM ti_peripheral_review WHERE source=?',(source,)).fetchone()[0]

def listing(store):
    with store.db() as db:
        rows=db.execute("SELECT r.*,d.name AS pc,a.sku FROM ti_peripheral_review r JOIN devices d ON d.id=r.device LEFT JOIN ti_audit_links l ON l.device=r.source LEFT JOIN ti_assets a ON a.id=l.asset_id ORDER BY d.name,r.source").fetchall()
        return {'items':[dict(source=r['source'],pc=r['pc'],device=r['device'],item=json.loads(r['payload']),decision='registered' if r['sku'] else 'blocked' if db.execute('SELECT 1 FROM ti_excluded_sources WHERE device IN (?,?)',(r['source'],r['device'])).fetchone() else r['decision'],sku=r['sku'] or '',fingerprint=hashlib.sha256(r['payload'].encode()).hexdigest()) for r in rows]}

def decide(store,body,actor):
    items=body.get('items');decision=body.get('decision')
    if decision not in ('approved','ignored') or not isinstance(items,list) or not 1<=len(items)<=2000 or not all(isinstance(i,dict) and isinstance(i.get('source'),str) and isinstance(i.get('fingerprint'),str) for i in items):raise ValueError('Selecciona entre 1 y 2,000 periféricos pendientes.')
    with store.db() as db:
        devices=set();seen=set()
        for item in items:
            source=item.get('source');r=db.execute('SELECT * FROM ti_peripheral_review WHERE source=?',(source,)).fetchone()
            if not r or source in seen or r['decision']!='pending' or hashlib.sha256(r['payload'].encode()).hexdigest()!=item.get('fingerprint'):raise ValueError('La vista previa cambió; actualízala antes de aprobar.')
            if db.execute('SELECT 1 FROM ti_excluded_sources WHERE device IN (?,?)',(source,r['device'])).fetchone():raise ValueError('Detección bloqueada por una eliminación previa; requiere autorización del Administrador.')
            seen.add(source);devices.add(r['device'])
            db.execute('UPDATE ti_peripheral_review SET decision=?,actor=?,decided_at=? WHERE source=?',(decision,actor,now(),source))
        if decision=='approved':
            from peripherals import copy_assets
            for device in devices:
                audit=db.execute('SELECT * FROM inventories WHERE device=?',(device,)).fetchone()
                if audit:copy_assets(store,db,device,json.loads(audit['payload']),audit['received'])
            for source in seen:
                link=db.execute('SELECT asset_id,error FROM ti_audit_links WHERE device=?',(source,)).fetchone()
                if not link or not link['asset_id'] or link['error']:raise ValueError('No se pudo incorporar el lote. Revisa serie, tipo y disponibilidad del inventario de la PC.')
        return {'ok':True,'count':len(items)}
