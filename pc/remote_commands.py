"""Durable receipt before administrative execution; never replay after interruption."""
import hashlib
import json
import os
import re
from pathlib import Path

class Worker:
    def __init__(self,home,api):self.home=Path(home);self.api=api;self.marker=self.home/'remote-operation.json'
    def poll(self,config,hint):
        from agent import atomic_json
        if self.marker.exists():
            report=json.loads(self.marker.read_text('utf-8'))
            if report.get('state')=='executing':report.update(state='unknown',detail='La operación se interrumpió; revisa la PC antes de volver a solicitarla.',result={})
            try:self.api(config,'pc/remote-task/finish',report,timeout=5)
            except Exception as error:
                if getattr(error,'status',0) not in (400,403,404):raise
            self.marker.unlink();return
        if not hint:return
        if not isinstance(hint.get('id'),str) or not re.fullmatch('[0-9a-f]{32}',hint['id']):raise ValueError('Identificador de operación inválido.')
        report={'id':hint['id'],'state':'executing','detail':'Resultado pendiente.','result':{}}
        atomic_json(self.marker,report)
        try:
            command=self.api(config,'pc/remote-task/claim',{'id':hint['id']},timeout=5)
            print('PRINTER-TAB · Administración TI: '+str(command['action']),flush=True)
            if command['action']=='send_file':
                p=command['payload'];data=self.api(config,'pc/remote/file/'+hint['id'],binary=True,timeout=15)
                if len(data)>10*1024*1024 or len(data)!=p['size'] or hashlib.sha256(data).hexdigest()!=p['sha256']:raise ValueError('El archivo no coincide con su verificación.')
                if not isinstance(p['name'],str) or re.search(r'[<>:"/\\|?*\x00-\x1f]',p['name']) or p['name'] in ('.','..'):raise ValueError('Nombre de archivo no permitido.')
                folder=self.home/'support-files'/hint['id'];folder.mkdir(parents=True,exist_ok=True)
                destination=folder/p['name']
                if destination.parent.resolve()!=folder.resolve():raise ValueError('Destino de archivo no permitido.')
                temporary=folder/'transfer.tmp';temporary.write_bytes(data);os.replace(temporary,destination)
                if os.name=='nt':
                    try:Path(str(destination)+':Zone.Identifier').write_text('[ZoneTransfer]\nZoneId=3\n')
                    except OSError:pass
                state,detail,result='completed','Archivo recibido en la carpeta de soporte; no se ejecutó.',{'file':str(destination)}
            else:
                from windows_admin import execute
                state,detail,result=execute(command['action'],command['payload'])
            report.update(state=state,detail=detail,result=result)
        except ValueError as error:report.update(state='error',detail=str(error)[:220])
        except Exception:report.update(state='unknown',detail='Sin confirmación. Revisa la PC; la operación no se repetirá automáticamente.')
        finally:atomic_json(self.marker,report)
