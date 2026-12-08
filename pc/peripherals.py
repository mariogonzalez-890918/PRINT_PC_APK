"""Local Windows peripheral observations; PnP identifiers are never invented serials."""
import hashlib
import json
import re
import sqlite3
import uuid
from inventory_windows import identifier
from ti_inventory import norm,identity,now

def rows(raw,key):
    value=raw.get(key) or []
    return [value] if isinstance(value,dict) else [x for x in value if isinstance(x,dict)]
def edid(value):
    if isinstance(value,list):return ''.join(chr(int(n)) for n in value if isinstance(n,(int,float)) and 32<=n<=126).strip()
    return str(value or '').strip()
def normalize_peripherals(raw):
    result=[];seen=set()
    def add(kind,name,model='',manufacturer='',serial='',hardware='',connection='',source=''):
        values=[str(v or '').strip()[:400] for v in (kind,name,model,manufacturer,serial,hardware,connection,source)]
        kind,name,model,manufacturer,serial,hardware,connection,source=values
        if not name:return
        key=kind+'|'+(hardware or name)
        if key in seen:return
        seen.add(key);result.append(dict(kind=kind,name=name,model=model or name,manufacturer=manufacturer,serial_number=identifier(serial) or '',hardware_id=hardware,connection=connection,source=source))
    for m in rows(raw,'monitors'):
        if m.get('Active') is False:continue
        model=edid(m.get('UserFriendlyName')) or 'Monitor (modelo no reportado)'
        add('Monitor',model,model,edid(m.get('ManufacturerName')),edid(m.get('SerialNumberID')),m.get('InstanceName'),'Video','WmiMonitorID / EDID')
    for key,kind in [('mice','Mouse'),('keyboards','Teclado')]:
        for item in rows(raw,key):
            name=str(item.get('Name') or item.get('Description') or kind);hardware=str(item.get('PNPDeviceID') or '')
            if 'RDP_' in hardware.upper() or 'TERMINAL SERVER' in name.upper():continue
            add(kind,name,manufacturer=item.get('Manufacturer'),hardware=hardware,connection='USB' if hardware.upper().startswith(('USB','HID')) else 'Otra',source='WMI / controlador: fabricante y tipo pendientes de revisión')
    for item in rows(raw,'attached_printers'):
        name=str(item.get('Name') or '');driver=str(item.get('DriverName') or '');port=str(item.get('PortName') or '')
        if any(x in (name+' '+driver).upper() for x in ('PRINTER-TAB -','PRINT TO PDF','XPS','ONENOTE','EVERNOTE','RUSTDESK','PRINTHAND','FAX')) or port.upper().startswith(('FILE:','PORTPROMPT:')):continue
        add('Impresora',name,driver,hardware=item.get('PNPDeviceID') or port+'|'+driver,connection='Ethernet' if item.get('Network') or re.search(r'\d+\.\d+\.\d+\.\d+',port) else 'USB' if port.upper().startswith('USB') else 'Otra',source='Cola Windows; tipo físico, serie y ubicación requieren revisión')
    for item in rows(raw,'imaging'):
        service=str(item.get('Service') or '').lower();kind='Escáner' if 'scan' in service else 'Webcam'
        add(kind,item.get('Name'),manufacturer=item.get('Manufacturer'),hardware=item.get('PNPDeviceID'),connection='USB',source='PnP / controlador; revisar clasificación')
    return result[:150]

def copy_assets(store,db,device,payload,received):
    peripherals=payload.get('peripherals') or []
    if not isinstance(peripherals,list):return
    parent=db.execute('SELECT l.asset_id,d.name FROM ti_audit_links l JOIN devices d ON d.id=l.device WHERE l.device=?',(device,)).fetchone()
    if not parent or not parent['asset_id']:return
    parent_asset=store.row(db,parent['asset_id'])
    for item in peripherals[:150]:
        if not isinstance(item,dict) or item.get('kind') not in ('Monitor','Mouse','Teclado','Impresora','Escáner','Webcam'):continue
        def clean(key,default=''):return str(item.get(key) or default).strip()[:400]
        kind=clean('kind');name=clean('name',kind);hardware=clean('hardware_id') or name
        from peripheral_review import source_id,observe
        source=source_id(device,item)
        decision=observe(db,source,device,item,received)
        if db.execute('SELECT 1 FROM ti_excluded_sources WHERE device=?',(source,)).fetchone():continue
        prior=db.execute('SELECT * FROM ti_audit_links WHERE device=?',(source,)).fetchone()
        if prior and not prior['error'] and prior['received']>=received:continue
        if (not prior or not prior['asset_id']) and decision!='approved':continue
        db.execute('SAVEPOINT copy_peripheral')
        try:
            cat='IMP' if kind=='Impresora' else 'PER';code={'Monitor':'MON','Mouse':'MOU','Teclado':'TEC','Impresora':'GEN','Escáner':'ESC','Webcam':'WEB'}[kind]
            category=db.execute('SELECT id FROM ti_categories WHERE code=?',(cat,)).fetchone()[0]
            if code=='GEN':db.execute('INSERT OR IGNORE INTO ti_types(category_id,code,name,name_key) VALUES(?,?,?,?)',(category,code,'Impresora (tipo por confirmar)',norm('Impresora (tipo por confirmar)')))
            typ=db.execute('SELECT id FROM ti_types WHERE category_id=? AND code=?',(category,code)).fetchone()[0]
            manufacturer=clean('manufacturer','Por identificar')[:120];model=clean('model',name)[:120];brand=store.named(db,'brands',manufacturer)
            db.execute('INSERT OR IGNORE INTO ti_models(brand_id,name,name_key) VALUES(?,?,?)',(brand,model,norm(model)));model_id=db.execute('SELECT id FROM ti_models WHERE brand_id=? AND name_key=?',(brand,norm(model))).fetchone()[0]
            serial=identifier(clean('serial_number')) or '';serial=serial[:160]
            asset=store.row(db,prior['asset_id']) if prior and prior['asset_id'] else None;baseline=json.loads(prior['baseline']) if prior else {}
            if not asset and serial:
                found=db.execute('SELECT id,type_id FROM ti_assets WHERE serial_key=?',(identity(serial),)).fetchone()
                if found:
                    if found['type_id']!=typ:raise ValueError('Serie asociada a otro tipo de activo.')
                    asset=store.row(db,found['id']);baseline={}
            candidate=dict(description=kind+' · '+name,brand_id=brand,model_id=model_id,branch_id=parent_asset['branch_id'],area=parent_asset['area'],responsible=parent_asset['responsible'])
            if serial:candidate.update(serial_number=serial,serial_key=identity(serial))
            if not asset:
                seq=store.next_number(db,'sku:'+str(typ))
                if seq>9999:raise ValueError('Consecutivo agotado.')
                ident=str(uuid.uuid4());tag=''
                while not tag:
                    candidate_tag='PAT-'+str(store.next_number(db,'patrimony')).zfill(6)
                    if not db.execute('SELECT 1 FROM ti_assets WHERE patrimonial_key=?',(identity(candidate_tag),)).fetchone():tag=candidate_tag
                fields=dict(candidate,id=ident,sku=f'TI-{cat}-{code}-{seq:04d}',patrimonial_id=tag,patrimonial_key=identity(tag),category_id=category,type_id=typ,kind='Activo inventariable' if kind in ('Monitor','Impresora','Escáner') else 'Accesorio',connection=clean('connection') if clean('connection') in ('USB','Ethernet','Wi-Fi','Bluetooth','Serial','Paralelo','Interno','Mixta','Otra') else 'Otra',state='Operativo',specifications='Detectado en '+parent['name']+'. '+clean('source')+'\nIdentificador PnP/conexión (no es serie): '+hardware,created_at=now(),updated_at=now())
                db.execute('INSERT INTO ti_assets('+','.join(fields)+') VALUES('+','.join('?' for _ in fields)+')',tuple(fields.values()));db.execute('INSERT INTO ti_sku_aliases VALUES(?,?)',(fields['sku'],ident));asset=store.row(db,ident);baseline=candidate;store.event(db,ident,'Periférico detectado','Copia desde '+parent['name']+'; revisar información física.','Agente de auditoría',{},asset)
            elif asset['state']!='Baja':
                updates={k:v for k,v in candidate.items() if k in baseline and asset[k]==baseline[k] and asset[k]!=v}
                if any(k not in baseline or asset[k]!=baseline[k] for k in ('brand_id','model_id')):updates.pop('brand_id',None);updates.pop('model_id',None)
                if updates:
                    updates.update(updated_at=now(),version=asset['version']+1);db.execute('UPDATE ti_assets SET '+','.join(k+'=?' for k in updates)+' WHERE id=?',(*updates.values(),asset['id']));store.event(db,asset['id'],'Periférico actualizado','Se preservan correcciones manuales.','Agente de auditoría',asset,store.row(db,asset['id']));baseline.update({k:v for k,v in candidate.items() if k in updates})
            snapshot={'platform':'Windows','summary':{},'components':[{'category':kind,'data':item}],'source_device_name':parent['name'],'parent_device':device,'peripheral':True}
            db.execute('INSERT INTO ti_audit_links VALUES(?,?,?,?,?,?) ON CONFLICT(device) DO UPDATE SET asset_id=excluded.asset_id,received=excluded.received,payload=excluded.payload,baseline=excluded.baseline,error=excluded.error',(source,asset['id'],received,json.dumps(snapshot,ensure_ascii=False),json.dumps(baseline,ensure_ascii=False),''));db.execute('RELEASE copy_peripheral')
        except (ValueError,TypeError,sqlite3.IntegrityError):
            db.execute('ROLLBACK TO copy_peripheral');db.execute('RELEASE copy_peripheral')
            db.execute('INSERT INTO ti_audit_links(device,received,payload,error) VALUES(?,?,?,?) ON CONFLICT(device) DO UPDATE SET received=excluded.received,payload=excluded.payload,error=excluded.error',(source,received,json.dumps({'platform':'Windows','summary':{},'components':[{'category':kind,'data':item}],'source_device_name':parent['name'],'peripheral':True}), 'Periférico pendiente: revisar serie, tipo o consecutivo.'))
