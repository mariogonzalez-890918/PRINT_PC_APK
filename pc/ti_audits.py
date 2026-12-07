"""Copy source audits into editable assets without overwriting manual changes."""
import json
import sqlite3
import uuid
from ti_inventory import identity, now, norm
from inventory_windows import identifier
from ti_technical import from_summary,FIELDS

UNKNOWN={'','no disponible','unknown','none','n/a','not available','default string','to be filled by o.e.m.','system serial number'}
def value(summary,key,limit=120):
    v=summary.get(key)
    if not isinstance(v,(str,int,float)):return ''
    v=str(v).strip()
    if norm(v) in UNKNOWN:return ''
    return ''.join(c for c in v if ord(c)>=32)[:limit]

def copy(store,db,device,payload,received):
    if db.execute('SELECT 1 FROM ti_excluded_sources WHERE device=?',(device,)).fetchone():return
    d=db.execute('SELECT * FROM devices WHERE id=?',(device,)).fetchone()
    if not d:return
    link=db.execute('SELECT * FROM ti_audit_links WHERE device=?',(device,)).fetchone()
    if link and not link['error'] and link['received']>=received:return
    # Audit reception must succeed even if the asset copy needs manual review.
    db.execute('SAVEPOINT ti_audit_copy')
    try:
        summary=payload.get('summary') or {}
        serial=identifier(value(summary,'serial_number',160)) or ''
        if identity(serial) in ('na','none','sinserie','0000','tobefilledbyoem','systemserialnumber'):serial=''
        brand=store.named(db,'brands',value(summary,'manufacturer') or 'Por identificar')
        model=value(summary,'model') or 'Por identificar'
        db.execute('INSERT OR IGNORE INTO ti_models(brand_id,name,name_key) VALUES(?,?,?)',(brand,model,norm(model)))
        model_id=db.execute('SELECT id FROM ti_models WHERE brand_id=? AND name_key=?',(brand,norm(model))).fetchone()[0]
        branch=store.named(db,'branches',d['branch']) if d['branch'] else None
        specs=[]
        for key,label in [('cpu','CPU'),('ram_types','Tipo RAM'),('disk_types','Tipo disco'),('disk_connections','Conexión disco'),('os','Sistema'),('os_version','Versión SO'),('service_tag','Service Tag'),('asset_tag','Asset Tag'),('antivirus','Antivirus'),('office_type','Office'),('office_version','Versión Office')]:
            v=value(summary,key,500)
            if v:specs.append(label+': '+v)
        for key,label in [('ram_bytes','RAM GB'),('storage_bytes','Almacenamiento GB')]:
            try:
                n=float(summary.get(key) or 0)
                if n>0:specs.append(label+': '+str(round(n/1073741824,2)))
            except (ValueError,TypeError,OverflowError):pass
        technical=from_summary(summary)
        notes=[line for line in specs if line.startswith(('Service Tag:','Asset Tag:'))]
        candidate=dict(brand_id=brand,model_id=model_id,description=d['name'][:2000],specifications='\n'.join(notes)[:8000],**technical)
        if serial:candidate.update(serial_number=serial,serial_key=identity(serial))
        if branch:candidate['branch_id']=branch
        for key in ('area','responsible'):
            if d[key]:candidate[key]=d[key][:120]
        asset=store.row(db,link['asset_id']) if link and link['asset_id'] else None
        baseline=json.loads(link['baseline']) if link else {}
        if not asset and serial:
            existing=db.execute('SELECT id FROM ti_assets WHERE serial_key=?',(identity(serial),)).fetchone()
            if existing:asset=store.row(db,existing[0]);baseline={} # Link a manually registered unit, preserving all its data.
        if not asset:
            subtype='TAB' if payload.get('platform')=='Android' else 'ESC'
            kind=db.execute("SELECT t.id,t.category_id FROM ti_types t JOIN ti_categories c ON c.id=t.category_id WHERE c.code='COM' AND t.code=?",(subtype,)).fetchone()
            ident=str(uuid.uuid4());seq=store.next_number(db,'sku:'+str(kind['id']))
            if seq>9999:raise ValueError('Sin consecutivos disponibles para la copia automática.')
            sku=f'TI-COM-{subtype}-{seq:04d}'
            while True:
                tag='PAT-'+str(store.next_number(db,'patrimony')).zfill(6)
                if not db.execute('SELECT 1 FROM ti_assets WHERE patrimonial_key=?',(identity(tag),)).fetchone():break
            fields=dict(candidate,id=ident,sku=sku,patrimonial_id=tag,patrimonial_key=identity(tag),category_id=kind['category_id'],type_id=kind['id'],kind='Activo inventariable',connection='No aplica',state='Operativo',created_at=now(),updated_at=now())
            db.execute('INSERT INTO ti_assets('+','.join(fields)+') VALUES('+','.join('?' for _ in fields)+')',tuple(fields.values()))
            db.execute('INSERT INTO ti_sku_aliases VALUES(?,?)',(sku,ident))
            store.event(db,ident,'Copia de auditoría','Alta automática desde '+d['name']+'; revisar categoría y tipo.', 'Agente de auditoría',{},store.row(db,ident))
            baseline=dict(candidate,serial_number=serial,serial_key=identity(serial),branch_id=branch,area=d['area'] or '',responsible=d['responsible'] or '');baseline.update({key:candidate.get(key,None if numeric else '') for key,_,numeric in FIELDS});asset=store.row(db,ident)
        else:
            if not value(summary,'manufacturer') or not value(summary,'model'):
                candidate.pop('brand_id',None);candidate.pop('model_id',None)
            if not notes:candidate.pop('specifications',None)
            updates={k:v for k,v in candidate.items() if k in baseline and asset[k]==baseline[k] and asset[k]!=v}
            # Brand/model and serial/key are indivisible pairs.
            for a,b in [('brand_id','model_id'),('serial_number','serial_key')]:
                if any(k not in baseline or asset[k]!=baseline[k] for k in (a,b)):
                    updates.pop(a,None);updates.pop(b,None)
            if asset['state']=='Baja':updates={}
            if updates:
                updates.update(updated_at=now(),version=asset['version']+1)
                db.execute('UPDATE ti_assets SET '+','.join(k+'=?' for k in updates)+' WHERE id=?',(*updates.values(),asset['id']))
                store.event(db,asset['id'],'Actualización de auditoría','Actualiza solo campos automáticos sin corrección manual.','Agente de auditoría',asset,store.row(db,asset['id']))
            # Keep the previous baseline for protected fields; the comparison continues to preserve manual edits.
            for k,v in candidate.items():
                if k in updates:baseline[k]=v
        db.execute('INSERT INTO ti_audit_links(device,asset_id,received,payload,baseline,error) VALUES(?,?,?,?,?,?) ON CONFLICT(device) DO UPDATE SET asset_id=excluded.asset_id,received=excluded.received,payload=excluded.payload,baseline=excluded.baseline,error=excluded.error',(device,asset['id'],received,json.dumps(payload,ensure_ascii=False),json.dumps(baseline,ensure_ascii=False),''))
        db.execute('RELEASE ti_audit_copy')
    except (ValueError,TypeError,sqlite3.IntegrityError):
        db.execute('ROLLBACK TO ti_audit_copy');db.execute('RELEASE ti_audit_copy')
        db.execute('INSERT INTO ti_audit_links(device,received,payload,error) VALUES(?,?,?,?) ON CONFLICT(device) DO UPDATE SET received=excluded.received,payload=excluded.payload,error=excluded.error',(device,received,json.dumps(payload,ensure_ascii=False),'La copia necesita revisión: datos inválidos, serie duplicada o consecutivo agotado. El reporte original se conserva.'))

def sync(store):
    with store.db() as db:
        rows=list(db.execute('SELECT device,received,payload FROM inventories ORDER BY received'))
        for r in rows:
            payload=json.loads(r['payload']);copy(store,db,r['device'],payload,r['received'])
            from peripherals import copy_assets
            copy_assets(store,db,r['device'],payload,r['received'])
