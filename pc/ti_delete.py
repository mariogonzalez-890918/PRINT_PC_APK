"""Administrator-only inventory deletion; no user-entered reason required."""
from ti_inventory import now
import hashlib
import json
import uuid

def initialize(store):
    with store.db() as db:db.executescript('''
    CREATE TABLE IF NOT EXISTS ti_excluded_sources(device TEXT PRIMARY KEY,deleted_at TEXT NOT NULL,actor TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS ti_deletions(asset_id TEXT PRIMARY KEY,sku TEXT NOT NULL,deleted_at TEXT NOT NULL,actor TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS ti_detection_authorizations(id TEXT PRIMARY KEY,device TEXT NOT NULL,authorized_at TEXT NOT NULL,actor TEXT NOT NULL);
    ''')
    with store.db() as db:
        columns={r[1] for r in db.execute('PRAGMA table_info(ti_excluded_sources)')}
        for name in ('asset_name','sku'):
            if name not in columns:db.execute('ALTER TABLE ti_excluded_sources ADD COLUMN '+name+" TEXT NOT NULL DEFAULT ''")

def delete(store,body,actor):
    ids=body.get('ids')
    if body.get('confirm') is not True:raise ValueError('Confirma la eliminación de los activos seleccionados.')
    if not isinstance(ids,list) or not 1<=len(ids)<=50000 or not all(isinstance(i,str) and len(i)==36 for i in ids):raise ValueError('Selecciona entre 1 y 50,000 activos.')
    ids=list(dict.fromkeys(ids));stamp=now();archived=0
    with store.db() as db:
        assets=[store.row(db,ident) for ident in ids]
        for asset in assets:
            ident=asset['id']
            # Linked units are archived, never physically removed with their history.
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ti_service_links'").fetchone() and db.execute('SELECT 1 FROM ti_service_links WHERE asset_id=?',(ident,)).fetchone():
                from ti_qr_lifecycle import suspend
                suspend(db,ident,actor)
                db.execute("UPDATE ti_assets SET state='Baja',retired_at=?,updated_at=?,version=version+1 WHERE id=?",(stamp,stamp,ident))
                db.execute('UPDATE ti_service_links SET archived=1 WHERE asset_id=?',(ident,))
                db.execute('INSERT OR IGNORE INTO ti_deletions VALUES(?,?,?,?)',(ident,asset['sku'],stamp,actor))
                store.event(db,ident,'Baja','Equipo vinculado archivado; se conservan mantenimiento, movimientos e identificación.',actor,asset,store.row(db,ident))
                archived+=1
                continue
            for source in db.execute('SELECT device FROM ti_audit_links WHERE asset_id=?',(ident,)).fetchall():
                db.execute('INSERT OR REPLACE INTO ti_excluded_sources(device,deleted_at,actor,asset_name,sku) VALUES(?,?,?,?,?)',(source['device'],stamp,actor,asset['description'],asset['sku']))
            # Keep original device audits/print permissions; remove this asset and its dependents.
            from ti_qr_lifecycle import suspend
            suspend(db,ident,actor,detach=True)
            for table in ('ti_sku_aliases','ti_maintenance','ti_events','ti_audit_links'):
                db.execute('DELETE FROM '+table+' WHERE asset_id=?',(ident,))
            db.execute('INSERT INTO ti_deletions VALUES(?,?,?,?)',(ident,asset['sku'],stamp,actor))
            db.execute('DELETE FROM ti_assets WHERE id=?',(ident,))
    return dict(deleted=len(ids)-archived,archived=archived) if archived else {'deleted':len(ids)}

def excluded(store,query=''):
    if not isinstance(query,str) or len(query)>200:raise ValueError('Búsqueda inválida.')
    with store.service.db() as db:
        pattern='%'+query.strip()+'%'
        rows=[dict(r) for r in db.execute('''SELECT e.*,d.name AS pc_name FROM ti_excluded_sources e
          LEFT JOIN devices d ON d.id=substr(e.device,1,36)
          WHERE e.device LIKE ? OR e.asset_name LIKE ? OR e.sku LIKE ? OR d.name LIKE ?
          ORDER BY e.deleted_at DESC,e.device LIMIT 501''',(pattern,)*4)]
        for row in rows[:500]:
            parent=row['device'].split('/peripheral/')[0];row['parent']=parent
            row['pc_name']=row['pc_name'] or 'Equipo no registrado'
            if not row['asset_name']:
                row['asset_name']=row['pc_name'] if parent==row['device'] else 'Periférico eliminado'
                if parent!=row['device']:
                    report=db.execute('SELECT payload FROM inventories WHERE device=?',(parent,)).fetchone()
                    if report:
                        observations=json.loads(report[0]).get('peripherals',[])
                        for item in observations if isinstance(observations,list) else []:
                            if not isinstance(item,dict):continue
                            kind=str(item.get('kind') or '').strip()[:400];name=str(item.get('name') or kind).strip()[:400];hardware=str(item.get('hardware_id') or '').strip()[:400] or name
                            key=parent+'/peripheral/'+hashlib.sha256((kind+'|'+hardware).encode()).hexdigest()[:24]
                            if key==row['device']:row['asset_name']=kind+' · '+name;break
    return {'items':rows[:500],'has_more':len(rows)>500}

def authorize(store,body,actor):
    device=body.get('device')
    if body.get('confirm') is not True or not isinstance(device,str) or len(device)>100:raise ValueError('Confirma la autorización de esta detección.')
    parent=device.split('/peripheral/')[0]
    with store.db() as db:
        if not db.execute('SELECT 1 FROM ti_excluded_sources WHERE device=?',(device,)).fetchone():raise ValueError('La detección ya está autorizada o no existe.')
        if parent!=device and db.execute('SELECT 1 FROM ti_excluded_sources WHERE device=?',(parent,)).fetchone():raise ValueError('Primero autoriza la nueva detección de la PC de origen.')
        db.execute('DELETE FROM ti_excluded_sources WHERE device=?',(device,))
        db.execute('INSERT INTO ti_detection_authorizations VALUES(?,?,?,?)',(str(uuid.uuid4()),device,now(),actor))
        report=db.execute('SELECT payload,received FROM inventories WHERE device=?',(parent,)).fetchone()
        if report:
            from ti_audits import copy
            from peripherals import copy_assets
            payload=json.loads(report['payload']);copy(store,db,parent,payload,report['received']);copy_assets(store,db,parent,payload,report['received'])
        link=db.execute('SELECT asset_id,error FROM ti_audit_links WHERE device=?',(device,)).fetchone()
    return {'authorized':True,'asset_id':link['asset_id'] if link else None,'copy_error':link['error'] if link else ''}
