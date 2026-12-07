"""Managed modern-Windows updates from this project's fixed HTTPS release origin.

The enrollment server may request a version, never supply executable URLs or hashes.
Clients independently resolve GitHub's HTTPS release metadata and verify SHA256.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
import urllib.error
import platform
import uuid
from version import VERSION

REPO='mariogonzalez-890918/PRINT_PC_APK'
MAX_PACKAGE=100*1024*1024
def version(value):
    if not isinstance(value,str) or not re.fullmatch(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)',value):raise ValueError('Versión inválida: usa 0.8.0 o una versión estable posterior.')
    return tuple(map(int,value.split('.')))
def initialize(service):
    with service.db() as db:db.executescript('''
    CREATE TABLE IF NOT EXISTS device_versions(device TEXT PRIMARY KEY,version TEXT,architecture TEXT,capable INTEGER,server_host INTEGER,seen REAL);
    CREATE TABLE IF NOT EXISTS managed_updates(id TEXT PRIMARY KEY,device TEXT,version TEXT,status TEXT,message TEXT,created REAL,updated REAL);
    ''')
    with service.db() as db:
        if 'os_name' not in [r[1] for r in db.execute('PRAGMA table_info(device_versions)')]:db.execute("ALTER TABLE device_versions ADD COLUMN os_name TEXT NOT NULL DEFAULT ''")
def report_version(service,device,body):
    if 'app_version' not in body:return
    v=body.get('app_version');version(v);arch=body.get('architecture')
    if arch not in ('x64','x86'):raise ValueError('Arquitectura inválida.')
    capable=body.get('update_capable') is True;server_host=body.get('server_host') is True
    with service.lock,service.db() as db:
        db.execute('INSERT INTO device_versions(device,version,architecture,capable,server_host,seen,os_name) VALUES(?,?,?,?,?,?,?) ON CONFLICT(device) DO UPDATE SET version=excluded.version,architecture=excluded.architecture,capable=excluded.capable,server_host=excluded.server_host,seen=excluded.seen,os_name=excluded.os_name',(device,v,arch,int(capable),int(server_host),time.time(),str(body.get('os_name',''))[:120]))
        for task in db.execute("SELECT id,version FROM managed_updates WHERE device=? AND status NOT IN ('completed','error')",(device,)):
            if version(v)>=version(task['version']):db.execute("UPDATE managed_updates SET status='completed',message='Nueva versión confirmada por el agente',updated=? WHERE id=?",(time.time(),task['id']))
def pending(service,device):
    with service.db() as db:r=db.execute("SELECT id,version,status FROM managed_updates WHERE device=? AND status NOT IN ('completed','error') ORDER BY created DESC LIMIT 1",(device,)).fetchone()
    return dict(r) if r else None
def status(service,device,b):
    state=b.get('status')
    if state not in ('downloading','deferred','ready','installing','error'):raise ValueError('Estado de actualización inválido.')
    message=str(b.get('message',''))[:400]
    with service.lock,service.db() as db:
        r=db.execute('SELECT * FROM managed_updates WHERE id=? AND device=?',(b.get('id'),device)).fetchone()
        if not r:raise PermissionError('Actualización ajena o inexistente.')
        if r['status']=='completed':return {'ok':True}
        db.execute('UPDATE managed_updates SET status=?,message=?,updated=? WHERE id=?',(state,message,time.time(),r['id']))
    return {'ok':True}
def fleet(service):
    with service.db() as db:
        rows=[dict(r) for r in db.execute('''SELECT d.id,d.name,d.branch,d.enabled,d.seen,v.version,v.architecture,v.capable,v.server_host,v.os_name,
        (SELECT status FROM managed_updates u WHERE u.device=d.id ORDER BY created DESC LIMIT 1) AS update_status,
        (SELECT message FROM managed_updates u WHERE u.device=d.id ORDER BY created DESC LIMIT 1) AS update_message
        FROM devices d LEFT JOIN device_versions v ON v.device=d.id WHERE d.role='pc' ORDER BY d.branch,d.name''')]
    return {'version':VERSION,'devices':rows,'releases':'https://github.com/'+REPO+'/releases','bootstrap_required':'Los clientes anteriores a 0.8.0 necesitan primero instalación manual; XP/Windows 7 usan su edición legacy.'}
class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        p=urllib.parse.urlsplit(newurl)
        if p.scheme!='https' or p.hostname not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):raise ValueError('Redirección de paquete no autorizada.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def release_assets(v):
    version(v)
    req=urllib.request.Request('https://api.github.com/repos/'+REPO+'/releases/tags/v'+v,headers={'User-Agent':'PRINTER-TAB-managed-update','Accept':'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(req,timeout=30) as r:raw=r.read(1024*1024+1)
    except (urllib.error.URLError,TimeoutError) as error:raise ValueError('No se pudo consultar la versión oficial en GitHub. Comprueba que esté publicada y que exista conexión HTTPS.') from error
    if len(raw)>1024*1024:raise ValueError('Metadatos de versión demasiado grandes.')
    data=json.loads(raw)
    if data.get('draft') or data.get('prerelease') or data.get('tag_name')!='v'+v:raise ValueError('Solo versiones estables publicadas.')
    return data.get('assets',[])
def package(assets,v,arch):
    if arch not in ('x64','x86'):raise ValueError('Arquitectura no admitida.')
    name='PRINTER-TAB-Instalador-'+v+('-x86' if arch=='x86' else '')+'.exe'
    item=next((a for a in assets if a.get('name')==name),None)
    expected='https://github.com/'+REPO+'/releases/download/v'+v+'/'+name
    if not item or item.get('browser_download_url')!=expected or item.get('state')!='uploaded' or not re.fullmatch('sha256:[0-9a-f]{64}',item.get('digest','')) or not isinstance(item.get('size'),int) or not 0<item['size']<=MAX_PACKAGE:raise ValueError('Paquete oficial incompleto o no válido para '+arch+'.')
    return item
def schedule(service,b):
    ids=b.get('devices');target=b.get('version');version(target)
    if not isinstance(ids,list) or not 1<=len(ids)<=1000 or not all(isinstance(i,str) for i in ids):raise ValueError('Selecciona de 1 a 1,000 PCs.')
    assets=release_assets(target);created=0;skipped=[]
    with service.lock,service.db() as db:
        for device in dict.fromkeys(ids):
            row=db.execute('SELECT d.name,d.enabled,v.* FROM devices d LEFT JOIN device_versions v ON v.device=d.id WHERE d.id=? AND d.role=?',(device,'pc')).fetchone()
            if not row:raise ValueError('PC inexistente.')
            if not row['enabled'] or not row['capable'] or row['server_host']:
                skipped.append(row['name']+': requiere instalación inicial/manual o es servidor.');continue
            if version(row['version'])>=version(target):skipped.append(row['name']+': ya está en esa versión o una posterior.');continue
            package(assets,target,row['architecture'])
            if db.execute("SELECT 1 FROM managed_updates WHERE device=? AND status NOT IN ('completed','error')",(device,)).fetchone():skipped.append(row['name']+': ya tiene una actualización pendiente.');continue
            db.execute('INSERT INTO managed_updates VALUES(?,?,?,?,?,?,?)',(str(uuid.uuid4()),device,target,'queued','Esperando conexión del agente',time.time(),time.time()));created+=1
    return {'scheduled':created,'skipped':skipped}
def heartbeat(home):
    home=Path(home)
    return {'app_version':VERSION,'architecture':'x64' if sys.maxsize>2**32 else 'x86','update_capable':os.name=='nt','server_host':(home.parent/'hub/hub.sqlite3').exists(),'os_name':platform.platform()}
def stage(home,config,task):
    from agent import atomic_json
    version(task.get('version'))
    if version(task['version'])<=version(VERSION):raise ValueError('No se permiten versiones anteriores o iguales.')
    if not re.fullmatch('[0-9a-f-]{36}',task.get('id','')):raise ValueError('ID de actualización inválido.')
    arch='x64' if sys.maxsize>2**32 else 'x86';item=package(release_assets(task['version']),task['version'],arch)
    directory=Path(home).parent/'updates'/task['id'];directory.mkdir(parents=True,exist_ok=True);destination=directory/'installer.exe';temp=directory/'installer.part';digest=hashlib.sha256();count=0
    try:
        req=urllib.request.Request(item['browser_download_url'],headers={'User-Agent':'PRINTER-TAB-managed-update'})
        with urllib.request.build_opener(SafeRedirect()).open(req,timeout=60) as r,temp.open('wb') as output:
            while True:
                block=r.read(1024*1024)
                if not block:break
                count+=len(block)
                if count>item['size'] or count>MAX_PACKAGE:raise ValueError('Paquete mayor que su tamaño oficial.')
                digest.update(block);output.write(block)
        if count!=item['size'] or 'sha256:'+digest.hexdigest()!=item['digest']:raise ValueError('El paquete no coincide con el SHA256 oficial de GitHub.')
        os.replace(temp,destination)
        return {'id':task['id'],'version':task['version'],'installer':str(destination.resolve()),'sha256':digest.hexdigest(),'server_id':config.get('server_id'),'ready':False}
    finally:temp.unlink(missing_ok=True)
def safe_to_apply(home):
    home=Path(home)
    if (home.parent/'hub/hub.sqlite3').exists():return False,'El servidor se actualiza manualmente.'
    if (home/'inflight.json').exists() or (home.parent/'sender/pending.json').exists():return False,'Esperando confirmar trabajos de impresión.'
    queue=home/'windows/jobs.sqlite3'
    if queue.exists():
        db=sqlite3.connect(queue,timeout=3)
        try:
            if db.execute("SELECT count(*) FROM jobs WHERE state NOT IN ('completed','failed','cancelled')").fetchone()[0]:return False,'Esperando trabajos de las colas Windows.'
        finally:db.close()
    return True,''
def ready(home):
    home=Path(home);path=home/'update-ready.json'
    if not path.exists():return {'ready':False}
    data=json.loads(path.read_text('utf-8'));config=json.loads((home/'agent.json').read_text('utf-8'))
    if not data.get('ready') or data.get('server_id')!=config.get('server_id'):return {'ready':False}
    if version(data['version'])<=version(VERSION):return {'ready':False}
    installer=Path(data['installer']).resolve();root=(home.parent/'updates').resolve()
    if root not in installer.parents or installer.name!='installer.exe' or installer.is_symlink():raise ValueError('Ruta de actualización inválida.')
    if hashlib.sha256(installer.read_bytes()).hexdigest()!=data['sha256']:raise ValueError('El paquete preparado fue modificado.')
    allowed,message=safe_to_apply(home)
    return dict(data,ready=allowed,message=message)
