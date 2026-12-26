"""Authenticated browser desktop sessions. Frames and input stay in memory only."""
import base64
import hmac
import io
import secrets
import threading
import time

MAX_FRAME=900*1024
MAX_EVENTS=120
ROLES=('administrador','administrador_ti')
KEYS=set('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')|{'Enter','Backspace','Tab','Escape','Space','Delete','Insert','Home','End','PageUp','PageDown','ArrowLeft','ArrowRight','ArrowUp','ArrowDown','ShiftLeft','ShiftRight','ControlLeft','ControlRight','AltLeft','AltRight','MetaLeft','MetaRight','CapsLock'}|{'F'+str(n) for n in range(1,13)}


def password_valid(service,user,password):
    from hub import password_hash
    if not isinstance(password,str) or not 4<=len(password)<=200:return False
    with service.db() as db:
        table='owner' if user['role']=='administrador' else 'staff_users'
        row=db.execute('SELECT * FROM '+table+' WHERE email=?',(user['email'],)).fetchone()
    return bool(row and hmac.compare_digest(password_hash(password,row['salt']),row['password']))


class RemoteSupport:
    def __init__(self,service):
        self.service=service;self.lock=threading.RLock();self.changed=threading.Condition(self.lock);self.sessions={}
        from remote_vault import Vault
        self.vault=Vault(service)
        with service.db() as db:db.executescript('''
        CREATE TABLE IF NOT EXISTS remote_devices(device TEXT PRIMARY KEY,capable INTEGER NOT NULL,seen REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS remote_audit(id INTEGER PRIMARY KEY AUTOINCREMENT,session TEXT NOT NULL,device TEXT NOT NULL,actor TEXT NOT NULL,event TEXT NOT NULL,detail TEXT NOT NULL,created REAL NOT NULL);
        ''')
        with service.db() as db:
            if 'admin_capable' not in {row[1] for row in db.execute('PRAGMA table_info(remote_devices)')}:db.execute('ALTER TABLE remote_devices ADD COLUMN admin_capable INTEGER NOT NULL DEFAULT 0')
        from remote_tasks import Tasks
        self.tasks=Tasks(service,self)

    def audit(self,session,device,actor,event,detail=''):
        with self.service.db() as db:db.execute('INSERT INTO remote_audit(session,device,actor,event,detail,created) VALUES(?,?,?,?,?,?)',(session,device,actor,event,detail[:200],time.time()))

    def report(self,device,capable,alive=False,admin_capable=None):
        with self.service.db() as db:
            db.execute('INSERT INTO remote_devices(device,capable,seen) VALUES(?,?,?) ON CONFLICT(device) DO UPDATE SET capable=excluded.capable,seen=excluded.seen',(device,int(capable is True),time.time()))
            if admin_capable is not None:db.execute('UPDATE remote_devices SET admin_capable=? WHERE device=?',(int(admin_capable is True),device))
            if alive:db.execute('UPDATE devices SET seen=? WHERE id=?',(time.time(),device))

    def valid(self,session):
        from access_control import principal
        user=principal(self.service,session['browser_token'])
        with self.service.db() as db:device=db.execute("SELECT 1 FROM devices WHERE id=? AND role='pc' AND enabled=1",(session['device'],)).fetchone()
        return bool(device and user and user['email']==session['actor'] and user['role'] in ROLES)

    def close(self,session,reason):
        if session['state']=='closed':return
        session.update(state='closed',reason=reason,frame=None,events=[],closed=time.time())
        self.changed.notify_all()
        self.audit(session['id'],session['device'],session['actor'],'closed',reason)

    def expire(self):
        now=time.time()
        for session in list(self.sessions.values()):
            if session['state']!='closed':
                if now>session['expires'] or now-session['viewer_seen']>25 and now>session.get('native_wait_until',0):self.close(session,'La sesión terminó por tiempo o al cerrar el visor.')
                elif session['agent_seen'] and now-session['agent_seen']>15 or not session['agent_seen'] and now-session['created']>45:self.close(session,'La PC no respondió a la sesión de soporte.')
                elif now-session.get('validated_at',0)>=1:
                    session['validated_at']=now
                    if not self.valid(session):self.close(session,'Se revocó el acceso o se desactivó el equipo.')
            if session['state']=='closed' and now-session['closed']>60:del self.sessions[session['id']]

    def fleet(self,user):
        with self.lock:
            self.expire()
            with self.service.db() as db:
                devices=[dict(row) for row in db.execute("SELECT d.id,d.name,d.branch,d.enabled,r.capable,r.admin_capable,r.seen,v.version FROM devices d LEFT JOIN remote_devices r ON r.device=d.id LEFT JOIN device_versions v ON v.device=d.id WHERE d.role='pc' ORDER BY d.branch,d.name")]
                history=[dict(row) for row in db.execute('SELECT a.*,d.name FROM remote_audit a LEFT JOIN devices d ON d.id=a.device ORDER BY a.id DESC LIMIT 50')]
            for item in devices:
                item['online']=bool(item['enabled'] and item['capable'] and time.time()-(item['seen'] or 0)<50)
                item['busy']=any(s['device']==item['id'] and s['state']!='closed' for s in self.sessions.values())
            try:saved=bool(self.vault.read(user['email']));warning=''
            except ValueError:saved=False;warning='Vuelve a guardar tu credencial en este servidor Windows.'
            return {'devices':devices,'history':history,'tasks':self.tasks.history(),'credential_saved':saved,'warning':warning}

    def credential(self,user,password,forget=False):
        with self.lock:
            if forget:
                self.vault.forget(user['email'])
                for session in self.sessions.values():
                    if session['actor']==user['email']:self.close(session,'Se retiró la credencial de soporte.')
            else:
                if not password_valid(self.service,user,password):raise PermissionError('La contraseña actual de PRINTER-TAB no es correcta.')
                self.vault.save(user['email'],password)
            self.audit('', '',user['email'],'credential_removed' if forget else 'credential_saved')
            return {'ok':True}

    def open(self,user,token,body):
        device=body.get('device');mode=body.get('mode','view')
        if not isinstance(device,str) or not 1<=len(device)<=80:raise ValueError('Selecciona una PC válida.')
        if mode not in ('view','control'):raise ValueError('Modo de soporte inválido.')
        with self.lock:
            self.expire()
            password=self.vault.read(user['email'])
            if not password or not password_valid(self.service,user,password):
                if password:self.vault.forget(user['email'])
                raise PermissionError('Guarda tu contraseña actual de PRINTER-TAB antes de conectar. Si cambió, debes guardarla otra vez.')
            del password
            with self.service.db() as db:row=db.execute("SELECT d.enabled,r.capable,r.seen FROM devices d LEFT JOIN remote_devices r ON r.device=d.id WHERE d.id=? AND d.role='pc'",(device,)).fetchone()
            if not row or not row['enabled'] or not row['capable'] or time.time()-(row['seen'] or 0)>50:raise ValueError('PC sin conexión reciente o sin soporte remoto actualizado. Inicia su agente actualizado.')
            if any(s['device']==device and s['state']!='closed' for s in self.sessions.values()):raise ValueError('Esta PC ya tiene una sesión de soporte.')
            if sum(s['state']!='closed' for s in self.sessions.values())>=4:raise ValueError('Hay cuatro sesiones activas; termina una para continuar.')
            ident=secrets.token_urlsafe(24);now=time.time()
            session=dict(id=ident,device=device,actor=user['email'],browser_token=token,mode=mode,state='waiting',reason='Esperando al agente de la PC.',created=now,expires=now+8*3600,viewer_seen=now,viewer_kind='window' if body.get('viewer')=='window' else 'web',agent_seen=0,frame=None,frame_seq=0,events=[],sequence=0,ack=0,delivered=0,instance=None,event_window=now,event_count=0)
            self.sessions[ident]=session;self.audit(ident,device,user['email'],'opened',mode)
            return self.public(session)

    def public(self,session):
        return {key:session[key] for key in ('id','device','actor','mode','state','reason','expires','frame_seq')}

    def owned(self,user,ident):
        self.expire();session=self.sessions.get(ident)
        if not session or session['actor']!=user['email']:raise PermissionError('Sesión de soporte ajena, terminada o inexistente.')
        return session

    def viewer(self,user,ident,previous):
        with self.lock:
            session=self.owned(user,ident);session['viewer_seen']=time.time();session['expires']=time.time()+8*3600
            if session['state']!='closed' and not self.valid(session):self.close(session,'Se revocó el acceso o se desactivó el equipo.')
            result=self.public(session)
            if session['frame_seq']!=previous and session['frame'] is not None:result['frame']=session['frame']
            return result

    def stop(self,user,ident):
        with self.lock:
            session=self.owned(user,ident);self.close(session,'Finalizada desde la consola.');return {'ok':True}

    def input(self,user,body):
        raw=body.get('events')
        if not isinstance(raw,list) or not 1<=len(raw)<=40:raise ValueError('Entrada de soporte inválida.')
        with self.lock:
            session=self.owned(user,body.get('id'))
            if session['state']!='active' or session['mode']!='control':raise PermissionError('Esta sesión no permite controlar el equipo.')
            if time.time()-session['event_window']>=1:session.update(event_window=time.time(),event_count=0)
            if session['event_count']+len(raw)>120 or len(session['events'])+len(raw)>MAX_EVENTS:raise ValueError('Demasiadas entradas pendientes; espera a que responda la PC.')
            validated=[]
            for event in raw:
                if not isinstance(event,dict):raise ValueError('Evento inválido.')
                kind=event.get('type')
                if kind=='pointer':
                    x,y=event.get('x'),event.get('y');action=event.get('action');button=event.get('button',0)
                    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not 0<=v<=1 for v in (x,y)) or action not in ('move','down','up') or type(button)!=int or button not in (0,1,2):raise ValueError('Puntero inválido.')
                    item={'type':kind,'x':x,'y':y,'action':action,'button':button}
                elif kind=='key':
                    key=event.get('key');down=event.get('down')
                    if key not in KEYS or type(down)!=bool:raise ValueError('Tecla inválida.')
                    item={'type':kind,'key':key,'down':down}
                elif kind=='text':
                    value=event.get('text')
                    if not isinstance(value,str) or not 1<=len(value)<=8 or any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff for c in value):raise ValueError('Texto inválido.')
                    item={'type':kind,'text':value}
                elif kind=='wheel':
                    delta=event.get('delta')
                    if type(delta)!=int or not -1200<=delta<=1200:raise ValueError('Desplazamiento inválido.')
                    item={'type':kind,'delta':delta}
                else:raise ValueError('Evento no permitido.')
                validated.append(item)
            for item in validated:
                session['sequence']+=1;item['seq']=session['sequence'];session['events'].append(item)
            session['viewer_seen']=time.time();session['event_count']+=len(validated)
            self.changed.notify_all()
            return {'ok':True}

    def hint(self,device):
        with self.lock:
            self.expire()
            session=next((s for s in self.sessions.values() if s['device']==device and s['state']!='closed'),None)
            return dict({k:session[k] for k in ('id','actor','mode')},stream=session.get('viewer_kind')=='window') if session else None

    def agent(self,device,body):
        ident=body.get('id');instance=body.get('instance');ack=body.get('ack',0)
        if not isinstance(instance,str) or not 16<=len(instance)<=80 or type(ack)!=int:raise ValueError('Agente de soporte inválido.')
        with self.lock:
            self.expire();session=self.sessions.get(ident)
            if not session or session['device']!=device:raise PermissionError('Sesión no asignada a esta PC.')
            if session['state']=='closed':return {'stop':True,'reason':session['reason']}
            if session['instance'] is not None and session['instance']!=instance:
                self.close(session,'El agente se reinició; inicia una conexión nueva.');return {'stop':True}
            session['instance']=instance
            session['agent_seen']=time.time()
            if not session['ack']<=ack<=session['delivered']:raise ValueError('Confirmación de entrada inválida.')
            session['ack']=ack;session['events']=[event for event in session['events'] if event['seq']>ack]
            if body.get('stop'):
                self.close(session,'El usuario de la PC detuvo el soporte.');return {'stop':True}
            if body.get('error'):
                self.close(session,'El escritorio no está disponible; revisa la PC o su pantalla protegida.');return {'stop':True}
            frame=body.get('frame')
            if frame is not None:
                if not isinstance(frame,str) or len(frame)>MAX_FRAME*4//3+4:raise ValueError('Imagen de soporte demasiado grande.')
                try:jpeg=base64.b64decode(frame,validate=True)
                except ValueError:raise ValueError('Imagen de soporte inválida.') from None
                if len(jpeg)>MAX_FRAME:raise ValueError('Imagen de soporte demasiado grande.')
                from PIL import Image
                try:
                    with Image.open(io.BytesIO(jpeg)) as image:
                        if image.format!='JPEG' or not 1<=image.width<=1600 or not 1<=image.height<=1000:raise ValueError('Tamaño de imagen inválido.')
                        image.verify()
                except (OSError,SyntaxError):raise ValueError('Imagen de soporte inválida.') from None
                session.update(frame=frame,frame_seq=session['frame_seq']+1,state='active',reason='Conectado. El aviso de soporte permanece visible en la PC.')
                self.changed.notify_all()
            batch=session['events'][:40]
            if batch:session['delivered']=max(session['delivered'],batch[-1]['seq'])
            return {'stop':False,'mode':session['mode'],'events':batch}


def manager(service):
    with service.lock:
        if not hasattr(service,'remote_support'):service.remote_support=RemoteSupport(service)
        return service.remote_support


def route(handler,method,path):
    service=handler.service
    pc=service.device(handler.token(),'pc')['id'] if path in ('/api/pc/remote/poll','/api/pc/remote/hint') else None
    support=manager(service)
    if path.startswith('/api/admin/remote/'):
        user=handler.principal
        if user['role'] not in ROLES:raise PermissionError('El soporte remoto está reservado a Administrador y Superadministrador.')
        action=path.rsplit('/',1)[-1]
        if method=='GET' and action=='fleet':result=support.fleet(user)
        elif method=='POST' and action=='viewer-ticket':
            from remote_stream import ticket
            result=ticket(support,user,handler.body_json().get('id'))
        elif method=='GET' and action=='session':
            from urllib.parse import parse_qs,urlsplit
            query=parse_qs(urlsplit(handler.path).query)
            result=support.viewer(user,query.get('id',[''])[0],int(query.get('frame',['0'])[0]))
        elif method=='POST' and action in ('task','send-file'):
            result=support.tasks.create(user,handler.token(),handler.body_json(14*1024*1024 if action=='send-file' else 16*1024),file_mode=action=='send-file')
        elif method=='POST' and action in ('credential','forget','open','stop','input'):
            body=handler.body_json(20*1024)
            if action=='credential':
                if not handler.server.auth_allowed(handler.client_address[0]):raise PermissionError('Espera un minuto antes de volver a autorizar soporte.')
                try:result=support.credential(user,body.get('password'))
                except PermissionError:handler.server.auth_failure(handler.client_address[0]);raise
            elif action=='forget':result=support.credential(user,None,True)
            elif action=='open':result=support.open(user,handler.token(),body)
            elif action=='stop':result=support.stop(user,body.get('id'))
            else:result=support.input(user,body)
        else:raise ValueError('Operación de soporte inexistente.')
    elif path=='/api/pc/remote/hint':
        from urllib.parse import parse_qs,urlsplit
        modern=parse_qs(urlsplit(handler.path).query).get('admin',['0'])[0]=='1'
        support.report(pc,True,alive=True,admin_capable=modern);result={'session':support.hint(pc)}
        if modern:result['command']=support.tasks.hint(pc)
    else:
        result=support.agent(pc,handler.body_json(1300*1024))
    handler.respond(result)
