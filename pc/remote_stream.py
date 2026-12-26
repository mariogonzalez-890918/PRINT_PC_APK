"""Authenticated duplex desktop streams on the existing HTTP port."""
import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
from urllib.parse import parse_qs,urlsplit


def ticket(support,user,ident):
    with support.lock:
        session=support.owned(user,ident)
        if session['state']=='closed':raise ValueError('La conexión ya terminó.')
        code=secrets.token_urlsafe(32)
        session.update(viewer_code=hashlib.sha256(code.encode()).hexdigest(),code_expires=time.time()+60,code_used=False,native_wait_until=time.time()+60)
        return {'id':ident,'code':code}


def activate(support,body):
    with support.lock:
        support.expire();session=support.sessions.get(body.get('id'))
        code=body.get('code','')
        if not isinstance(code,str) or not session or session['state']=='closed' or session.get('code_used',True) or time.time()>session.get('code_expires',0) or not hmac.compare_digest(session.get('viewer_code',''),hashlib.sha256(code.encode()).hexdigest()):
            raise PermissionError('El acceso al visor venció o ya se usó. Abre otra conexión desde la consola.')
        key=secrets.token_urlsafe(32)
        session.update(code_used=True,viewer_key=hashlib.sha256(key.encode()).hexdigest(),viewer_seen=time.time())
        with support.service.db() as db:device=db.execute('SELECT name FROM devices WHERE id=?',(session['device'],)).fetchone()
        return {'id':session['id'],'key':key,'mode':session['mode'],'name':device[0] if device else 'PC','actor':session['actor']}


def scoped(support,ident,key):
    if not isinstance(key,str) or not key:raise PermissionError('Visor no autorizado.')
    support.expire();session=support.sessions.get(ident)
    if not session or session['state']=='closed' or not hmac.compare_digest(session.get('viewer_key',''),hashlib.sha256(key.encode()).hexdigest()):raise PermissionError('La conexión del visor ya no está autorizada.')
    return session


class LockedSocket:
    def __init__(self,socket):self.socket=socket;self.lock=threading.Lock()
    def __getattr__(self,name):return getattr(self.socket,name)
    def sendall(self,data,*args):
        with self.lock:return self.socket.sendall(data,*args)


class BoundedMessages(list):
    def __init__(self,ws):super().__init__();self.ws=ws
    def append(self,value):
        if len(self)>=8:
            self.ws.connected=False;self.ws.event.set()
            try:self.ws.sock.shutdown(2)
            except OSError:pass
            return
        super().append(value)


def socket_route(handler):
    from remote_support import manager,MAX_FRAME
    from simple_websocket import Server,ConnectionClosed
    service=handler.service;support=manager(service)
    query=parse_qs(urlsplit(handler.path).query);ident=query.get('id',[''])[0];role=query.get('role',[''])[0]
    origin=handler.headers.get('Origin')
    if origin and urlsplit(origin).netloc.lower()!=handler.headers.get('Host','').lower():raise PermissionError('Origen del visor no permitido.')
    if handler.headers.get('Upgrade','').lower()!='websocket':raise ValueError('Se requiere conexión WebSocket.')
    user=None;instance=query.get('instance',[''])[0]
    with support.lock:
        if role=='pc':
            pc=service.device(handler.token(),'pc')['id']
            support.agent(pc,{'id':ident,'instance':instance,'ack':0})
            session=support.sessions.get(ident)
            if not session or session['device']!=pc or session['state']=='closed':raise PermissionError('Conexión no disponible.')
        elif role=='viewer':
            offered=[p.strip() for p in handler.headers.get('Sec-WebSocket-Protocol','').split(',')]
            key=next((p[5:] for p in offered if p.startswith('auth.')),'')
            session=scoped(support,ident,key)
            user={'email':session['actor']}
        else:raise PermissionError('Tipo de conexión no permitido.')
        flag='ws_'+role
        if session.get(flag):raise ValueError('Ya existe un canal para esta conexión.')
        session[flag]=True
        support.changed.notify_all()
    ws=None;stop=threading.Event();send_lock=threading.Lock()
    try:
        env={'werkzeug.socket':LockedSocket(handler.connection),'REQUEST_METHOD':'GET','PATH_INFO':'/api/remote/ws','SERVER_PROTOCOL':'HTTP/1.1','wsgi.url_scheme':'https' if handler.headers.get('X-Forwarded-Proto')=='https' else 'http'}
        for name,value in handler.headers.items():
            if name.lower()!='sec-websocket-extensions':env['HTTP_'+name.upper().replace('-','_')]=value
        ws=Server.accept(env,subprotocols=['printer-tab-v1'],ping_interval=10,max_message_size=MAX_FRAME+4096,receive_bytes=65536)
        pending=ws.input_buffer;ws.input_buffer=BoundedMessages(ws)
        for item in pending:ws.input_buffer.append(item)
        handler.close_connection=True
        def send(value):
            with send_lock:ws.send(value if isinstance(value,bytes) else json.dumps(value))
        def publish():
            previous=0;last_sequence=0;last_active=None;last_peer=None;last_profile=None
            try:
                while not stop.is_set() and ws.connected:
                    data=None
                    with support.lock:
                        support.expire()
                        if session['state']=='closed':break
                        if role=='viewer':
                            session['viewer_seen']=time.time();session['expires']=time.time()+8*3600
                            peer_fast=bool(session.get('ws_pc'))
                            if peer_fast!=last_peer:data={'type':'peer','fast':peer_fast};last_peer=peer_fast
                            elif not session.get('paused') and session['frame_seq']!=previous and session.get('frame'):
                                data=base64.b64decode(session['frame']);previous=session['frame_seq']
                        else:
                            session['agent_seen']=time.time()
                            active=bool(session.get('ws_viewer')) or session.get('viewer_kind','web')=='web' and time.time()-session['viewer_seen']<3
                            active=active and not session.get('paused')
                            if active!=last_active:data={'type':'viewer','active':active};last_active=active
                            elif session.get('quality','fast')!=last_profile:
                                last_profile=session.get('quality','fast');data={'type':'profile','profile':last_profile}
                            else:
                                events=[e for e in session['events'] if e['seq']>last_sequence][:40]
                                if events:
                                    last_sequence=events[-1]['seq'];session['delivered']=max(session['delivered'],last_sequence)
                                    data={'type':'events','events':events}
                        if data is None:support.changed.wait(.1)
                    if data is not None:send(data)
                try:send({'type':'closed','reason':session.get('reason','Conexión finalizada.')})
                except Exception:pass
            except Exception:pass
            finally:
                stop.set()
                try:ws.sock.shutdown(2)
                except OSError:pass
        send({'type':'ready','mode':session['mode'],'server_id':service.server_id()})
        sender=threading.Thread(target=publish,name='printer-tab-stream-sender',daemon=True);sender.start()
        ack=0
        while not stop.is_set() and ws.connected:
            data=ws.receive(timeout=.25)
            if data is None:
                if not ws.thread.is_alive():break
                continue
            outbound=None
            with support.lock:
                if session['state']=='closed':break
                if role=='pc' and isinstance(data,bytes):
                    support.agent(pc,{'id':ident,'instance':instance,'ack':ack,'frame':base64.b64encode(data).decode('ascii')})
                    support.changed.notify_all();outbound={'type':'frame_ack'}
                else:
                    if not isinstance(data,str) or len(data)>32768:raise ValueError('Mensaje de soporte inválido.')
                    message=json.loads(data)
                    if role=='pc' and message.get('type')=='ack':
                        ack=message.get('ack');support.agent(pc,{'id':ident,'instance':instance,'ack':ack})
                    elif role=='viewer':
                        session['viewer_seen']=time.time()
                        if message.get('type')=='input':support.input(user,{'id':ident,'events':message.get('events')})
                        elif message.get('type')=='pause':session['paused']=message.get('paused') is True
                        elif message.get('type')=='quality' and message.get('profile') in ('fast','text'):session['quality']=message['profile']
                        elif message.get('type')=='stop':support.close(session,'Finalizada desde la ventana remota.');break
                        elif message.get('type')!='ping':raise ValueError('Mensaje del visor no permitido.')
                    else:raise ValueError('Mensaje del agente no permitido.')
                    support.changed.notify_all()
            if outbound is not None:send(outbound)
    except Exception:pass
    finally:
        stop.set()
        with support.lock:
            session[flag]=False
            support.close(session,'La ventana o el canal remoto se desconectó.')
            support.changed.notify_all()
        if ws is not None:
            try:ws.sock.shutdown(2)
            except OSError:pass
            try:ws.close()
            except Exception:pass
            try:ws.sock.close()
            except OSError:pass
