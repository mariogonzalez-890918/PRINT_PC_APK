"""On-demand desktop worker, separate from printing and inventory."""
import base64
import os
from pathlib import Path
import secrets
import subprocess
import threading
import time

class RemoteWorker:
    def __init__(self,home,api):
        self.home=Path(home);self.api=api;self.stop=threading.Event();self.thread=None
        self.beacon=None;self.lifecycle_lock=threading.Lock();self.input_lock=threading.Lock();self.desktop=None
        self.notice=Path(__file__).resolve().parent.parent/'RemoteNotice.exe'
        self.capable=os.name=='nt' and self.notice.is_file()

    def start(self,hint,config):
        with self.lifecycle_lock:
            if not hint or not self.capable or self.stop.is_set() or self.thread is not None and self.thread.is_alive():return
            self.thread=threading.Thread(target=self.work,args=(dict(hint),dict(config)),name='printer-tab-support',daemon=True)
            self.thread.start()

    def watch(self,config):
        if not self.capable:return
        local=dict(config)
        def check():
            native_seen=0
            from remote_commands import Worker
            commands=Worker(self.home,self.api)
            while not self.stop.is_set():
                try:
                    reply=self.api(local,'pc/remote/hint?admin=1',timeout=4)
                    self.start(reply.get('session'),local)
                    commands.poll(local,reply.get('command'))
                    if time.monotonic()-native_seen>60:
                        native_seen=time.monotonic()
                        from native_client import refresh
                        refresh(self.home,local,self.api)
                except Exception:pass
                self.stop.wait(3)
        self.beacon=threading.Thread(target=check,name='printer-tab-support-beacon',daemon=True);self.beacon.start()

    def work(self,hint,config):
        ident=hint['id'];instance=secrets.token_urlsafe(24);ack=0;desktop=None;notice=None;mode=hint['mode']
        body={'id':ident,'instance':instance,'ack':ack};last_contact=time.monotonic();count=0
        ready=self.home/('remote-notice-'+instance+'.ready')
        try:
            # Obtain authorization before creating the visible indicator or desktop backend.
            reply=self.api(config,'pc/remote/poll',body,timeout=5)
            if reply.get('stop'):return
            notice=subprocess.Popen([str(self.notice),'--parent',str(os.getpid()),'--operator',hint['actor'],'--ready',str(ready)],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            deadline=time.monotonic()+5
            while not ready.is_file() and notice.poll() is None and time.monotonic()<deadline and not self.stop.is_set():self.stop.wait(.05)
            if not ready.is_file() or notice.poll() is not None or self.stop.is_set():raise RuntimeError('No se pudo mostrar el aviso local de soporte.')
            from remote_desktop import WindowsDesktop
            desktop=WindowsDesktop()
            with self.input_lock:self.desktop=desktop
            print('SOPORTE REMOTO ACTIVO · '+hint['actor']+' · '+mode+' · usa Detener soporte en el aviso de esta PC.',flush=True)
            if hint.get('stream'):
                from remote_stream_client import run
                run(self,hint,config,desktop,notice,instance)
                return
            while not self.stop.is_set():
                if notice.poll() is not None:
                    self.api(config,'pc/remote/poll',dict(id=ident,instance=instance,ack=ack,stop=True),timeout=5);break
                if reply.get('stop'):break
                for event in reply.get('events',[]):
                    if event['seq']<=ack:continue
                    if mode!='control':raise ValueError('La sesión de lectura recibió una entrada inesperada.')
                    with self.input_lock:
                        if self.stop.is_set():break
                        desktop.apply(event);ack=event['seq']
                frame=desktop.capture();count+=1
                body={'id':ident,'instance':instance,'ack':ack,'frame':base64.b64encode(frame).decode('ascii')}
                try:
                    reply=self.api(config,'pc/remote/poll',body,timeout=5);last_contact=time.monotonic()
                except Exception:
                    # Do not replay inputs after a lost response. Release held keys immediately.
                    with self.input_lock:desktop.release()
                    if time.monotonic()-last_contact>=8:raise RuntimeError('Se perdió la conexión de soporte.') from None
                    reply={'events':[]}
                if self.stop.wait(.1):break
        except Exception:
            try:self.api(config,'pc/remote/poll',dict(id=ident,instance=instance,ack=ack,error=True),timeout=5)
            except Exception:pass
            print('Soporte remoto detenido: escritorio no disponible o conexión interrumpida.',flush=True)
        finally:
            if desktop is not None:
                with self.input_lock:desktop.release();self.desktop=None
            if notice is not None and notice.poll() is None:
                notice.terminate()
                try:notice.wait(timeout=3)
                except subprocess.TimeoutExpired:notice.kill()
            ready.unlink(missing_ok=True)
            print('Soporte remoto finalizado.',flush=True)

    def close(self):
        self.stop.set()
        with self.input_lock:
            if self.desktop is not None:self.desktop.release()
        if self.beacon is not None:self.beacon.join(timeout=5)
        if self.thread is not None:self.thread.join(timeout=7)
