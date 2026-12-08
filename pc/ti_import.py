"""Validated new-unit layout and atomic round-trip updates of exported assets."""
from datetime import date,datetime
import hashlib
import io
import json
import sqlite3
import uuid
import zipfile
from ti_inventory import norm,identity,now,text
from ti_technical import FIELDS

COLUMNS=[('category','Categoría'),('equipment_type','Tipo de equipo'),('brand','Marca'),('model','Modelo'),('serial_number','Número de serie'),('patrimonial_id','ID patrimonial'),('description','Nombre del equipo'),('kind','Clasificación'),('connection','Conexión'),('purchase_date','Fecha de compra'),('branch','Sucursal'),('area','Área'),('location','Ubicación'),('responsible','Usuario responsable'),('state','Estado')]+[(key,label) for key,label,_ in FIELDS]+[('specifications','Notas técnicas')]
MAX_ROWS=2000
EXPORT_EXTRA={"SKU":"sku","Compra":"purchase_date","Responsable":"responsible","Próxima revisión":"next_review","Baja UTC":"retired_at","ID interno (no modificar)":"id","Versión (no modificar)":"version"}

def template(store):
    from openpyxl import Workbook
    from openpyxl.styles import Font,PatternFill,Alignment
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.workbook.defined_name import DefinedName
    from openpyxl.utils import get_column_letter
    catalog=store.catalogs();wb=Workbook();ws=wb.active;ws.title='Importar';ws.append([label for _,label in COLUMNS]);ws.freeze_panes='H2';ws.auto_filter.ref=f'A1:AA{MAX_ROWS+1}'
    guide=wb.create_sheet('Instrucciones');instructions=[['PRINTER-TAB · Plantilla de importación de inventario'],['Una fila representa una unidad. Captura en Importar; no cambies sus encabezados.'],['Categoría, tipo, marca, modelo y nombre del equipo son obligatorios.'],['Marca/modelo/sucursal nuevos se proponen en la validación; categoría y tipo deben existir.'],['Serie e ID patrimonial se capturan como texto para conservar ceros. Si no hay serie, deja vacío.'],['ID patrimonial vacío genera uno automático. El SKU siempre se genera en el servidor.'],['Opcionales vacíos: clasificación Activo inventariable, conexión No aplica, estado En almacén.'],['Estados Activo/Inactivo disponibles también en la exportación editable. Inactivos no visibles para Auditor.'],['Puedes elegir En stock por asignarse. Baja no se importa; usa el movimiento de baja con Administrador.'],['RAM GB y Almacenamiento GB: números, por ejemplo 15.73 y 968.54; fecha AAAA-MM-DD.'],['Máximo 2,000 unidades por archivo. Solo .xlsx sin fórmulas, macros ni enlaces externos.'],['La vista previa no guarda datos. Corrige errores por fila y confirma para importar el lote completo.'],['Duplicados de serie/ID cancelan el lote; no se sobrescriben equipos existentes.'],['Proveedor, costo y condiciones de garantía no forman parte de este layout.']]
    for row in instructions:guide.append(row)
    lists=wb.create_sheet('Catalogos');types=[t['name'] for t in catalog['types']];data=[('Categorias',[x['name'] for x in catalog['categories']]),('Tipos',types),('Marcas',[x['name'] for x in catalog['brands']]),('Modelos',[x['name'] for x in catalog['models']]),('Sucursales',[x['name'] for x in catalog['branches']]),('Clasificaciones',catalog['kinds']),('Conexiones',catalog['connections']),('Estados',[x for x in catalog['states'] if x!='Baja'])]
    column_map={'category':'Categorias','equipment_type':'Tipos','brand':'Marcas','model':'Modelos','branch':'Sucursales','kind':'Clasificaciones','connection':'Conexiones','state':'Estados'}
    for col,(title,values) in enumerate(data,1):
        lists.cell(1,col,title)
        for r,value in enumerate(values or [''],2):lists.cell(r,col,value)
        letter=get_column_letter(col);wb.defined_names.add(DefinedName('TI_'+title,attr_text=f"'Catalogos'!${letter}$2:${letter}${max(2,len(values)+1)}"))
    for col,(key,label) in enumerate(COLUMNS,1):
        letter=get_column_letter(col);ws.column_dimensions[letter].width=32 if key in ('description','cpu','model','antivirus','office_type','office_version','specifications') else 23
        for r in range(2,MAX_ROWS+2):ws.cell(r,col).number_format='0.00' if key in ('ram_gb','storage_gb') else 'yyyy-mm-dd' if key=='purchase_date' else '@'
        if key in column_map:
            dv=DataValidation(type='list',formula1='=TI_'+column_map[key],allow_blank=True);dv.showErrorMessage=False;dv.showInputMessage=True;dv.promptTitle=label;dv.prompt='Elige del catálogo; el servidor validará al importar.';ws.add_data_validation(dv);dv.add(f'{letter}2:{letter}{MAX_ROWS+1}')
    example=wb.create_sheet('Ejemplo');example.append([label for _,label in COLUMNS]);values={'category':'Periféricos','equipment_type':'Mouse','brand':'Logitech','model':'M185','serial_number':'EJEMPLO-0001','description':'Mouse de recepción','kind':'Accesorio','connection':'USB','branch':'EJIDOS','area':'Recepción','responsible':'Nombre de ejemplo','state':'En stock por asignarse'};example.append([values.get(k,'') for k,_ in COLUMNS])
    for sheet in wb:
        for row in sheet:
            for cell in row:
                if isinstance(cell.value,str) and cell.value.startswith(('=','+','-','@')):cell.data_type='s'
        for cell in sheet[1]:cell.font=Font(bold=True,color='FFFFFF',size=11);cell.fill=PatternFill('solid',fgColor='123458')
        sheet.row_dimensions[1].height=32
    guide.column_dimensions['A'].width=125
    for row in guide:
        for cell in row:cell.alignment=Alignment(wrap_text=True,vertical='top')
    wb.properties.creator='Área de TI GMP · sistemas@grupomipan.com';out=io.BytesIO();wb.save(out);return out.getvalue()

def read_rows(content):
    from openpyxl import load_workbook
    if not content or len(content)>5*1024*1024:raise ValueError('Usa un .xlsx de hasta 5 MB.')
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            if len(archive.infolist())>256 or sum(i.file_size for i in archive.infolist())>32*1024*1024:raise ValueError('El archivo excede los límites de contenido.')
            for info in archive.infolist():
                name=info.filename.lower()
                if 'vbaproject' in name or 'externallinks' in name:raise ValueError('No se admiten macros ni enlaces externos.')
                if name.endswith('.xml') and any(x in archive.read(info).upper() for x in (b'<!DOCTYPE',b'<!ENTITY')):raise ValueError('Estructura XML no admitida.')
        wb=load_workbook(io.BytesIO(content),read_only=True,data_only=False,keep_links=False)
    except (zipfile.BadZipFile,KeyError,OSError) as e:raise ValueError('No se pudo leer el archivo Excel.') from e
    try:
        if 'Inventario TI' in wb.sheetnames:return read_export(wb['Inventario TI'])
        if 'Importar' not in wb.sheetnames:raise ValueError('Falta la hoja Importar. Descarga la plantilla.')
        ws=wb['Importar'];
        if not isinstance(ws.max_column,int) or ws.max_column>len(COLUMNS):raise ValueError('La hoja contiene columnas fuera de la plantilla.')
        if ws.max_row>MAX_ROWS+1:raise ValueError('El archivo tiene filas fuera del rango de 2,000 unidades. Usa otra plantilla o divide el lote.')
        headers=next(ws.iter_rows(min_row=1,max_row=1,values_only=True));expected=[label for _,label in COLUMNS]
        if list(headers[:len(expected)])!=expected or any(v is not None for v in headers[len(expected):]):raise ValueError('Encabezados distintos de la plantilla; descarga una nueva.')
        result=[]
        for index,row in enumerate(ws.iter_rows(min_row=2,max_col=len(COLUMNS)),2):
            if not any(c.value is not None and str(c.value).strip() for c in row):continue
            if len(result)>=MAX_ROWS:raise ValueError('Máximo 2,000 unidades por archivo.')
            values={}
            for cell,(key,label) in zip(row,COLUMNS):
                if cell.data_type=='f':raise ValueError(f'Fila {index}: no se admiten fórmulas.')
                value=cell.value
                if key in ('serial_number','patrimonial_id') and value is not None and not isinstance(value,str):raise ValueError(f'Fila {index}: {label} debe ser texto para conservar sus ceros.')
                if isinstance(value,(date,datetime)):value=value.isoformat()[:10]
                values[key]='' if value is None else str(value).strip()
            result.append((index,values))
        if not result:raise ValueError('No hay unidades capturadas en Importar.')
        return result
    finally:wb.close()

def process(store,content,actor,commit=False,expected_hash=''):
    digest=hashlib.sha256(content).hexdigest()
    if commit and expected_hash!=digest:raise ValueError('El archivo cambió después de validarlo. Valida otra vez.')
    rows=read_rows(content)
    if rows[0][1].get('_export'):return process_export(store,rows,actor,commit,digest)
    errors=[];prepared=[];serials=set();tags=set();additions=set()
    with store.db() as db:
        db.execute('SAVEPOINT import_inventory')
        for line,r in rows:
            try:
                cat=db.execute('SELECT * FROM ti_categories WHERE name_key=? OR code=?',(norm(r['category']),r['category'].upper())).fetchone()
                if not cat:raise ValueError('Categoría inexistente.')
                typ=db.execute('SELECT * FROM ti_types WHERE category_id=? AND (name_key=? OR code=?)',(cat['id'],norm(r['equipment_type']),r['equipment_type'].upper())).fetchone()
                if not typ:raise ValueError('El tipo no existe dentro de esa categoría.')
                for key in ('brand','model','description'):
                    if not r[key]:raise ValueError(f'Falta {dict(COLUMNS)[key]}.')
                if not db.execute('SELECT 1 FROM ti_brands WHERE name_key=?',(norm(r['brand']),)).fetchone():additions.add('Marca: '+r['brand'])
                brand=store.named(db,'brands',r['brand']);model=db.execute('SELECT id FROM ti_models WHERE brand_id=? AND name_key=?',(brand,norm(r['model']))).fetchone()
                if not model:
                    r['model']=text(r['model'],'Modelo',120,True)
                    additions.add('Modelo: '+r['brand']+' / '+r['model']);model_id=db.execute('INSERT INTO ti_models(brand_id,name,name_key) VALUES(?,?,?)',(brand,r['model'],norm(r['model']))).lastrowid
                else:model_id=model['id']
                branch=None
                if r['branch']:
                    if not db.execute('SELECT 1 FROM ti_branches WHERE name_key=?',(norm(r['branch']),)).fetchone():additions.add('Sucursal: '+r['branch'])
                    branch=store.named(db,'branches',r['branch'])
                b=dict(r,category_id=cat['id'],type_id=typ['id'],brand_id=brand,model_id=model_id,branch_id=branch,kind=r['kind'] or 'Activo inventariable',connection=r['connection'] or 'No aplica',state=r['state'] or 'En almacén',cost='0')
                if b['state']=='Baja':raise ValueError('Baja se registra mediante el movimiento del Administrador.')
                fields=store.fields(db,b);fields.update(store.unit(b))
                for key,seen,column,title in [('serial_key',serials,'serial_key','Serie'),('patrimonial_key',tags,'patrimonial_key','ID patrimonial')]:
                    value=fields[key]
                    if value and (value in seen or db.execute('SELECT 1 FROM ti_assets WHERE '+column+'=?',(value,)).fetchone()):raise ValueError(title+' duplicado en el archivo o en inventario.')
                    if value:seen.add(value)
                prepared.append((line,fields,cat['code'],typ['code']))
            except (ValueError,TypeError) as e:
                if len(errors)<100:errors.append({'row':line,'error':str(e)})
        result={'sha256':digest,'valid':not errors,'count':len(rows),'new_catalogs':sorted(additions),'errors':errors,'preview':[{'row':line,'name':r['description'],'branch':r['branch'],'serial':r['serial_number']} for line,r in rows[:20]],'imported':0}
        if errors or not commit:
            db.execute('ROLLBACK TO import_inventory');db.execute('RELEASE import_inventory');return result
        for line,values,category,typ in prepared:
            seq=store.next_number(db,'sku:'+str(values['type_id']))
            if seq>9999:raise ValueError('Consecutivos agotados; no se guardó ninguna unidad del lote.')
            values['sku']=f'TI-{category}-{typ}-{seq:04d}'
            if not values['patrimonial_id']:
                while True:
                    tag='PAT-'+str(store.next_number(db,'patrimony')).zfill(6)
                    if not db.execute('SELECT 1 FROM ti_assets WHERE patrimonial_key=?',(identity(tag),)).fetchone():break
                values.update(patrimonial_id=tag,patrimonial_key=identity(tag))
            ident=str(uuid.uuid4());values.update(id=ident,created_at=now(),updated_at=now())
            db.execute('INSERT INTO ti_assets('+','.join(values)+') VALUES('+','.join('?' for _ in values)+')',tuple(values.values()));db.execute('INSERT INTO ti_sku_aliases VALUES(?,?)',(values['sku'],ident));store.event(db,ident,'Importación Excel',f'Fila {line}, lote {digest[:12]}',actor,{},store.row(db,ident))
        db.execute('RELEASE import_inventory');result['imported']=len(prepared);return result


def read_export(ws):
    if ws.max_row>MAX_ROWS+1:raise ValueError('Importa hasta 2,000 unidades por lote; exporta usando filtros.')
    mapping={label:key for key,label in COLUMNS};mapping.update(EXPORT_EXTRA)
    headers=list(next(ws.iter_rows(min_row=1,max_row=1,values_only=True)))
    if len(headers)!=len(set(headers)) or any(h not in mapping for h in headers):raise ValueError('Encabezados del inventario modificados o desconocidos.')
    required={key for key,_ in COLUMNS}|{'sku','id','version','next_review','retired_at'}
    keys=[mapping[h] for h in headers]
    if not required.issubset(keys):raise ValueError('Exporta nuevamente el inventario para obtener sus identificadores y versión.')
    result=[]
    for line,cells in enumerate(ws.iter_rows(min_row=2,max_col=len(keys)),2):
        if not any(c.value is not None and str(c.value).strip() for c in cells):continue
        row={'_export':True}
        for key,cell in zip(keys,cells):
            if cell.data_type=='f':raise ValueError(f'Fila {line}: no se admiten fórmulas.')
            value=cell.value
            if key in ('serial_number','patrimonial_id','sku','id') and value is not None and not isinstance(value,str):raise ValueError(f'Fila {line}: los identificadores deben ser texto.')
            if isinstance(value,(date,datetime)):value=value.isoformat()[:10]
            row[key]='' if value is None else str(value).strip()
        result.append((line,row))
    if not result:raise ValueError('No hay unidades en Inventario TI.')
    return result


def process_export(store,rows,actor,commit,digest):
    errors=[];seen=set();updated=0;unchanged=0
    with store.db() as db:
        db.execute('SAVEPOINT excel_update')
        for line,r in rows:
            try:
                old=store.row(db,r['id'])
                if old['id'] in seen:raise ValueError('Equipo repetido en el archivo.')
                seen.add(old['id']);store.version(old,r)
                if r['sku']!=old['sku']:raise ValueError('No modifiques el SKU: identifica el equipo original.')
                for key in ('next_review','retired_at'):
                    if key in r and r[key]!=str(old.get(key) or ''):raise ValueError('Las bajas y revisiones se gestionan desde su historial, no desde Excel.')
                b=dict(old,cost=str(old['cost_cents']/100),reason='Actualización desde Excel, fila '+str(line)+', lote '+digest[:12])
                for key,_ in COLUMNS:
                    if key in r:b[key]=r[key]
                cat=db.execute('SELECT id FROM ti_categories WHERE name_key=?',(norm(r['category']),)).fetchone()
                if not cat:raise ValueError('Categoría inexistente.')
                typ=db.execute('SELECT id FROM ti_types WHERE category_id=? AND name_key=?',(cat[0],norm(r['equipment_type']))).fetchone()
                if not typ:raise ValueError('Tipo inexistente dentro de la categoría.')
                # Keep the existing SKU and QR; reclassification stays an explicit console action.
                if (cat[0],typ[0])!=(old['category_id'],old['type_id']):raise ValueError('Reclasifica categoría/tipo desde Ver / gestionar para conservar su historial de SKU.')
                brand=db.execute('SELECT id FROM ti_brands WHERE name_key=?',(norm(r['brand']),)).fetchone()
                if not brand:raise ValueError('Agrega primero la marca al catálogo desde la consola.')
                model=db.execute('SELECT id FROM ti_models WHERE brand_id=? AND name_key=?',(brand[0],norm(r['model']))).fetchone()
                if not model:raise ValueError('Agrega primero el modelo al catálogo desde la consola.')
                branch=db.execute('SELECT id FROM ti_branches WHERE name_key=?',(norm(r.get('branch','')),)).fetchone()
                if r.get('branch') and not branch:raise ValueError('Sucursal inexistente: agrégala al catálogo.')
                b.update(category_id=cat[0],type_id=typ[0],brand_id=brand[0],model_id=model[0],branch_id=branch[0] if branch else None)
                values=store.fields(db,b);values.update(store.unit(b))
                if all(old.get(k)==v for k,v in values.items()):unchanged+=1;continue
                store.edit(b,actor,db=db);updated+=1
            except (ValueError,TypeError,sqlite3.IntegrityError) as e:
                if len(errors)<100:errors.append({'row':line,'error':str(e) if not isinstance(e,sqlite3.IntegrityError) else 'Serie o ID patrimonial duplicado.'})
        result=dict(sha256=digest,valid=not errors,count=len(rows),new_catalogs=[],errors=errors,preview=[],imported=updated if commit and not errors else 0,updated=updated,unchanged=unchanged,mode='update')
        if errors or not commit:db.execute('ROLLBACK TO excel_update')
        db.execute('RELEASE excel_update')
        return result
