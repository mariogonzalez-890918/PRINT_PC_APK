"""Latest-frame capture and immediate input on a single authenticated channel."""
import hashlib
import json
from pathlib import Path
import threading
import time
import socket
import ssl
from urllib.parse import urlencode,urlsplit,urlunsplit


def connect(config,hint,instance):
    from simple_websocket import Client
    from simple_websocket.ws import Base
    from wsproto import ConnectionType
    from remote_stream import LockedSocket,BoundedMessages
    from transport import addresses,verify
    class TimedClient(Client):
        def __init__(self,url,headers):
            parsed=urlsplit(url);secure=parsed.scheme=='wss'
            self.host=parsed.netloc;self.port=parsed.port or (443 if secure else 80);self.path=parsed.path+'?'+parsed.query
            self.subprotocols=['printer-tab-v1'];self.extra_headers=[(k.encode(),v.encode()) for k,v in headers.items()]
            sock=socket.create_connection((parsed.hostname,self.port),timeout=4)
            try:
                if secure:sock=ssl.create_default_context().wrap_socket(sock,server_hostname=parsed.hostname)
                Base.__init__(self,LockedSocket(sock),connection_type=ConnectionType.CLIENT,receive_bytes=65536,max_message_size=65536,ping_interval=3)
                sock.settimeout(None)
                pending=self.input_buffer;self.input_buffer=BoundedMessages(self)
                for message in pending:self.input_buffer.append(message)
            except Exception:sock.close();raise
    for base in addresses(config):
        peer=None
        try:
            if base!=config['url'] and not config.get('server_id'):continue
            identity=verify(base,config.get('server_id'),3)
            if not config.get('server_id'):config['server_id']=identity
            parsed=urlsplit(base)
            url=urlunsplit(('wss' if parsed.scheme=='https' else 'ws',parsed.netloc,'/api/remote/ws',urlencode({'role':'pc','id':hint['id'],'instance':instance}),''))
            peer=TimedClient(url,{'Authorization':'Bearer '+config['token']})
            first=peer.receive(timeout=5)
            welcome=json.loads(first) if isinstance(first,str) else {}
            if welcome.get('type')!='ready' or welcome.get('server_id')!=config.get('server_id'):
                raise ValueError('El canal no pertenece al servidor registrado.')
            return peer
        except Exception:
            if peer is not None:
                try:peer.sock.shutdown(2)
                except OSError:pass
                try:peer.close()
                except Exception:pass
            continue
    raise OSError('No se pudo abrir el canal continuo de soporte.')


def run(worker,hint,config,desktop,notice,instance):
    peer=connect(config,hint,instance);send_lock=threading.Lock();ended=threading.Event();viewer=threading.Event();credit=threading.Event();credit.set();ack=0;profile='fast'
    def send(value):
        with send_lock:peer.send(value if isinstance(value,bytes) else json.dumps(value))
    def inputs():
        nonlocal ack,profile
        try:
            while not worker.stop.is_set() and peer.connected and not ended.is_set():
                data=peer.receive(timeout=.25)
                if data is None:continue
                if not isinstance(data,str) or len(data)>65536:raise ValueError('Entrada remota inválida.')
                message=json.loads(data)
                if message.get('type')=='viewer':
                    if message.get('active'):viewer.set()
                    else:viewer.clear()
                elif message.get('type')=='frame_ack':credit.set()
                elif message.get('type')=='profile' and message.get('profile') in ('fast','text'):profile=message['profile']
                elif message.get('type')=='closed':break
                elif message.get('type')=='events':
                    if hint['mode']!='control':raise ValueError('Entrada recibida en sesión de lectura.')
                    for event in message.get('events',[]):
                        if event['seq']<=ack:continue
                        with worker.input_lock:
                            if worker.stop.is_set():break
                            desktop.apply(event);ack=event['seq']
                    send({'type':'ack','ack':ack})
        except Exception:pass
        finally:
            ended.set();credit.set()
            with worker.input_lock:desktop.release()
    receiver=threading.Thread(target=inputs,name='printer-tab-live-input',daemon=True);receiver.start()
    active=worker.home/'remote-active.json';previous=None
    try:
        while not ended.is_set() and not worker.stop.is_set() and peer.connected:
            active.write_text(str(time.time()),encoding='ascii')
            if notice.poll() is not None:break
            if not viewer.wait(.1):continue
            if not credit.wait(2):raise OSError('El servidor no confirmó la imagen remota.')
            if ended.is_set():break
            started=time.monotonic();frame=desktop.capture(profile);digest=hashlib.sha256(frame).digest()
            if digest!=previous:
                credit.clear();send(frame);previous=digest
            interval=.3 if (worker.home/'inflight.json').exists() else .1
            if worker.stop.wait(max(.005,interval-(time.monotonic()-started))):break
    finally:
        ended.set()
        try:peer.sock.shutdown(2)
        except OSError:pass
        try:peer.close()
        except Exception:pass
        receiver.join(timeout=2);active.unlink(missing_ok=True)
        with worker.input_lock:desktop.release()
