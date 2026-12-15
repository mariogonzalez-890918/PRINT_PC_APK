"""Real Node/SQLite and Python gateway on ephemeral loopback ports; no installed accounts or printers."""
from contextlib import closing
import hashlib
import http.cookiejar
import json
import os
from pathlib import Path
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'pc'))
from hub import Service,Server
from unified_services import inspect,migrate,Manager

class UnifiedIntegration(unittest.TestCase):
    def test_real_migration_login_pdf_association_backup_and_8090_is_unused(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);old=root/'Datos-ServiciosMiPan';password=secrets.token_urlsafe(24)
            seed=subprocess.run(['node','--disable-warning=ExperimentalWarning','tests/unified-seed.mjs'],input=json.dumps({'home':str(old),'password':password}),encoding='utf-8',capture_output=True,cwd=ROOT/'services')
            self.assertEqual(seed.returncode,0,seed.stderr)
            ids=json.loads(seed.stdout);before=inspect(old);hub=Service(root/'JADPrint/hub');hub.create_owner('owner@example.test',password)
            store=hub.ti;brand=store.add_catalog({'catalog':'brands','name':'QA marca'})['id'];model=store.add_catalog({'catalog':'models','brand_id':brand,'name':'QA modelo'})['id'];catalog=store.catalogs();kind=next(t for t in catalog['types'] if t['name']=='Computadora de escritorio');branch=next(b for b in catalog['branches'] if b['name'].upper()=='EJIDOS')
            printer_assets=[]
            for name,serial in [('PC histórica','ORIGINAL-1'),('PC destino','DESTINO-2')]:
                printer_assets.extend(store.create({'category_id':kind['category_id'],'type_id':kind['id'],'brand_id':brand,'model_id':model,'kind':'Activo inventariable','connection':'USB','state':'Operativo','branch_id':branch['id'],'area':'TI','description':name,'units':[{'serial_number':serial,'patrimonial_id':'PAT-'+serial}]},'owner@example.test')['ids'])
            server=Server(('127.0.0.1',0),hub);base='http://127.0.0.1:'+str(server.server_port)
            ctl=Manager(hub,Path(os.environ.get('PRINTER_TAB_TEST_SERVICES_APP',str(ROOT/'.build/services-app'))));hub.services_manager=ctl
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                report=migrate(hub.home,old,before['fingerprint'],'MIGRAR');self.assertEqual(report['counts']['Signature'],1)
                ctl.start([base]);self.assertNotEqual(ctl.port,8090)
                for _ in range(120):
                    try:
                        with urllib.request.urlopen(base+'/servicios/api/health',timeout=2) as r:
                            if r.status==200:break
                    except (OSError,urllib.error.URLError):time.sleep(.25)
                else:self.fail('El módulo no inició: '+str(ctl.process.poll()))
                jar=http.cookiejar.CookieJar();client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
                csrf=''
                def call(path,body=None,method=None,headers=None):
                    req=urllib.request.Request(base+'/servicios/api'+path,data=None if body is None else json.dumps(body).encode(),method=method or ('POST' if body is not None else 'GET'),headers={'Content-Type':'application/json','Origin':base,'X-CSRF-Token':csrf,**(headers or {})})
                    with client.open(req,timeout=30) as response:return response.headers,response.read()
                call('/auth/login',{'email':'migration@example.test','password':password});self.assertEqual(next(iter(jar)).path,'/servicios')
                _,raw=call('/auth/me');csrf=json.loads(raw)['csrf']
                _,raw=call('/printer-tab/sync',{});preview=json.loads(raw);self.assertEqual(preview['summary']['matched'],2);self.assertEqual(preview['summary']['new'],0)
                call('/printer-tab/sync',{'commit':True,'preview':preview['preview']})
                _,raw=call('/assets');self.assertEqual(len(json.loads(raw)),2)
                _,raw=call('/services/'+ids['service']);sheet=json.loads(raw);self.assertEqual(sheet['status'],'CONCLUIDO')
                _,pdf=call('/services/'+ids['service']+'/documents/'+ids['version']);self.assertEqual(pdf,(old/'data/documents/original.pdf').read_bytes())
                call('/services/'+ids['service']+'/asset-link',{'assetId':ids['second'],'revision':sheet['revision'],'confirm':True})
                _,raw=call('/services/'+ids['service']);self.assertEqual(json.loads(raw)['assetId'],ids['second'])
                _,again=call('/services/'+ids['service']+'/documents/'+ids['version']);self.assertEqual(again,pdf)
                login=urllib.request.Request(base+'/api/login',data=json.dumps({'email':'owner@example.test','password':password}).encode(),headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(login) as response:printer_token=json.load(response)['token']
                def access(action=None,printer_password=None,new_password=None,authenticated=True):
                    payload=None if action is None else {'email':'migration@example.test','action':action,'printerPassword':printer_password,'password':new_password,'confirm':True}
                    req=urllib.request.Request(base+'/api/admin/ti/services-access',data=None if payload is None else json.dumps(payload).encode(),headers={'Content-Type':'application/json',**({'Authorization':'Bearer '+printer_token} if authenticated else {})})
                    with urllib.request.urlopen(req,timeout=30) as response:return json.load(response)
                account=access()['users'][0];self.assertEqual(account['email'],'migration@example.test');self.assertNotIn('passwordHash',account)
                with self.assertRaises(urllib.error.HTTPError) as denied:access('reset',password,'unauthorized-reset',False)
                self.assertEqual(denied.exception.code,403)
                with self.assertRaises(urllib.error.HTTPError) as denied:access('reset','incorrect-root-password','never-applied-password')
                self.assertEqual(denied.exception.code,403)
                call('/auth/logout',{})
                for _ in range(5):
                    with self.assertRaises(urllib.error.HTTPError) as denied:call('/auth/login',{'email':'migration@example.test','password':'incorrect-service-password'})
                    self.assertEqual(denied.exception.code,401)
                self.assertTrue(access()['users'][0]['blocked'])
                with self.assertRaises(urllib.error.HTTPError) as denied:call('/auth/login',{'email':'migration@example.test','password':password})
                self.assertEqual(denied.exception.code,401)
                throttled=False
                for _ in range(20):
                    with self.assertRaises(urllib.error.HTTPError) as denied:call('/auth/login',{'email':'migration@example.test','password':'incorrect-service-password'})
                    self.assertIn(denied.exception.code,(401,429));throttled=throttled or denied.exception.code==429
                self.assertTrue(throttled)
                self.assertTrue(access('unlock',password)['ok']);self.assertFalse(access()['users'][0]['blocked'])
                call('/auth/login',{'email':'migration@example.test','password':password});_,raw=call('/auth/me');csrf=json.loads(raw)['csrf']
                new_password=secrets.token_urlsafe(20);self.assertTrue(access('reset',password,new_password)['passwordChanged'])
                with self.assertRaises(urllib.error.HTTPError) as denied:call('/auth/me')
                self.assertEqual(denied.exception.code,401)
                with self.assertRaises(urllib.error.HTTPError) as denied:call('/auth/login',{'email':'migration@example.test','password':password})
                self.assertEqual(denied.exception.code,401)
                call('/auth/login',{'email':'migration@example.test','password':new_password});_,raw=call('/auth/me');identity=json.loads(raw);csrf=identity['csrf'];self.assertEqual(identity['user']['roleId'],'ADMIN');self.assertTrue(identity['user']['mustChangePassword'])
                call('/auth/password',{'current':new_password,'password':password})
                _,raw=call('/auth/me');csrf=json.loads(raw)['csrf'];self.assertFalse(json.loads(raw)['user']['mustChangePassword'])
                _,unchanged_pdf=call('/services/'+ids['service']+'/documents/'+ids['version']);self.assertEqual(unchanged_pdf,pdf)
                print('PASS recuperación de acceso: bloqueo real, autorización del dueño, desbloqueo, contraseña nueva, sesiones revocadas, rol y PDF conservados.')
                history=urllib.request.Request(base+'/api/admin/ti/service-history?id='+printer_assets[1],headers={'Authorization':'Bearer '+printer_token})
                try:
                    with urllib.request.urlopen(history) as response:self.assertEqual(json.load(response)['items'][0]['id'],ids['service'])
                except urllib.error.HTTPError as error:self.fail('Historial: '+error.read().decode())
                with self.assertRaises(urllib.error.HTTPError) as denied:call('/services/'+ids['service']+'/asset-link',{'assetId':ids['asset'],'revision':sheet['revision'],'confirm':True})
                self.assertEqual(denied.exception.code,409)
                try:
                    with urllib.request.urlopen(base+'/servicios/',timeout=5) as r:
                        html=r.read().decode();self.assertIn('/servicios/assets/',html)
                except urllib.error.HTTPError as error:self.fail('Frontend '+error.url+': '+str(error.headers)+' '+error.read().decode())
                with self.assertRaises(urllib.error.HTTPError) as denied:call('/services/'+ids['service']+'/asset-link',{'assetId':ids['asset'],'revision':2,'confirm':True},headers={'X-CSRF-Token':'wrong'})
                self.assertEqual(denied.exception.code,403)
                headers,backup=call('/admin/backup',{'password':password});self.assertTrue(backup.startswith(b'GMPPORT1'))
                backup_file=root/'key-recovery.gmpportable';backup_file.write_bytes(backup)
                original_key=(old/'data/.clave-servidor').read_bytes();(old/'data/.clave-servidor').unlink();old_database_hash=hashlib.sha256((old/'data/servicios.sqlite').read_bytes()).hexdigest()
                unauthorized=urllib.request.Request(base+'/api/admin/ti/services-recover-key',data=json.dumps({'path':str(old),'confirmation':'RECUPERAR CLAVE'}).encode(),headers={'Content-Type':'application/json'})
                with self.assertRaises(urllib.error.HTTPError) as denied:urllib.request.urlopen(unauthorized)
                self.assertEqual(denied.exception.code,403);self.assertFalse((old/'data/.clave-servidor').exists())
                def recover_key(passphrase):
                    req=urllib.request.Request(base+'/api/admin/ti/services-recover-key',data=json.dumps({'path':str(old),'backup':str(backup_file),'password':passphrase,'confirmation':'RECUPERAR CLAVE'}).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+printer_token})
                    with urllib.request.urlopen(req,timeout=60) as response:return json.load(response)
                with self.assertRaises(urllib.error.HTTPError) as denied:recover_key('wrong-backup-password')
                self.assertEqual(denied.exception.code,400);self.assertFalse((old/'data/.clave-servidor').exists());self.assertEqual(hashlib.sha256((old/'data/servicios.sqlite').read_bytes()).hexdigest(),old_database_hash)
                self.assertTrue(recover_key(password)['ok']);self.assertEqual((old/'data/.clave-servidor').read_bytes(),original_key);self.assertEqual(hashlib.sha256((old/'data/servicios.sqlite').read_bytes()).hexdigest(),old_database_hash)
                boundary='QA'+secrets.token_hex(12)
                parts=[]
                for name,value in [('password',password),('confirm','RESTAURAR')]:parts.append(('--'+boundary+'\r\nContent-Disposition: form-data; name="'+name+'"\r\n\r\n'+value+'\r\n').encode())
                parts.append(('--'+boundary+'\r\nContent-Disposition: form-data; name="backup"; filename="qa.gmpportable"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()+backup+b'\r\n'+('--'+boundary+'--\r\n').encode())
                previous=ctl.process
                upload=urllib.request.Request(base+'/servicios/api/admin/restore',data=b''.join(parts),headers={'Content-Type':'multipart/form-data; boundary='+boundary,'X-CSRF-Token':csrf,'Origin':base})
                with client.open(upload,timeout=30) as response:self.assertEqual(response.status,200)
                for _ in range(160):
                    if ctl.process is not previous and ctl.status()['running']:
                        try:
                            with urllib.request.urlopen(base+'/servicios/api/health',timeout=2) as ready:self.assertEqual(ready.status,200)
                            call('/auth/login',{'email':'migration@example.test','password':password});_,raw=call('/auth/me');csrf=json.loads(raw)['csrf']
                            _,again=call('/services/'+ids['service']+'/documents/'+ids['version']);self.assertEqual(again,pdf);break
                        except (OSError,urllib.error.URLError):pass
                    time.sleep(.25)
                else:self.fail('No reinició Servicios después de restaurar su respaldo: '+str(ctl.status()))
                self.assertEqual(inspect(old)['fingerprint'],before['fingerprint'])
                with closing(sqlite3.connect(Path(report['destination'])/'data/servicios.sqlite')) as db:
                    self.assertEqual(db.execute('SELECT COUNT(*) FROM Signature').fetchone()[0],1)
                    self.assertEqual(db.execute('SELECT pdfHash FROM DocumentVersion').fetchone()[0],hashlib.sha256(pdf).hexdigest())
                print('PASS integración real: copia completa, autenticación/CSRF, coincidencias sin duplicados, historial en Printer Tab, hoja firmada, cambio de equipo, PDF intacto, respaldo/restauración con reinicio, prefijo web y puerto 8090 sin uso.')
            finally:
                ctl.stop();server.shutdown();server.server_close();thread.join(timeout=5)

if __name__=='__main__':unittest.main()
