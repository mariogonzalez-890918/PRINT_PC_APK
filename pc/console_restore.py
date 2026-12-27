"""Owner-only, validated restoration with safety backup and preserved current QR tags."""
import hashlib,io,json,sqlite3,tempfile,uuid,zipfile
from contextlib import closing
from pathlib import Path
from backup_config import read_backup,server_backup,MAX_DATABASE

def prepare(service,content):
    try:data=read_backup(content)
    except (zipfile.BadZipFile,RuntimeError,KeyError,OSError) as e:raise ValueError('No es un respaldo PRINTER-TAB válido.') from e
    folder=tempfile.TemporaryDirectory(prefix='printer-tab-import-');path=Path(folder.name)/'hub.sqlite3';path.write_bytes(data)
    try:
        with closing(sqlite3.connect(path)) as db:
            if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('La base del respaldo está dañada.')
            if db.execute("SELECT count(*) FROM sqlite_master WHERE type IN ('view','trigger')").fetchone()[0]:raise ValueError('El respaldo contiene estructuras no admitidas.')
            tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            required={'owner','sessions','codes','devices','grants','jobs','inventories','branding'}
            if not required<=tables:raise ValueError('El respaldo no contiene un servidor completo.')
            owner=db.execute('SELECT email FROM owner').fetchall()
            if len(owner)!=1 or owner[0][0]!=service.owner_email():raise ValueError('El respaldo debe pertenecer a la misma cuenta de este servidor.')
            counts={name:db.execute('SELECT count(*) FROM '+name).fetchone()[0] for name in ('devices','jobs','inventories')}
            counts['assets']=db.execute('SELECT count(*) FROM ti_assets').fetchone()[0] if 'ti_assets' in tables else 0
        return folder,counts
    except (sqlite3.Error,ValueError) as e:folder.cleanup();raise ValueError(str(e)) from e

def preview(service,content):
    folder,counts=prepare(service,content)
    try:return dict(valid=True,sha256=hashlib.sha256(content).hexdigest(),counts=counts,account=service.owner_email(),message='Se reemplazará cuenta/inventario por este respaldo. Se conserva tu contraseña y la dirección actual del servidor. Se cerrarán sesiones; los equipos restaurados deberán vincularse y autorizarse otra vez. Los QR actuales se conservan; si falta su activo quedarán suspendidos.')
    finally:folder.cleanup()

def restore(service,content,expected,confirmation):
    if confirmation!='RESTAURAR' or expected!=hashlib.sha256(content).hexdigest():raise ValueError('Valida el mismo archivo y escribe RESTAURAR para confirmar.')
    folder,counts=prepare(service,content)
    try:
        # Migrate only the temporary candidate. Current server remains untouched.
        from hub import Service
        stage=Service(folder.name)
        with service.lock:
            with service.db() as current:
                if current.execute("SELECT count(*) FROM jobs WHERE status IN ('queued','claimed')").fetchone()[0]:raise ValueError('Hay trabajos de impresión pendientes o en proceso. Termínalos antes de restaurar.')
                owner=dict(current.execute('SELECT * FROM owner').fetchone())
                branding=[tuple(r) for r in current.execute("SELECT key,value FROM branding WHERE key IN ('server_id','public_url','ti_qr_url','qr_network')")]
                tags=[dict(r) for r in current.execute('SELECT * FROM ti_qr_tokens')]
                origins={r['token']:dict(r) for r in current.execute('SELECT * FROM ti_qr_origins')}
            with stage.db() as db:
                db.execute('DELETE FROM owner');db.execute('INSERT INTO owner('+','.join(owner)+') VALUES('+','.join('?' for _ in owner)+')',tuple(owner.values()))
                for table in ('sessions','staff_sessions','ti_qr_sessions','native_sessions','codes','grants'):db.execute('DELETE FROM '+table)
                db.execute('UPDATE devices SET enabled=0')
                db.execute("UPDATE jobs SET status='unknown',message='Respaldo restaurado. No reenviar automáticamente.' WHERE status IN ('queued','claimed')")
                db.execute("UPDATE inventory_requests SET status='complete'")
                db.execute("DELETE FROM branding WHERE key IN ('server_id','public_url','ti_qr_url','qr_network')")
                db.executemany('INSERT INTO branding VALUES(?,?)',branding)
                for tag in tags:
                    if tag['asset_id'] and not db.execute('SELECT 1 FROM ti_assets WHERE id=?',(tag['asset_id'],)).fetchone():tag.update(asset_id=None,status='suspended',revision=tag['revision']+1)
                    db.execute('DELETE FROM ti_qr_origins WHERE token=?',(tag['token'],))
                    db.execute('INSERT INTO ti_qr_tokens('+','.join(tag)+') VALUES('+','.join('?' for _ in tag)+') ON CONFLICT(token) DO UPDATE SET '+','.join(k+'=excluded.'+k for k in tag if k!='token'),tuple(tag.values()))
                    origin=origins.get(tag['token'])
                    if origin:db.execute('INSERT INTO ti_qr_origins('+','.join(origin)+') VALUES('+','.join('?' for _ in origin)+')',tuple(origin.values()))
                if db.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('El respaldo contiene relaciones de inventario inválidas.')
            safety=service.home/'restore-backups'
            if safety.is_symlink() or safety.is_junction():raise ValueError('Carpeta de respaldo previo inválida.')
            safety.mkdir(exist_ok=True)
            if (safety/'latest.txt').is_symlink():raise ValueError('Índice de respaldo previo inválido.')
            ident=uuid.uuid4().hex;backup=safety/(ident+'.zip');
            with backup.open('xb') as out:out.write(server_backup(service.home))
            (safety/'latest.txt').write_text(ident,encoding='ascii')
            support=getattr(service,'remote_support',None)
            if support is not None:
                with support.lock:
                    for session in support.sessions.values():support.close(session,'Se está restaurando el respaldo del servidor.')
            with closing(sqlite3.connect(Path(folder.name)/'hub.sqlite3')) as source,closing(sqlite3.connect(service.home/'hub.sqlite3')) as target:source.backup(target)
            service._server_identity=None
        return dict(ok=True,counts=counts,message='Respaldo restaurado. Se conservó una copia previa del servidor. Inicia sesión con tu contraseña actual y vuelve a vincular los equipos restaurados.')
    finally:folder.cleanup()

def previous(service):
    folder=service.home/'restore-backups'
    if folder.is_symlink() or folder.is_junction() or (folder/'latest.txt').is_symlink():raise ValueError('Ruta de respaldo previo inválida.')
    if not (folder/'latest.txt').exists():raise ValueError('Todavía no hay un respaldo previo a una restauración.')
    ident=(folder/'latest.txt').read_text('ascii').strip()
    if len(ident)!=32 or any(c not in '0123456789abcdef' for c in ident):raise ValueError('Respaldo previo inválido.')
    path=folder/(ident+'.zip')
    if path.is_symlink() or path.stat().st_size>MAX_DATABASE:raise ValueError('Respaldo demasiado grande.')
    return path.read_bytes()
