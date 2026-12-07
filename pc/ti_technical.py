"""Editable technical columns, legacy text migration and source normalization."""
from decimal import Decimal,InvalidOperation
import json
import unicodedata

FIELDS=[('cpu','CPU',False),('ram_type','Tipo RAM',False),('disk_type','Tipo disco',False),('disk_connection','Conexión disco',False),('os_name','Sistema',False),('os_version','Versión SO',False),('antivirus','Antivirus',False),('office_type','Office',False),('office_version','Versión Office',False),('ram_gb','RAM GB',True),('storage_gb','Almacenamiento GB',True)]
NUMERIC={key for key,_,numeric in FIELDS if numeric}
def capacity(value):
    if value is None or value=='':return None
    try:n=Decimal(str(value).replace(',','.'))
    except InvalidOperation:raise ValueError('Capacidad en GB inválida.') from None
    if not n.is_finite() or n<0 or n>100_000_000:raise ValueError('Capacidad en GB fuera de rango.')
    return float(n.quantize(Decimal('.01')))
def canonical(value):return ''.join(c for c in unicodedata.normalize('NFKD',value).casefold() if not unicodedata.combining(c)).strip()
ALIASES={canonical(label):key for key,label,_ in FIELDS}
ALIASES.update({'tipo de ram':'ram_type','tipo de disco':'disk_type','conexion de disco':'disk_connection','sistema operativo':'os_name','version de office':'office_version','version de so':'os_version'})
def split_legacy(value):
    parsed={};notes=[]
    for line in (value or '').splitlines():
        label,sep,data=line.partition(':');key=ALIASES.get(canonical(label)) if sep else None
        if not key:notes.append(line);continue
        data=data.strip()
        if key in NUMERIC:
            try:parsed[key]=capacity(data)
            except ValueError:notes.append(line)
        else:parsed[key]=data[:1000]
    return parsed,'\n'.join(notes).strip()
def from_summary(summary):
    result={}
    for source,dest in [('cpu','cpu'),('ram_types','ram_type'),('disk_types','disk_type'),('disk_connections','disk_connection'),('os','os_name'),('os_version','os_version'),('antivirus','antivirus'),('office_type','office_type'),('office_version','office_version')]:
        value=summary.get(source)
        if isinstance(value,(str,int,float)) and str(value).strip() and str(value).strip().casefold() not in ('no disponible','unknown','none'):
            result[dest]=str(value).strip()[:1000]
    for source,dest in [('ram_bytes','ram_gb'),('storage_bytes','storage_gb')]:
        try:
            raw=Decimal(str(summary.get(source)))
            if not raw.is_finite() or raw<0 or raw>Decimal(100000000)*1073741824:continue
            value=capacity(raw/Decimal(1073741824))
            if value is not None and value>0:result[dest]=value
        except (ValueError,TypeError,InvalidOperation):pass
    return result
def migrate(store):
    from ti_inventory import now
    with store.db() as db:
        columns={r['name'] for r in db.execute('PRAGMA table_info(ti_assets)')}
        for key,_,numeric in FIELDS:
            if key not in columns:db.execute('ALTER TABLE ti_assets ADD COLUMN '+key+(' REAL' if numeric else " TEXT NOT NULL DEFAULT ''"))
        db.execute('CREATE TABLE IF NOT EXISTS ti_module_migrations(key TEXT PRIMARY KEY)')
        if db.execute("SELECT 1 FROM ti_module_migrations WHERE key='technical_v1'").fetchone():return
        for row in list(db.execute('SELECT id FROM ti_assets')):
            old=store.row(db,row[0]);parsed,notes=split_legacy(old['specifications']);updates={}
            links=list(db.execute('SELECT * FROM ti_audit_links WHERE asset_id=? ORDER BY received DESC',(old['id'],)))
            fallback=from_summary(json.loads(links[0]['payload']).get('summary') or {}) if links else {}
            for key,_,numeric in FIELDS:
                value=parsed.get(key,fallback.get(key))
                if old.get(key) in ('',None) and value not in ('',None):updates[key]=value
            if parsed and notes!=old['specifications']:updates['specifications']=notes
            if updates:
                updates.update(version=old['version']+1,updated_at=now())
                db.execute('UPDATE ti_assets SET '+','.join(k+'=?' for k in updates)+' WHERE id=?',(*updates.values(),old['id']))
                store.event(db,old['id'],'Especificaciones separadas','Organización de datos existentes en rubros; se conserva el texto anterior en historial.','Sistema',old,store.row(db,old['id']))
            for link in links:
                baseline=json.loads(link['baseline'])
                if not baseline:continue
                base_fields,base_notes=split_legacy(baseline.get('specifications',''));source=from_summary(json.loads(link['payload']).get('summary') or {})
                baseline.update(source);baseline.update(base_fields)
                if base_fields:baseline['specifications']=base_notes
                db.execute('UPDATE ti_audit_links SET baseline=? WHERE device=?',(json.dumps(baseline,ensure_ascii=False),link['device']))
        db.execute("INSERT INTO ti_module_migrations VALUES('technical_v1')")
