"""Independent TI asset ledger. Only admin routes call this module.

All mutations are atomic, use immutable SKU, and append history. Native device
audits, print permissions and jobs are intentionally outside this ledger.
"""
from contextlib import contextmanager,nullcontext
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import io
import json
import re
import sqlite3
import unicodedata
import uuid
from ti_catalog import CATEGORIES, KINDS, STATES, CONNECTIONS, BRANCHES
from ti_technical import FIELDS,NUMERIC,capacity,split_legacy

def text(value, name, limit=200, required=False):
    if not isinstance(value,str):raise ValueError(f'{name}: se requiere texto.')
    value=unicodedata.normalize('NFKC',value).strip()
    if len(value)>limit or any(ord(c)<32 and c not in '\n\t' for c in value):raise ValueError(f'{name}: texto inválido o demasiado largo.')
    if required and not value:raise ValueError(f'{name}: dato requerido.')
    return value

def norm(value):return unicodedata.normalize('NFKC',value).casefold().strip()
def identity(value):return ''.join(c for c in norm(value) if c.isalnum()) or None
def number(value,name,low=1,high=1_000_000_000):
    if isinstance(value,bool) or not re.fullmatch(r'\d+',str(value)):raise ValueError(f'{name}: número inválido.')
    n=int(value)
    if not low<=n<=high:raise ValueError(f'{name}: fuera de rango.')
    return n
def money(value):
    try:n=Decimal(str(value))
    except InvalidOperation:raise ValueError('Costo inválido.') from None
    if not n.is_finite() or n<0 or n>Decimal('999999999.99') or n!=n.quantize(Decimal('.01')):raise ValueError('Costo: usa hasta dos decimales y un valor no negativo.')
    return int(n*100)
def day(value,name,required=False):
    value=text(value,name,10,required)
    if value:
        try:
            if date.fromisoformat(value).isoformat()!=value:raise ValueError()
        except ValueError:raise ValueError(f'{name}: fecha inválida (AAAA-MM-DD).') from None
    return value
def now():return datetime.now(timezone.utc).isoformat()

SELECT='''SELECT a.*,c.name AS category,c.code AS category_code,t.name AS equipment_type,t.code AS type_code,
 b.name AS brand,m.name AS model,s.name AS supplier,r.name AS branch,
 (SELECT next_review FROM ti_maintenance x WHERE x.asset_id=a.id ORDER BY service_date DESC,id DESC LIMIT 1) AS next_review
 FROM ti_assets a JOIN ti_categories c ON c.id=a.category_id JOIN ti_types t ON t.id=a.type_id
 JOIN ti_brands b ON b.id=a.brand_id JOIN ti_models m ON m.id=a.model_id
 LEFT JOIN ti_suppliers s ON s.id=a.supplier_id LEFT JOIN ti_branches r ON r.id=a.branch_id'''

class Inventory:
    def __init__(self,service):
        self.service=service
        with self.db() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS ti_peripheral_review(source TEXT PRIMARY KEY,device TEXT NOT NULL,payload TEXT NOT NULL,received REAL NOT NULL,decision TEXT NOT NULL DEFAULT 'pending',actor TEXT NOT NULL DEFAULT '',decided_at TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS ti_categories(id INTEGER PRIMARY KEY,code TEXT NOT NULL UNIQUE,name TEXT NOT NULL,name_key TEXT NOT NULL UNIQUE);
            CREATE TABLE IF NOT EXISTS ti_types(id INTEGER PRIMARY KEY,category_id INTEGER NOT NULL REFERENCES ti_categories(id),code TEXT NOT NULL,name TEXT NOT NULL,name_key TEXT NOT NULL,UNIQUE(category_id,code),UNIQUE(category_id,name_key));
            CREATE TABLE IF NOT EXISTS ti_brands(id INTEGER PRIMARY KEY,name TEXT NOT NULL,name_key TEXT NOT NULL UNIQUE);
            CREATE TABLE IF NOT EXISTS ti_models(id INTEGER PRIMARY KEY,brand_id INTEGER NOT NULL REFERENCES ti_brands(id),name TEXT NOT NULL,name_key TEXT NOT NULL,specifications TEXT NOT NULL DEFAULT '',UNIQUE(brand_id,name_key));
            CREATE TABLE IF NOT EXISTS ti_suppliers(id INTEGER PRIMARY KEY,name TEXT NOT NULL,name_key TEXT NOT NULL UNIQUE);
            CREATE TABLE IF NOT EXISTS ti_branches(id INTEGER PRIMARY KEY,name TEXT NOT NULL,name_key TEXT NOT NULL UNIQUE);
            CREATE TABLE IF NOT EXISTS ti_sequences(key TEXT PRIMARY KEY,value INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS ti_assets(
              id TEXT PRIMARY KEY,sku TEXT NOT NULL UNIQUE,patrimonial_id TEXT NOT NULL,patrimonial_key TEXT NOT NULL UNIQUE,
              category_id INTEGER NOT NULL REFERENCES ti_categories(id),type_id INTEGER NOT NULL REFERENCES ti_types(id),
              brand_id INTEGER NOT NULL REFERENCES ti_brands(id),model_id INTEGER NOT NULL REFERENCES ti_models(id),
              serial_number TEXT NOT NULL DEFAULT '',serial_key TEXT UNIQUE,kind TEXT NOT NULL,
              description TEXT NOT NULL DEFAULT '',specifications TEXT NOT NULL DEFAULT '',connection TEXT NOT NULL,
              purchase_date TEXT NOT NULL DEFAULT '',supplier_id INTEGER REFERENCES ti_suppliers(id),cost_cents INTEGER NOT NULL DEFAULT 0,
              warranty_until TEXT NOT NULL DEFAULT '',warranty_notes TEXT NOT NULL DEFAULT '',branch_id INTEGER REFERENCES ti_branches(id),
              area TEXT NOT NULL DEFAULT '',location TEXT NOT NULL DEFAULT '',responsible TEXT NOT NULL DEFAULT '',state TEXT NOT NULL,
              retired_at TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL,updated_at TEXT NOT NULL,version INTEGER NOT NULL DEFAULT 1);
            CREATE TABLE IF NOT EXISTS ti_events(id INTEGER PRIMARY KEY,asset_id TEXT NOT NULL REFERENCES ti_assets(id),action TEXT NOT NULL,reason TEXT NOT NULL,actor TEXT NOT NULL,created_at TEXT NOT NULL,before_json TEXT NOT NULL,after_json TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS ti_maintenance(id INTEGER PRIMARY KEY,asset_id TEXT NOT NULL REFERENCES ti_assets(id),kind TEXT NOT NULL,service_date TEXT NOT NULL,description TEXT NOT NULL,provider TEXT NOT NULL,cost_cents INTEGER NOT NULL,next_review TEXT NOT NULL,actor TEXT NOT NULL,created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS ti_audit_links(device TEXT PRIMARY KEY,asset_id TEXT REFERENCES ti_assets(id),received REAL NOT NULL,payload TEXT NOT NULL,baseline TEXT NOT NULL DEFAULT '{}',error TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS ti_sku_aliases(sku TEXT PRIMARY KEY,asset_id TEXT NOT NULL REFERENCES ti_assets(id));
            INSERT OR IGNORE INTO ti_sku_aliases SELECT sku,id FROM ti_assets;
            CREATE INDEX IF NOT EXISTS ti_asset_filters ON ti_assets(category_id,branch_id,state);
            CREATE INDEX IF NOT EXISTS ti_asset_history ON ti_events(asset_id,id);
            CREATE INDEX IF NOT EXISTS ti_asset_services ON ti_maintenance(asset_id,service_date);
            ''')
            for code,name,types in CATEGORIES:
                db.execute('INSERT OR IGNORE INTO ti_categories(code,name,name_key) VALUES(?,?,?)',(code,name,norm(name)))
                category=db.execute('SELECT id FROM ti_categories WHERE code=?',(code,)).fetchone()[0]
                for item in types.split('|'):
                    sub,name=item.split(':',1)
                    db.execute('INSERT OR IGNORE INTO ti_types(category_id,code,name,name_key) VALUES(?,?,?,?)',(category,sub,name,norm(name)))
            for branch in BRANCHES:self.named(db,'branches',branch)
        from ti_technical import migrate
        migrate(self)
        from ti_delete import initialize as initialize_deletion
        initialize_deletion(self)
        from ti_audits import sync
        sync(self)
        from ti_qr import initialize
        initialize(self)

    @contextmanager
    def db(self):
        try:
            with self.service.lock,self.service.db() as db:
                db.execute('PRAGMA foreign_keys=ON')
                db.execute('BEGIN IMMEDIATE')
                yield db
        except sqlite3.IntegrityError as e:
            raise ValueError('Registro duplicado o referencia inválida. Revisa SKU, serie, ID patrimonial y claves de catálogo.') from e

    def named(self,db,kind,name):
        if kind not in ('brands','suppliers','branches'):raise ValueError('Catálogo inválido.')
        name=text(name,'Nombre',120,True)
        table='ti_'+kind
        db.execute(f'INSERT OR IGNORE INTO {table}(name,name_key) VALUES(?,?)',(name,norm(name)))
        return db.execute(f'SELECT id FROM {table} WHERE name_key=?',(norm(name),)).fetchone()[0]

    def audits(self):
        data=self.service.inventory_list()
        with self.service.db() as db:
            links={r['device']:dict(r) for r in db.execute('SELECT device,asset_id,error FROM ti_audit_links')}
            excluded={r[0] for r in db.execute('SELECT device FROM ti_excluded_sources')}
        for item in data:
            link=links.get(item['id'],{});item['asset_id']=link.get('asset_id');item['copy_error']=link.get('error','')
            if item['id'] in excluded:item['copy_error']='Activo eliminado del inventario por Administrador; copia automática excluida.'
        return {'devices':data}

    def catalogs(self):
        with self.service.db() as db:
            result={k:[dict(r) for r in db.execute('SELECT * FROM ti_'+k+' ORDER BY name COLLATE NOCASE')] for k in ('categories','types','brands','models','suppliers','branches')}
        return dict(result,kinds=KINDS,states=STATES,connections=CONNECTIONS,technical_fields=[{'key':key,'label':label,'numeric':numeric} for key,label,numeric in FIELDS])

    def add_catalog(self,b):
        kind=b.get('catalog');name=text(b.get('name',''),'Nombre',120,True)
        with self.db() as db:
            if kind in ('brands','branches','suppliers'):
                if db.execute('SELECT 1 FROM ti_'+kind+' WHERE name_key=?',(norm(name),)).fetchone():raise ValueError('Ese nombre ya está registrado.')
                ident=self.named(db,kind,name)
            elif kind in ('categories','types'):
                code=text(b.get('code',''),'Clave',3,True).upper()
                if not re.fullmatch('[A-Z]{3}',code):raise ValueError('La clave debe tener tres letras A–Z.')
                if kind=='categories':cur=db.execute('INSERT INTO ti_categories(code,name,name_key) VALUES(?,?,?)',(code,name,norm(name)))
                else:
                    cat=number(b.get('category_id'),'Categoría')
                    cur=db.execute('INSERT INTO ti_types(category_id,code,name,name_key) VALUES(?,?,?,?)',(cat,code,name,norm(name)))
                ident=cur.lastrowid
            elif kind=='models':
                brand=number(b.get('brand_id'),'Marca');spec=text(b.get('specifications',''),'Especificaciones',8000)
                ident=db.execute('INSERT INTO ti_models(brand_id,name,name_key,specifications) VALUES(?,?,?,?)',(brand,name,norm(name),spec)).lastrowid
            else:raise ValueError('Catálogo inválido.')
        return {'id':ident}

    def next_number(self,db,key):
        db.execute('INSERT OR IGNORE INTO ti_sequences(key,value) VALUES(?,0)',(key,))
        db.execute('UPDATE ti_sequences SET value=value+1 WHERE key=?',(key,))
        return db.execute('SELECT value FROM ti_sequences WHERE key=?',(key,)).fetchone()[0]

    def fields(self,db,b):
        result={}
        for field,limit in [('description',2000),('specifications',8000),('area',120),('location',240),('responsible',120),('warranty_notes',1000)]:result[field]=text(b.get(field,''),field,limit)
        for key,choices in [('kind',KINDS),('connection',CONNECTIONS),('state',STATES)]:
            if b.get(key) not in choices:raise ValueError(f'{key}: selecciona una opción del catálogo.')
            result[key]=b[key]
        result['type_id']=number(b.get('type_id'),'Tipo');result['category_id']=number(b.get('category_id'),'Categoría')
        if not db.execute('SELECT 1 FROM ti_types WHERE id=? AND category_id=?',(result['type_id'],result['category_id'])).fetchone():raise ValueError('El tipo no pertenece a esa categoría.')
        result['brand_id']=number(b.get('brand_id'),'Marca');result['model_id']=number(b.get('model_id'),'Modelo')
        if not db.execute('SELECT 1 FROM ti_models WHERE id=? AND brand_id=?',(result['model_id'],result['brand_id'])).fetchone():raise ValueError('El modelo no pertenece a esa marca.')
        for key,table in [('branch_id','branches'),('supplier_id','suppliers')]:
            result[key]=number(b[key],key) if b.get(key) not in (None,'') else None
            if result[key] and not db.execute('SELECT 1 FROM ti_'+table+' WHERE id=?',(result[key],)).fetchone():raise ValueError(f'{key}: referencia inexistente.')
        result['purchase_date']=day(b.get('purchase_date',''),'Compra')
        result['warranty_until']=day(b.get('warranty_until',''),'Garantía')
        if result['purchase_date'] and result['warranty_until'] and result['warranty_until']<result['purchase_date']:raise ValueError('La garantía no puede terminar antes de la compra.')
        result['cost_cents']=money(b.get('cost','0'))
        parsed,notes=split_legacy(result['specifications'])
        if parsed:result['specifications']=notes
        for key,_,numeric in FIELDS:
            value=b[key] if key in b and b[key] not in ('',None) else parsed.get(key,b.get(key,None if numeric else ''))
            result[key]=capacity(value) if numeric else text(value,key,1000)
        return result

    def unit(self,b):
        serial=text(b.get('serial_number',''),'Serie',160);key=identity(serial)
        if serial and (not key or key in ('na','sserie','sinserie','none','noaplica','desconocido')):raise ValueError('Si el artículo no tiene serie, deja el campo vacío.')
        tag=text(b.get('patrimonial_id',''),'ID patrimonial',120)
        if tag and not identity(tag):raise ValueError('ID patrimonial inválido.')
        return dict(serial_number=serial,serial_key=key,patrimonial_id=tag,patrimonial_key=identity(tag))

    def event(self,db,asset_id,action,reason,actor,before,after):
        db.execute('INSERT INTO ti_events(asset_id,action,reason,actor,created_at,before_json,after_json) VALUES(?,?,?,?,?,?,?)',(asset_id,action,reason,actor,now(),json.dumps(before,ensure_ascii=False),json.dumps(after,ensure_ascii=False)))

    def row(self,db,ident):
        r=db.execute(SELECT+' WHERE a.id=?',(ident,)).fetchone()
        if not r:raise ValueError('Artículo inexistente.')
        return dict(r)

    def create(self,b,actor,db=None):
        units=b.get('units',[{k:b.get(k,'') for k in ('serial_number','patrimonial_id')}])
        if not isinstance(units,list) or not 1<=len(units)<=100 or not all(isinstance(u,dict) for u in units):raise ValueError('Captura de 1 a 100 unidades.')
        ids=[]
        with self.db() if db is None else nullcontext(db) as db:
            base=self.fields(db,b)
            if base['state']=='Baja':raise ValueError('Registra primero el artículo y usa Dar de baja para documentar el motivo.')
            codes=db.execute('SELECT c.code,t.code FROM ti_types t JOIN ti_categories c ON c.id=t.category_id WHERE t.id=?',(base['type_id'],)).fetchone()
            for unit in units:
                values=dict(base,**self.unit(unit));seq=self.next_number(db,'sku:'+str(base['type_id']))
                if seq>9999:raise ValueError('Se agotaron los consecutivos de cuatro dígitos para este tipo.')
                values['sku']=f'TI-{codes[0]}-{codes[1]}-{seq:04d}'
                if not values['patrimonial_id']:
                    while True:
                        tag='PAT-'+str(self.next_number(db,'patrimony')).zfill(6)
                        if not db.execute('SELECT 1 FROM ti_assets WHERE patrimonial_key=?',(identity(tag),)).fetchone():break
                    values['patrimonial_id']=tag;values['patrimonial_key']=identity(tag)
                ident=str(uuid.uuid4());values.update(id=ident,created_at=now(),updated_at=now())
                db.execute('INSERT INTO ti_assets('+','.join(values)+') VALUES('+','.join('?' for _ in values)+')',tuple(values.values()))
                db.execute('INSERT INTO ti_sku_aliases VALUES(?,?)',(values['sku'],ident))
                self.event(db,ident,'Alta','Registro de unidad',actor,{},self.row(db,ident));ids.append(ident)
        return {'ids':ids}

    def edit(self,b,actor,db=None):
        with (self.db() if db is None else nullcontext(db)) as db:
            old=self.row(db,b.get('id'));self.version(old,b)
            values=self.fields(db,{**{key:old[key] for key,_,_ in FIELDS},**b})
            if old['state']=='Inactivo' and values['state']!='Inactivo':
                from access_control import can_activate
                if not can_activate(db,actor):raise PermissionError('Solo Administrador o Superadministrador puede activar un equipo inactivo.')
            if old['state']=='Baja':raise ValueError('Un artículo dado de baja conserva su historial y no admite cambios.')
            if values['state']=='Baja':raise ValueError('Usa Dar de baja para registrar el motivo.')
            if (values['type_id'],values['category_id'])!=(old['type_id'],old['category_id']):
                codes=db.execute('SELECT c.code,t.code FROM ti_types t JOIN ti_categories c ON c.id=t.category_id WHERE t.id=?',(values['type_id'],)).fetchone()
                seq=self.next_number(db,'sku:'+str(values['type_id']))
                if seq>9999:raise ValueError('Consecutivo agotado para el tipo seleccionado.')
                values['sku']=f'TI-{codes[0]}-{codes[1]}-{seq:04d}'
                db.execute('INSERT INTO ti_sku_aliases VALUES(?,?)',(values['sku'],old['id']))
            values.update(self.unit(b))
            if not values['patrimonial_id']:raise ValueError('El ID patrimonial no puede quedar vacío al editar.')
            reason=text(b.get('reason',''),'Motivo del cambio',1000) or 'Edición de datos del equipo'
            values.update(updated_at=now(),version=old['version']+1)
            db.execute('UPDATE ti_assets SET '+','.join(k+'=?' for k in values)+' WHERE id=?',(*values.values(),old['id']))
            self.event(db,old['id'],'Edición',reason,actor,old,self.row(db,old['id']))
        return {'ok':True}

    def version(self,old,b):
        if number(b.get('version'),'Versión')!=old['version']:raise ValueError('Otro cambio fue guardado antes. Actualiza el artículo y vuelve a intentarlo.')

    def move(self,b,actor):
        reason=text(b.get('reason',''),'Motivo',1000,True);action=b.get('action')
        if action not in ('Asignación','Transferencia','Baja'):raise ValueError('Movimiento inválido.')
        with self.db() as db:
            old=self.row(db,b.get('id'));self.version(old,b)
            if old['state']=='Baja':raise ValueError('El artículo ya está dado de baja.')
            values={}
            if action=='Baja':
                values.update(state='Baja',retired_at=now())
                from ti_qr_lifecycle import suspend
                suspend(db,old['id'],actor)
            else:
                branch=number(b.get('branch_id'),'Sucursal')
                if not db.execute('SELECT 1 FROM ti_branches WHERE id=?',(branch,)).fetchone():raise ValueError('Sucursal inexistente.')
                if action=='Transferencia' and branch==old['branch_id']:raise ValueError('Elige una sucursal de destino diferente.')
                values.update(branch_id=branch,area=text(b.get('area',''),'Área',120),location=text(b.get('location',''),'Ubicación',240),responsible=text(b.get('responsible',''),'Responsable',120,action=='Asignación'))
            values.update(updated_at=now(),version=old['version']+1)
            db.execute('UPDATE ti_assets SET '+','.join(k+'=?' for k in values)+' WHERE id=?',(*values.values(),old['id']))
            self.event(db,old['id'],action,reason,actor,old,self.row(db,old['id']))
        return {'ok':True}

    def maintain(self,b,actor):
        kind=b.get('kind')
        if kind not in ('Preventivo','Correctivo'):raise ValueError('Selecciona mantenimiento preventivo o correctivo.')
        service_date=day(b.get('service_date',''),'Fecha de servicio',True);review=day(b.get('next_review',''),'Próxima revisión')
        if service_date>date.today().isoformat():raise ValueError('Un servicio realizado no puede tener fecha futura; usa Próxima revisión.')
        if review and review<service_date:raise ValueError('La próxima revisión no puede ser anterior al servicio.')
        description=text(b.get('description',''),'Servicio realizado',4000,True);provider=text(b.get('provider',''),'Proveedor / técnico',200,True);cost=money(b.get('cost','0'))
        with self.db() as db:
            old=self.row(db,b.get('id'));self.version(old,b)
            if old['state']=='Baja':raise ValueError('No se registran nuevos servicios en un artículo dado de baja.')
            ident=db.execute('INSERT INTO ti_maintenance(asset_id,kind,service_date,description,provider,cost_cents,next_review,actor,created_at) VALUES(?,?,?,?,?,?,?,?,?)',(old['id'],kind,service_date,description,provider,cost,review,actor,now())).lastrowid
            db.execute('UPDATE ti_assets SET version=version+1,updated_at=? WHERE id=?',(now(),old['id']))
            self.event(db,old['id'],'Mantenimiento',f'{kind}: {description}',actor,{},dict(db.execute('SELECT * FROM ti_maintenance WHERE id=?',(ident,)).fetchone()))
        return {'id':ident}

    def where(self,filters):
        clauses=[];params=[]
        if filters.get('_hide_inactive'):clauses.append("a.state<>'Inactivo'")
        for key,column in [('category_id','a.category_id'),('brand_id','a.brand_id'),('branch_id','a.branch_id')]:
            if filters.get(key):clauses.append(column+'=?');params.append(number(filters[key],key))
        for key in ('state','kind','responsible'):
            if filters.get(key):clauses.append('a.'+key+'=?');params.append(text(filters[key],key,120))
        if filters.get('q'):
            q=text(filters['q'],'Búsqueda',200).replace('\\','\\\\').replace('%','\\%').replace('_','\\_')
            clauses.append('('+' OR '.join(c+" LIKE ? ESCAPE '\\'" for c in ('a.sku','a.patrimonial_id','a.serial_number','a.description','b.name','m.name','a.responsible','a.area','a.location'))+" OR EXISTS(SELECT 1 FROM ti_sku_aliases z WHERE z.asset_id=a.id AND z.sku LIKE ? ESCAPE '\\')"+')');params+=['%'+q+'%']*10
        return (' WHERE '+' AND '.join(clauses) if clauses else ''),params

    def selection(self,filters):
        where,args=self.where(filters)
        with self.service.db() as db:
            items=[dict(r) for r in db.execute('SELECT id,sku FROM ('+SELECT+where+') ORDER BY sku LIMIT 50001',args)]
        if len(items)>50000:raise ValueError('Hay más de 50,000 unidades. Reduce los filtros para seleccionar por lotes.')
        return {'items':items,'total':len(items)}

    def listing(self,filters):
        where,args=self.where(filters);page=number(filters.get('page',1),'Página',1,1_000_000);size=50
        with self.service.db() as db:
            total=db.execute('SELECT count(*) FROM ('+SELECT+where+')',args).fetchone()[0]
            rows=[dict(r) for r in db.execute(SELECT+where+' ORDER BY a.created_at DESC,a.sku LIMIT ? OFFSET ?',(*args,size,(page-1)*size))]
            responsible=[r[0] for r in db.execute("SELECT DISTINCT responsible FROM ti_assets WHERE responsible<>'' ORDER BY responsible")]
        return dict(items=rows,total=total,page=page,page_size=size,responsibles=responsible)

    def detail(self,ident):
        with self.service.db() as db:
            asset=self.row(db,ident)
            events=[dict(r) for r in db.execute('SELECT * FROM ti_events WHERE asset_id=? ORDER BY id DESC',(ident,))]
            maintenance=[dict(r) for r in db.execute('SELECT * FROM ti_maintenance WHERE asset_id=? ORDER BY service_date DESC,id DESC',(ident,))]
        for e in events:e['before']=json.loads(e.pop('before_json'));e['after']=json.loads(e.pop('after_json'))
        with self.service.db() as db:
            sources=[dict(r) for r in db.execute('SELECT l.device,l.received,l.payload,l.error,d.name,d.enabled FROM ti_audit_links l LEFT JOIN devices d ON d.id=l.device WHERE l.asset_id=?',(ident,))]
        for item in sources:item['inventory']=json.loads(item.pop('payload'))
        return dict(asset=asset,events=events,maintenance=maintenance,sources=sources)

    def reports(self,filters):
        where,args=self.where(filters)
        with self.service.db() as db:
            groups={}
            for key,column in [('branch',"COALESCE(r.name,'Sin sucursal')"),('category','c.name'),('brand','b.name'),('state','a.state')]:
                groups[key]=[dict(row) for row in db.execute('SELECT '+column+' AS name,count(*) AS units,sum(a.cost_cents) AS cost_cents FROM '+SELECT.split('\n FROM ',1)[1]+where+' GROUP BY '+column+' ORDER BY '+column,args)]
            # Cost totals are in MXN; maintenance spend remains separate from acquisition.
            total=db.execute('SELECT count(*),COALESCE(sum(cost_cents),0) FROM ('+SELECT+where+')',args).fetchone()
        return dict(groups=groups,total=total[0],cost_cents=total[1],currency='MXN',generated_at=now())

    def excel(self,filters):
        from openpyxl import Workbook
        from openpyxl.styles import Font,PatternFill,Alignment
        where,args=self.where(filters)
        with self.service.db() as db:
            rows=[dict(r) for r in db.execute(SELECT+where+' ORDER BY a.sku LIMIT 50001',args)]
            if len(rows)>50000:raise ValueError('Exporta por filtros: límite de 50,000 artículos por archivo.')
            services=[dict(r) for r in db.execute('SELECT x.*,a.sku,a.patrimonial_id FROM ti_maintenance x JOIN ti_assets a ON a.id=x.asset_id WHERE x.asset_id IN (SELECT id FROM ('+SELECT+where+')) ORDER BY x.service_date,x.id LIMIT 200001',args)]
            events=[dict(r) for r in db.execute('SELECT x.*,a.sku FROM ti_events x JOIN ti_assets a ON a.id=x.asset_id WHERE x.asset_id IN (SELECT id FROM ('+SELECT+where+')) ORDER BY x.id LIMIT 200001',args)]
            if len(services)>200000 or len(events)>200000:raise ValueError('Demasiado historial; reduce los filtros de exportación.')
        wb=Workbook();wb.properties.creator='Área de TI GMP · sistemas@grupomipan.com';ws=wb.active;ws.title='Inventario TI'
        def append(sheet,values):
            sheet.append([re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',v)[:32767] if isinstance(v,str) else v for v in values])
            for cell in sheet[sheet.max_row]:
                if isinstance(cell.value,str):cell.data_type='s'
        columns=[('sku','SKU'),('patrimonial_id','ID patrimonial'),('category','Categoría'),('equipment_type','Tipo de equipo'),('kind','Clasificación'),('brand','Marca'),('model','Modelo'),('serial_number','Número de serie'),('description','Nombre del equipo'),('specifications','Notas técnicas'),('cpu', 'CPU'),('ram_type', 'Tipo RAM'),('disk_type', 'Tipo disco'),('disk_connection', 'Conexión disco'),('os_name', 'Sistema'),('os_version', 'Versión SO'),('antivirus', 'Antivirus'),('office_type', 'Office'),('office_version', 'Versión Office'),('ram_gb', 'RAM GB'),('storage_gb', 'Almacenamiento GB'),('connection','Conexión'),('purchase_date','Compra'),('branch','Sucursal'),('area','Área'),('location','Ubicación'),('responsible','Responsable'),('state','Estado'),('next_review','Próxima revisión'),('retired_at','Baja UTC'),('id','ID interno (no modificar)'),('version','Versión (no modificar)')]
        append(ws,[label for _,label in columns])
        for row in rows:row['cost']=row['cost_cents']/100;append(ws,[row.get(key,'') for key,_ in columns])
        ws.column_dimensions['AE'].hidden=True;ws.column_dimensions['AF'].hidden=True
        maintenance=wb.create_sheet('Mantenimientos');append(maintenance,['SKU','ID patrimonial','Tipo','Fecha','Servicio','Próxima revisión','Registrado por'])
        for r in services:append(maintenance,[r['sku'],r['patrimonial_id'],r['kind'],r['service_date'],r['description'],r['next_review'],r['actor']])
        history=wb.create_sheet('Movimientos');append(history,['SKU','Acción','Motivo','Administrador','Fecha UTC','Antes','Después'])
        def exported_snapshot(raw):
            value=json.loads(raw)
            hidden={'supplier','supplier_id','provider','cost','cost_cents','warranty_until','warranty_notes'}
            return json.dumps({k:v for k,v in value.items() if k not in hidden},ensure_ascii=False)
        for r in events:append(history,[r['sku'],r['action'],r['reason'],r['actor'],r['created_at'],exported_snapshot(r['before_json']),exported_snapshot(r['after_json'])])
        summary=wb.create_sheet('Reportes');append(summary,['Agrupación','Nombre','Unidades'])
        for group,values in self.reports(filters)['groups'].items():
            for item in values:append(summary,[group,item['name'],item['units']])
        alignment=Alignment(vertical='top',wrap_text=True)
        for sheet in wb:
            for row in sheet:
                for cell in row:cell.alignment=alignment
            sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
            for cell in sheet[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='123458')
            for col in sheet.columns:sheet.column_dimensions[col[0].column_letter].width=min(48,max(16,len(str(col[0].value or ''))+3))
        output=io.BytesIO();wb.save(output);return output.getvalue()
