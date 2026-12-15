"""Verified migration and supervised maintenance module. Production source is never changed."""
from contextlib import closing
import atexit
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess
import threading
import time
import uuid
import urllib.request

TABLES=('User','Asset','ServiceOrder','DocumentVersion','Signature','ServiceEvidence','AuditLog')

def atomic(path,value):
    path=Path(path);temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:temp.write_text(json.dumps(value,ensure_ascii=False),encoding='utf-8');os.replace(temp,path)
    finally:temp.unlink(missing_ok=True)

def source_folder(value):
    folder=Path(value).expanduser().resolve()
    if (folder/'servicios.sqlite').is_file():folder=folder.parent
    if not (folder/'data'/'servicios.sqlite').is_file():raise ValueError('Selecciona Datos-ServiciosMiPan o su subcarpeta data. No se creará una base vacía.')
    return folder

def stopped(folder):
    lock=folder/'.servidor.lock'
    if lock.exists():
        try:pid=int(lock.read_text().strip())
        except (ValueError,OSError):raise ValueError('El bloqueo del servidor anterior no es válido. Revisa su ventana antes de migrar.') from None
        if os.name=='nt':
            import ctypes
            kernel=ctypes.WinDLL('kernel32',use_last_error=True)
            kernel.OpenProcess.restype=ctypes.c_void_p
            handle=kernel.OpenProcess(0x1000,False,pid)
            if not handle:
                if ctypes.get_last_error()==87:return
                raise ValueError('No se pudo comprobar el proceso anterior. Cierra Servicios antes de migrar.')
            try:
                code=ctypes.c_ulong()
                if not kernel.GetExitCodeProcess(ctypes.c_void_p(handle),ctypes.byref(code)):raise ValueError('No se pudo comprobar el servidor anterior.')
                if code.value!=259:return
            finally:kernel.CloseHandle(ctypes.c_void_p(handle))
            raise ValueError('Servicios sigue abierto. Cierra su EXE del 8090 antes de migrar.')
        try:os.kill(pid,0)
        except ProcessLookupError:return
        except OSError:raise ValueError('No se pudo comprobar que Servicios esté detenido. Cierra su EXE antes de migrar.') from None
        raise ValueError('Servicios sigue abierto. Descarga su respaldo y cierra el EXE del 8090 antes de validar la migración.')

def digest_file(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def manifest(folder):
    root=folder/'data';files={};total=0
    for p in sorted(root.rglob('*')):
        if p.is_symlink() or (hasattr(p,'is_junction') and p.is_junction()):raise ValueError('Los datos contienen enlaces de archivos; usa una copia local completa.')
        if not p.is_file():continue
        if p.name in ('servicios.sqlite-shm','servicios.sqlite-wal'):continue
        rel=p.relative_to(root).as_posix();files[rel]=digest_file(p);total+=p.stat().st_size
    return files,total

def inspect(value):
    folder=source_folder(value);stopped(folder)
    key=folder/'data'/'.clave-servidor'
    if not key.is_file():raise ValueError('Falta la clave original .clave-servidor. Abre «Recuperar clave original» para buscarla en la configuración anterior o recuperarla de un respaldo, conservando esta base.')
    if key.stat().st_size!=32:raise ValueError('El archivo .clave-servidor está incompleto. Conserva el archivo y revisa su copia original; no se reemplazará automáticamente.')
    with closing(sqlite3.connect((folder/'data'/'servicios.sqlite').as_uri()+'?mode=ro',uri=True)) as db:
        if db.execute('PRAGMA user_version').fetchone()[0]!=1 or db.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise ValueError('La base de Servicios no es compatible o está dañada.')
        if db.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Hay relaciones incompletas en Servicios. Se conserva el origen para revisión.')
        names={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not set(TABLES)<=names:raise ValueError('No es una base completa de Hojas de servicio.')
        counts={name:db.execute('SELECT COUNT(*) FROM "'+name+'"').fetchone()[0] for name in TABLES}
        # Stored PDFs and evidence must exist and retain their own recorded hashes.
        for table in ('DocumentVersion','ServiceEvidence'):
            cols={r[1] for r in db.execute('PRAGMA table_info("'+table+'")')}
            pathcol,hashcol=('pdfPath','pdfHash') if table=='DocumentVersion' else ('path','sha256')
            if {pathcol,hashcol}<=cols:
                for rel,expected in db.execute('SELECT "'+pathcol+'","'+hashcol+'" FROM "'+table+'" WHERE "'+pathcol+'" IS NOT NULL'):
                    p=(folder/'data'/str(rel)).resolve()
                    if not p.is_relative_to((folder/'data').resolve()) or not p.is_file():raise ValueError('Falta un PDF o evidencia. Recupera la carpeta completa antes de migrar.')
                    if expected and digest_file(p)!=expected:raise ValueError('Un PDF o evidencia no coincide con su huella guardada.')
        # Include committed WAL contents in review identity even before checkpoint.
        tables=sorted(n for n in names if not n.startswith('sqlite_'))
        ledger=hashlib.sha256()
        for name in tables:
            ledger.update(name.encode());rows=sorted(repr(r) for r in db.execute('SELECT * FROM "'+name.replace('"','""')+'"'))
            for row in rows:ledger.update(row.encode())
    files,total=manifest(folder)
    fingerprint=hashlib.sha256(json.dumps([ledger.hexdigest(),files],sort_keys=True).encode()).hexdigest()
    return dict(path=str(folder),counts=counts,files=files,bytes=total,fingerprint=fingerprint,ledger=ledger.hexdigest())

def migrate(home,value,fingerprint,confirmation):
    if confirmation!='MIGRAR':raise ValueError('Escribe MIGRAR para confirmar la copia verificada.')
    home=Path(home);target=home.parent/'services';config=home/'services-module.json'
    if target.exists() or config.exists():raise ValueError('Ya existe una migración. Se conserva sin sobrescribirla.')
    before=inspect(value)
    if before['fingerprint']!=fingerprint:raise ValueError('Los datos cambiaron desde la vista previa. Valida de nuevo antes de migrar.')
    source=Path(before['path']);stage=home.parent/('services-migrating-'+uuid.uuid4().hex)
    if stage.is_relative_to(source) or target==source:raise ValueError('El destino debe estar fuera de los datos originales.')
    if shutil.disk_usage(home).free<before['bytes']*2+64*1024*1024:raise ValueError('No hay espacio suficiente para conservar y verificar una copia completa.')
    try:
        (stage/'data').mkdir(parents=True)
        with closing(sqlite3.connect((source/'data'/'servicios.sqlite').as_uri()+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(stage/'data'/'servicios.sqlite')) as dst:src.backup(dst)
        for rel,digest in before['files'].items():
            if rel=='servicios.sqlite':continue
            dest=stage/'data'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/'data'/rel,dest)
            if digest_file(dest)!=digest:raise ValueError('La copia de un archivo no coincide. El origen se conserva.')
        copied=inspect(stage);after=inspect(source)
        if after['fingerprint']!=fingerprint or copied['counts']!=before['counts'] or copied['ledger']!=before['ledger']:raise ValueError('Los datos cambiaron durante la copia. Se detuvo la migración.')
        for rel,expected in before['files'].items():
            if rel!='servicios.sqlite' and copied['files'].get(rel)!=expected:raise ValueError('No se conservaron todos los archivos.')
        report={k:v for k,v in before.items() if k!='files'};report.update(destination=str(target),migrated_at=time.time(),file_count=len(before['files']))
        atomic(stage/'migration-report.json',report);os.replace(stage,target)
        atomic(config,dict(path=str(target),source=str(source),verified=True))
        return report
    finally:
        if stage.exists() and stage.is_relative_to(home.parent) and stage.name.startswith('services-migrating-'):shutil.rmtree(stage)

class Manager:
    def __init__(self,service,app=None):
        self.service=service;self.app=Path(app) if app else Path(__file__).resolve().parents[1]/'maintenance';self.process=None;self.port=None;self.lock=threading.RLock();self.error='';self.urls=[];self.stopping=False
        atexit.register(self.stop)
    def status(self):
        config=self.service.home/'services-module.json'
        running=bool(self.process and self.process.poll() is None)
        return dict(configured=config.exists(),running=running,path='/servicios/',error=self.error or ('Servicios no está iniciado. Pulsa Iniciar Servicios.' if config.exists() and not running else ''))
    def start(self,urls):
        with self.lock:
            if self.process and self.process.poll() is None:return
            config=self.service.home/'services-module.json'
            if not config.exists():return
            folder=Path(json.loads(config.read_text('utf-8'))['path']);self.urls=urls
            node=self.app/'runtime'/'node.exe'
            if not node.is_file():raise ValueError('Falta el módulo integrado. Instala la edición servidor x64.')
            with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
            if port==8090:raise ValueError('No se utilizará el puerto 8090. Intenta iniciar de nuevo.')
            from service_bridge import key
            from urllib.parse import urlsplit
            env=dict(os.environ,GMP_HOME=str(folder),GMP_MANAGED='1',GMP_SUPERVISED='1',GMP_NO_BROWSER='1',PT_UNIFIED_KEY=key(self.service,True),PT_UNIFIED_ID=self.service.server_id(),PT_INTERNAL_PORT=str(port),PT_PUBLIC_URLS=json.dumps(urls),PT_PARENT_PID=str(os.getpid()),PRINTER_TAB_URL='http://127.0.0.1:'+str(urlsplit(urls[0]).port or 8765))
            self.process=subprocess.Popen([str(node),'--disable-warning=ExperimentalWarning','portable/entry.mjs'],cwd=self.app,env=env,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.port=port;self.error=''
            with self.service.db() as db:db.execute("INSERT OR REPLACE INTO branding VALUES('maintenance_bridge_services_port',?)",(str(port),))
            self.stopping=False
            child=self.process
            def watch():
                code=child.wait()
                if child.stdin:child.stdin.close()
                if self.stopping or self.process is not child:return
                if code==75:
                    try:self.start(self.urls)
                    except Exception:self.error='No se pudo reiniciar Servicios después de restaurar. Los datos se conservaron.'
                else:self.error='Servicios se detuvo (código '+str(code)+'). Revisa la carpeta migrada y pulsa Iniciar Servicios.'
            threading.Thread(target=watch,daemon=True).start()
    def stop(self):
        with self.lock:
            self.stopping=True;p=self.process
            if p and p.poll() is None:
                try:p.stdin.write(b'shutdown\n');p.stdin.flush();p.wait(timeout=20)
                except (OSError,subprocess.TimeoutExpired):p.terminate();p.wait(timeout=5)
            if p and p.stdin:p.stdin.close()
            self.process=None;self.port=None

def manager(service):
    if not hasattr(service,'services_manager'):service.services_manager=Manager(service)
    return service.services_manager

def public_urls(handler):
    from socket import getaddrinfo,gethostname,AF_INET
    port=handler.server.server_port
    hosts={'127.0.0.1','localhost'}
    try:hosts.update(a[4][0] for a in getaddrinfo(gethostname(),None,AF_INET))
    except OSError:pass
    # Match the Services module's local-interface origin policy.
    import re
    hosts={h for h in hosts if h in ('127.0.0.1','localhost','192.178.0.220') or re.match(r'^(10\.|192\.168\.|26\.|172\.(1[6-9]|2\d|3[01])\.|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.)',h)}
    ordered=[h for h in ('192.178.0.220','10.82.173.226','26.18.148.82') if h in hosts]+sorted(hosts-{'192.178.0.220','10.82.173.226','26.18.148.82'})
    return ['http://'+h+':'+str(port) for h in ordered]

def admin_route(handler,endpoint,method):
    ctl=manager(handler.service)
    if method=='GET':handler.respond(ctl.status());return
    if handler.principal['role']!='administrador':raise PermissionError('Solo Superadministrador puede migrar o iniciar Servicios.')
    body=handler.body_json()
    if endpoint=='services-recover-key':
        if body.get('confirmation')!='RECUPERAR CLAVE':raise ValueError('Escribe RECUPERAR CLAVE para confirmar la recuperación de la clave original.')
        folder=source_folder(body.get('path',''));stopped(folder)
        if (folder/'data'/'.clave-servidor').exists():raise ValueError('Ya existe un archivo de clave. Se conserva y no se reemplaza; revisa la carpeta y el respaldo original.')
        node=ctl.app/'runtime'/'node.exe';script=ctl.app/'portable'/'recover-key.mjs'
        if not node.is_file() or not script.is_file():raise ValueError('Instala la actualización beta que incluye recuperación de clave.')
        backup=body.get('backup','')
        if backup:
            backup=Path(backup).expanduser().resolve()
            if not backup.is_file() or backup.suffix.lower()!='.gmpportable':raise ValueError('Selecciona un respaldo .gmpportable existente en el servidor.')
        database=folder/'data'/'servicios.sqlite';before=digest_file(database)
        result=subprocess.run([str(node),'--disable-warning=ExperimentalWarning',str(script)],input=json.dumps(dict(home=str(folder),backup=str(backup) if backup else None,password=body.get('password',''))),encoding='utf-8',capture_output=True,timeout=600,cwd=ctl.app,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:answer=json.loads(result.stdout)
        except ValueError:raise ValueError('No se pudo verificar la clave original. La base actual se conserva.') from None
        if digest_file(database)!=before:raise ValueError('La base cambió durante la recuperación. Detén Servicios y revisa el origen antes de migrar.')
        if result.returncode or not answer.get('ok'):raise ValueError(answer.get('error','No se recuperó la clave original.'))
        handler.respond(answer);return
    if endpoint=='services-preview':
        data=inspect(body.get('path',''));handler.respond({k:v for k,v in data.items() if k not in ('files','ledger')});return
    if endpoint=='services-migrate':
        if not (ctl.app/'runtime'/'node.exe').is_file():raise ValueError('Instala la edición servidor x64 con el módulo completo antes de migrar.')
        result=migrate(handler.service.home,body.get('path',''),body.get('fingerprint'),body.get('confirmation'))
        ctl.start(public_urls(handler));handler.respond(dict(result=result,**ctl.status()));return
    if endpoint=='services-start':ctl.start(public_urls(handler));handler.respond(ctl.status());return
    raise ValueError('Operación de Servicios desconocida.')
