"""Panel-owned updater, independent of printing. Never installs in this worker."""
import json,os,time
from pathlib import Path
from contextlib import contextmanager
import managed_updates as updates
from version import VERSION

@contextmanager
def exclusive(home):
    import msvcrt
    file=(home/'update-poll.lock').open('a+b')
    try:
        if file.tell()==0:file.write(b'0');file.flush()
        file.seek(0)
        try:msvcrt.locking(file.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:yield False;return
        try:yield True
        finally:file.seek(0);msvcrt.locking(file.fileno(),msvcrt.LK_UNLCK,1)
    finally:file.close()

def clear_pause(home):
    (home/'update-pause-request.json').unlink(missing_ok=True)
    (home/'update-pause-ack.json').unlink(missing_ok=True)

def agent_pause(home,broker=None):
    from agent import atomic_json
    home=Path(home);request=home/'update-pause-request.json'
    value=json.loads(request.read_text('utf-8')) if request.exists() else {}
    active=isinstance(value.get('id'),str) and value.get('expires',0)>time.time()
    if broker is not None:
        with broker.lock:broker.updating=active
    if active:atomic_json(home/'update-pause-ack.json',{'id':value['id'],'pid':os.getpid(),'updated':time.time()})
    else:(home/'update-pause-ack.json').unlink(missing_ok=True)
    return active


def poll(home,body):
    from agent import api,atomic_json
    home=Path(home);config_path=home/'agent.json'
    if not config_path.exists():return {'ready':False}
    config=json.loads(config_path.read_text('utf-8'))
    with exclusive(home) as locked:
        if not locked:return {'ready':False,'message':'Otra comprobación de actualización sigue en curso.'}
        response=api(config,'pc/update-poll',updates.heartbeat(home),timeout=8)
        task=response.get('update');path=home/'update-ready.json'
        if path.exists():
            previous=json.loads(path.read_text('utf-8'))
            if previous.get('server_id')!=config.get('server_id'):raise ValueError('La actualización preparada corresponde a otro servidor.')
            if updates.version(VERSION)>=updates.version(previous['version']):
                atomic_json(home/'last-applied-update.json',previous);path.unlink()
            elif (Path(previous['installer']).parent/'apply-result.json').exists():
                result=json.loads((Path(previous['installer']).parent/'apply-result.json').read_text('utf-8-sig'))
                api(config,'pc/update-status',{'id':previous['id'],'status':'error','message':'No se confirmó la nueva versión. Código instalador: '+str(result.get('exit_code','desconocido'))+'. Revisa setup.log y el diagnóstico de instalación.'},timeout=8);path.unlink();clear_pause(home);return {'ready':False,'message':'La actualización falló; el panel conserva el detalle del instalador.'}
        if not task:
            clear_pause(home);return {'ready':False}
        if updates.local_server_active(home):return {'ready':False,'message':'Este equipo aloja el servidor; usa el instalador de servidor.'}
        record=json.loads(path.read_text('utf-8')) if path.exists() else None
        if not record or record.get('id')!=task['id']:
            api(config,'pc/update-status',{'id':task['id'],'status':'downloading','message':'El panel descarga y verifica la actualización; no requiere activar impresión.'},timeout=8)
            try:
                record=updates.stage(home,config,task);atomic_json(path,record)
                api(config,'pc/update-status',{'id':task['id'],'status':'deferred','message':'Descarga verificada. El panel comprobará de nuevo que no haya operaciones activas antes de instalar.'},timeout=8)
                return {'ready':False,'downloaded':True}
            except Exception as error:
                api(config,'pc/update-status',{'id':task['id'],'status':'error','message':str(error)[:350]},timeout=8);raise
        allowed,message=updates.safe_to_apply(home)
        if body.get('ui_busy'):allowed,message=False,'Cierra las ventanas de operación de PRINTER-TAB para aplicar la actualización.'
        if allowed and type(body.get('agent_pid')) is int and body['agent_pid']>0:
            atomic_json(home/'update-pause-request.json',{'id':task['id'],'expires':time.time()+60})
            ack_path=home/'update-pause-ack.json'
            ack=json.loads(ack_path.read_text('utf-8')) if ack_path.exists() else {}
            if ack.get('id')!=task['id'] or ack.get('pid')!=body['agent_pid'] or time.time()-ack.get('updated',0)>30:
                allowed,message=False,'Esperando que el agente termine su operación y pause la recepción de trabajos.'
            else:allowed,message=updates.safe_to_apply(home)
        elif not allowed:clear_pause(home)
        record['ready']=allowed;atomic_json(path,record)
        api(config,'pc/update-status',{'id':task['id'],'status':'ready' if allowed else 'deferred','message':'Paquete verificado; cerrando el panel para instalar.' if allowed else message},timeout=8)
        return updates.ready(home)


def mark_apply(home,body):
    from agent import api
    home=Path(home);state=body.get('status')
    if state not in ('installing','error'):raise ValueError('Estado de aplicación inválido.')
    path=home/'update-ready.json'
    if not path.exists():return {'ok':False}
    record=json.loads(path.read_text('utf-8'));config=json.loads((home/'agent.json').read_text('utf-8'))
    if record.get('server_id')!=config.get('server_id'):raise ValueError('La actualización corresponde a otro servidor.')
    result=api(config,'pc/update-status',{'id':record['id'],'status':state,'message':('El panel cierra y entrega el paquete verificado al instalador.' if state=='installing' else str(body.get('message','No se pudo iniciar el instalador.'))[:350])},timeout=8)
    if state=='error':path.unlink();clear_pause(home)
    return result
