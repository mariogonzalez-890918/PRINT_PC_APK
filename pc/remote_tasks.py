"""Audited one-shot administrative tasks; no shell strings or executable uploads."""
import base64
import hashlib
import json
from pathlib import Path
import re
import secrets
import time
from remote_vault import protect

ACTIONS={'users','restart','shutdown','cancel_shutdown','password','send_file'}
TERMINAL={'completed','submitted','error','unknown','cancelled'}

class Tasks:
    def __init__(self,service,support):
        self.service=service;self.support=support;self.entropy=support.vault.entropy+b'-admin-tasks'
        self.files=service.home/'remote-files';self.files.mkdir(exist_ok=True)
        if self.files.is_symlink() or self.files.is_junction():raise ValueError('La carpeta de transferencias no puede ser un enlace.')
        with service.db() as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS remote_tasks(id TEXT PRIMARY KEY,device TEXT,actor TEXT,actor_session TEXT,action TEXT,state TEXT,payload BLOB,result TEXT,detail TEXT,created REAL,updated REAL,expires REAL);''')
            leftovers=[row[0] for row in db.execute("SELECT id FROM remote_tasks WHERE state IN ('queued','claimed')")]
            db.execute("UPDATE remote_tasks SET state=CASE WHEN state='queued' THEN 'cancelled' ELSE 'unknown' END,payload=NULL,detail='El servidor se reinició; no se repite la operación.',updated=? WHERE state IN ('queued','claimed')",(time.time(),))
        for ident in leftovers:
            if re.fullmatch('[0-9a-f]{32}',ident):(self.files/ident).unlink(missing_ok=True)

    def valid_actor(self,db,row):
        user=db.execute('''SELECT s.token,m.email,u.role,u.enabled FROM sessions s LEFT JOIN staff_sessions m ON m.token=s.token LEFT JOIN staff_users u ON u.email=m.email WHERE s.token=? AND s.expires>?''',(row['actor_session'],time.time())).fetchone()
        return bool(user and (user['email'] is None and row['actor']==self.service.owner_email() or user['email']==row['actor'] and user['enabled'] and user['role']=='administrador_ti'))

    def expire(self,db):
        for row in db.execute("SELECT * FROM remote_tasks WHERE state IN ('queued','claimed')").fetchall():
            if time.time()>row['expires'] or not self.valid_actor(db,row):
                db.execute('UPDATE remote_tasks SET state=?,payload=NULL,detail=?,updated=? WHERE id=?',('unknown' if row['state']=='claimed' else 'cancelled','Acceso revocado o solicitud vencida; no se repite.',time.time(),row['id']))
                (self.files/row['id']).unlink(missing_ok=True)

    def history(self):
        with self.service.db() as db:
            self.expire(db)
            return [dict(row, result=json.loads(row['result'] or '{}')) for row in db.execute('SELECT t.id,t.device,t.actor,t.action,t.state,t.result,t.detail,t.created,d.name FROM remote_tasks t LEFT JOIN devices d ON d.id=t.device ORDER BY t.created DESC LIMIT 50')]

    def create(self,user,token,body,file_mode=False):
        from hub import digest
        from remote_support import password_valid
        password=self.support.vault.read(user['email'])
        if not password or not password_valid(self.service,user,password):raise PermissionError('Guarda tu credencial actual de PRINTER-TAB en Soporte remoto.')
        del password
        action=body.get('action');device=body.get('device')
        if action not in ACTIONS or action=='send_file' and not file_mode:raise ValueError('Acción de administración no permitida.')
        with self.service.lock,self.service.db() as db:
            self.expire(db)
            pc=db.execute("SELECT d.*,r.admin_capable,r.seen AS remote_seen FROM devices d LEFT JOIN remote_devices r ON r.device=d.id WHERE d.id=? AND d.role='pc'",(device,)).fetchone()
            if not pc or not pc['enabled'] or not pc['admin_capable'] or time.time()-(pc['remote_seen'] or 0)>50:raise ValueError('Actualiza e inicia PRINTER-TAB 1.0.0 en la PC para administrar el equipo.')
            if body.get('confirmation')!=pc['name']:raise ValueError('Confirma la operación sobre la PC seleccionada.')
            if db.execute("SELECT count(*) FROM remote_tasks WHERE device=? AND state IN ('queued','claimed')",(device,)).fetchone()[0]>=4:raise ValueError('Hay operaciones pendientes en esta PC.')
            payload={};content=None
            if action=='password':
                name=body.get('username');old=body.get('currentPassword');new=body.get('newPassword')
                if not isinstance(name,str) or not 1<=len(name)<=120 or any(c in name for c in '\\/@\x00'):raise ValueError('Selecciona una cuenta local de Windows.')
                if not isinstance(old,str) or not 1<=len(old)<=256 or not isinstance(new,str) or not 4<=len(new)<=256 or '\x00' in old or '\x00' in new:raise ValueError('Escribe la contraseña actual de Windows y una nueva de al menos 4 caracteres.')
                payload={'username':name,'currentPassword':old,'newPassword':new}
            if action=='send_file':
                name=body.get('name');data=body.get('data')
                if not isinstance(name,str) or not 1<=len(name)<=100 or name!=Path(name).name or re.search(r'[<>:"/\\|?*\x00-\x1f]',name) or name.endswith((' ','.')) or name.startswith('.') or name.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*('COM'+str(i) for i in range(1,10)),*('LPT'+str(i) for i in range(1,10))}:raise ValueError('Nombre de archivo no permitido.')
                if not isinstance(data,str) or len(data)>14*1024*1024:raise ValueError('El archivo excede 10 MB.')
                try:content=base64.b64decode(data,validate=True)
                except ValueError:raise ValueError('Archivo inválido.') from None
                if not content or len(content)>10*1024*1024:raise ValueError('El archivo debe contener de 1 byte a 10 MB.')
                if sum(p.stat().st_size for p in self.files.iterdir() if p.is_file())+len(content)>100*1024*1024:raise ValueError('Hay demasiados archivos pendientes; espera a que se entreguen.')
                payload={'name':name,'size':len(content),'sha256':hashlib.sha256(content).hexdigest()}
            ident=secrets.token_hex(16);now=time.time();sealed=protect(json.dumps(payload).encode(),self.entropy)
            try:
                if content is not None:(self.files/ident).write_bytes(content)
                db.execute('INSERT INTO remote_tasks VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(ident,device,user['email'],digest(token),action,'queued',sealed,'{}','Esperando al agente.',now,now,now+180))
            except Exception:(self.files/ident).unlink(missing_ok=True);raise
        self.support.audit(ident,device,user['email'],'task_queued',action)
        return {'ok':True,'id':ident}

    def hint(self,device):
        with self.service.db() as db:
            self.expire(db)
            row=db.execute("SELECT id,action FROM remote_tasks WHERE device=? AND state='queued' ORDER BY created LIMIT 1",(device,)).fetchone()
        return dict(row) if row else None

    def claim(self,device,ident):
        with self.service.lock,self.service.db() as db:
            self.expire(db);row=db.execute("SELECT * FROM remote_tasks WHERE id=? AND device=? AND state='queued'",(ident,device)).fetchone()
            if not row:raise ValueError('Operación no disponible; no se repetirá.')
            payload=json.loads(protect(row['payload'],self.entropy,True))
            db.execute("UPDATE remote_tasks SET state='claimed',payload=NULL,updated=?,detail='Entregada al agente; pendiente de resultado.' WHERE id=?",(time.time(),ident))
        return {'id':ident,'action':row['action'],'payload':payload}

    def finish(self,device,body):
        state=body.get('state');result=body.get('result',{})
        if state not in ('submitted','completed','error','unknown') or not isinstance(result,dict):raise ValueError('Resultado de administración inválido.')
        # Results never contain submitted password fields, commands or file contents.
        safe={}
        if 'users' in result:
            if not isinstance(result['users'],list) or len(result['users'])>100 or any(not isinstance(n,str) or len(n)>120 for n in result['users']):raise ValueError('Usuarios locales inválidos.')
            safe={'users':result['users']}
        if isinstance(result.get('file'),str):safe={'file':result['file'][:300]}
        detail=str(body.get('detail',''))[:240]
        with self.service.lock,self.service.db() as db:
            row=db.execute('SELECT * FROM remote_tasks WHERE id=? AND device=?',(body.get('id'),device)).fetchone()
            if not row or row['state'] not in ('claimed',state):raise ValueError('Operación no asignada a esta PC.')
            db.execute('UPDATE remote_tasks SET state=?,result=?,payload=NULL,detail=?,updated=? WHERE id=?',(state,json.dumps(safe),detail,time.time(),row['id']))
            (self.files/row['id']).unlink(missing_ok=True)
        return {'ok':True}

    def download(self,device,ident):
        with self.service.db() as db:row=db.execute("SELECT 1 FROM remote_tasks WHERE id=? AND device=? AND action='send_file' AND state='claimed'",(ident,device)).fetchone()
        if not row:raise PermissionError('Archivo no asignado a esta PC.')
        return (self.files/ident).read_bytes()

def agent_route(handler,path):
    from remote_support import manager
    device=handler.service.device(handler.token(),'pc')['id'];tasks=manager(handler.service).tasks
    if path.startswith('/api/pc/remote/file/'):
        handler.respond(tasks.download(device,path.rsplit('/',1)[-1]),mime='application/octet-stream');return
    body=handler.body_json(32*1024)
    result=tasks.claim(device,body.get('id')) if path.endswith('/claim') else tasks.finish(device,body)
    handler.respond(result)
