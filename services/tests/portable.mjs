import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import net from 'node:net';
import {spawn,spawnSync} from 'node:child_process';
import {randomBytes,createHash,createCipheriv} from 'node:crypto';
import {DatabaseSync} from 'node:sqlite';
import bcrypt from 'bcryptjs';
import sharp from 'sharp';
import {restorePortable} from '../portable/restore.mjs';
const stage=path.resolve('tmp/portable-app'),root=await fs.mkdtemp(path.join(os.tmpdir(),'gmp-portable-test-')),original=await fs.readFile(path.join(stage,'portable/initial-accounts.json'));
const password=randomBytes(20).toString('hex'),backupPassword=randomBytes(20).toString('hex'),hash=b=>createHash('sha256').update(b).digest('hex');
const children=new Set();let log='';
const delay=ms=>new Promise(r=>setTimeout(r,ms));
async function freePort(){const s=net.createServer();await new Promise(r=>s.listen(0,'127.0.0.1',r));const p=s.address().port;await new Promise(r=>s.close(r));return p;}
async function config(home,port){await fs.mkdir(home,{recursive:true});await fs.writeFile(path.join(home,'config.json'),JSON.stringify({version:1,port,url:'',https:false,allowedOrigins:[],settingsKey:randomBytes(32).toString('hex')}));}
async function launch(home,port,exe=false,args=[],input,exeName='Servicios-GrupoMiPan.exe'){
 log='';const p=spawn(exe?path.join(home,exeName):process.execPath,exe?args:['--disable-warning=ExperimentalWarning','portable/entry.mjs',...args],{cwd:stage,env:{...process.env,GMP_HOME:home,GMP_NO_BROWSER:'1'},windowsHide:true,stdio:['pipe','pipe','pipe']});children.add(p);p.stdout.on('data',b=>log+=b);p.stderr.on('data',b=>log+=b);
 if(input)p.stdin.end(input+'\n');
 for(let i=0;i<300;i++){if(p.exitCode!==null)throw new Error('Inicio falló: '+log);try{const r=await fetch(`http://127.0.0.1:${port}/api/health`,{signal:AbortSignal.timeout(2000)});if(r.ok){assert.equal((await r.json()).storage,'portable');return p;}}catch{}await delay(200);}throw new Error('Tiempo de inicio excedido: '+log);
}
async function stop(p){if(p.exitCode!==null)return;const done=new Promise(r=>p.once('exit',r));if(process.platform==='win32')spawnSync('taskkill',['/PID',String(p.pid),'/T','/F'],{stdio:'ignore'});else p.kill();await done;children.delete(p);}
function client(port){let cookie='',csrf='';const base=`http://127.0.0.1:${port}`;return {
 async req(url,method='GET',body,extra={}){const r=await fetch(base+'/api'+url,{method,headers:{Origin:base,...(cookie?{Cookie:cookie}:{}),...(csrf?{'X-CSRF-Token':csrf}:{}),...(body===undefined?{}:{'Content-Type':'application/json'}),...extra},body:body===undefined?undefined:JSON.stringify(body)});const set=r.headers.get('set-cookie');if(set)cookie=set.split(';')[0];return r;},
 async json(url,method='GET',body,expected=200){const r=await this.req(url,method,body);const j=await r.json();assert.equal(r.status,expected,JSON.stringify(j));return j;},
 async login(){await this.json('/auth/login','POST',{email:'sistemas@grupomipan.com',password});const me=await this.json('/auth/me');csrf=me.csrf;return me;}
};}
try{
 console.log('Portable: inicio sin PostgreSQL, cuentas y persistencia');
 await fs.writeFile(path.join(stage,'portable/initial-accounts.json'),JSON.stringify({version:2,accounts:[{email:'sistemas@grupomipan.com',passwordHash:await bcrypt.hash(password,12)},{email:'soporte@grupomipan.com',passwordHash:await bcrypt.hash(password,12)}]}));
 const home=path.join(root,'origen'),port=await freePort();await config(home,port);let server=await launch(home,port);const admin=client(port),me=await admin.login();assert.equal(me.user.name,'Mario Edwin González Flores');assert.equal(me.user.mustChangePassword,false);
 const catalogs=await admin.json('/catalogs');assert.ok(catalogs.branches.length);assert.equal((await fetch(`http://127.0.0.1:${port}/logo-grupo-mi-pan.png`)).status,200);assert.match(await (await fetch(`http://127.0.0.1:${port}`)).text(),/<div id="root">/);
 const badOrigin=await admin.req('/dashboard','GET',undefined,{Origin:'https://evil.example'});assert.equal(badOrigin.status,403);
 const missingCsrf=await admin.req('/admin/backup','POST',{password:backupPassword},{'X-CSRF-Token':''});assert.equal(missingCsrf.status,403);
 const tech=client(port);await tech.json('/auth/login','POST',{email:'soporte@grupomipan.com',password});assert.equal((await tech.json('/auth/me')).user.mustChangePassword,true);await tech.json('/admin/users','GET',undefined,403);
 const body={serviceDate:'2026-10-15',startTime:'09:00',endTime:'10:00',branchId:catalogs.branches[0].id,typeId:'3',requester:'Prueba portable',requesterEmail:'prueba@example.test',area:'Sistemas',ticket:'portatil',ticketId:'',ticketUrl:'',status:'PENDIENTE_FIRMA',details:{oldLocation:'Almacén',newLocation:'Oficina',diagnosis:'Reubicación',result:'Correcto',pendingAcknowledged:true},actions:[{description:'Reubicar y probar',minutes:45}],materials:[]};
 console.log('Portable: 8 folios simultáneos, búsqueda y firma única');
 const created=await Promise.all(Array.from({length:8},()=>admin.json('/services','POST',body,201)));assert.equal(new Set(created.map(s=>s.folio)).size,8);const id=created[0].id;
 assert.equal((await admin.json('/services?q=PORTATIL')).total,8);
 const oauthSecret=randomBytes(20).toString('hex');await admin.json('/zoho/config','PUT',{enabled:false,region:'US',organizationId:'123456',clientId:'prueba-portable',clientSecret:oauthSecret,refreshToken:oauthSecret});
 const techImage=await sharp(Buffer.from('<svg width="600" height="240"><rect width="600" height="240" fill="white"/><path d="M30 180 Q130 20 220 130 T500 70" fill="none" stroke="black" stroke-width="5"/></svg>')).png().toBuffer();await admin.json('/profile/signature','PUT',{image:'data:image/png;base64,'+techImage.toString('base64'),confirmed:true});
 const request=await admin.json(`/services/${id}/signature-request`,'POST',{applyTechnicianSignature:true}),token=new URL(request.url).searchParams.get('sign');
 const png=await sharp(Buffer.from('<svg width="600" height="240"><rect width="600" height="240" fill="white"/><path d="M30 180 Q130 20 220 130 T500 70" fill="none" stroke="black" stroke-width="5"/></svg>')).png().toBuffer();
 const sign={name:'Firmante portable',accepted:true,png:'data:image/png;base64,'+png.toString('base64'),vectors:[Array.from({length:12},(_,i)=>({x:.1+i*.05,y:.5+i*.01}))]};
 const anonymous=client(port),signed=await Promise.all([anonymous.req('/public/sign/'+token,'POST',sign),anonymous.req('/public/sign/'+token,'POST',sign)]);assert.equal(signed.filter(r=>r.status===201).length,1,JSON.stringify(await Promise.all(signed.map(r=>r.json()))));
 const file=path.join(home,'data/servicios.sqlite');let pdfPath,pdfHash,adminHash;
 for(let i=0;i<100;i++){const db=new DatabaseSync(file,{readOnly:true});const v=db.prepare('SELECT pdfPath,pdfHash FROM DocumentVersion WHERE serviceId=?').get(id);db.close();if(v?.pdfPath){pdfPath=v.pdfPath;pdfHash=v.pdfHash;break;}await delay(200);}
 assert.ok(pdfPath,'El worker debe generar PDF');assert.equal(hash(await fs.readFile(path.join(home,'data',pdfPath))),pdfHash);
 await stop(server);const sql=new DatabaseSync(file);try{assert.equal(sql.prepare('SELECT count(*) n FROM Signature').get().n,1);assert.equal(sql.prepare('SELECT count(*) n FROM EmailNotification').get().n,2);adminHash=sql.prepare('SELECT passwordHash FROM User WHERE email=?').get('sistemas@grupomipan.com').passwordHash;assert.throws(()=>sql.exec("UPDATE Signature SET signer='cambio'"),/inmutables/);assert.throws(()=>sql.exec('DELETE FROM AuditLog'),/inmutable/);assert.throws(()=>sql.exec("UPDATE DocumentVersion SET pdfHash='cambio' WHERE pdfPath IS NOT NULL"),/inmutables/);}finally{sql.close();}server=await launch(home,port);
 console.log('Portable: descarga cifrada, manipulación, restauración y reinicio');
 await admin.json('/admin/backup','POST',{password:'corta'},400);
 const r=await admin.req('/admin/backup','POST',{password:backupPassword});assert.equal(r.status,200,await r.clone().text());assert.match(r.headers.get('content-disposition'),/gmpportable/);const bytes=Buffer.from(await r.arrayBuffer()),backupFile=path.join(root,'test.gmpportable');await fs.writeFile(backupFile,bytes);
 await assert.rejects(()=>restorePortable(backupFile,path.join(root,'wrong'),backupPassword+'x'),/incorrecta|alterado/);
 const altered=Buffer.from(bytes);altered[50]^=1;await fs.writeFile(path.join(root,'alterado.gmpportable'),altered);await assert.rejects(()=>restorePortable(path.join(root,'alterado.gmpportable'),path.join(root,'alterado'),backupPassword),/incorrecta|alterado/);
 await assert.rejects(()=>restorePortable(backupFile,home,backupPassword),/ya contiene datos/);
 const restored=path.join(root,'destino'),restoredPort=await freePort();await config(restored,restoredPort);await restorePortable(backupFile,restored,backupPassword);
 const recovered=new DatabaseSync(path.join(restored,'data/servicios.sqlite'),{readOnly:true});assert.equal(recovered.prepare('SELECT count(*) n FROM ServiceOrder').get().n,8);assert.equal(recovered.prepare('SELECT count(*) n FROM Session').get().n,0);assert.equal(recovered.prepare('SELECT passwordHash FROM User WHERE email=?').get('sistemas@grupomipan.com').passwordHash,adminHash);recovered.close();assert.equal(hash(await fs.readFile(path.join(restored,'data',pdfPath))),pdfHash);
 const dest=await launch(restored,restoredPort);const recoveredClient=client(restoredPort);await recoveredClient.login();const oauth=await recoveredClient.json('/zoho/config');assert.equal(oauth.configured,true);assert.equal(oauth.clientSecret,'');assert.equal(oauth.refreshToken,'');await stop(dest);
 await stop(server);server=await launch(home,port);await client(port).login();await stop(server);
 await fs.mkdir('tmp/qa',{recursive:true});await fs.copyFile(backupFile,'tmp/qa/portable-test.gmpportable');
 if(process.argv.includes('--exe')){
  console.log('Portable: ejecutable real, extracción automática y datos restaurados');
  const networkConfig=path.join(restored,'config.json'),legacyConfig=JSON.parse(await fs.readFile(networkConfig,'utf8')),preservedKey=legacyConfig.settingsKey;delete legacyConfig.version;delete legacyConfig.allowedOrigins;legacyConfig.port=String(legacyConfig.port);await fs.writeFile(networkConfig,JSON.stringify(legacyConfig));
  await fs.copyFile('release/Servicios-GrupoMiPan.exe',path.join(restored,'Servicios-GrupoMiPan.exe'));const p=await launch(restored,restoredPort,true);await client(restoredPort).login();const sr=new DatabaseSync(path.join(restored,'data/servicios.sqlite'),{readOnly:true});assert.equal(sr.prepare('SELECT count(*) n FROM ServiceOrder').get().n,8);assert.equal(sr.prepare('SELECT passwordHash FROM User WHERE email=?').get('sistemas@grupomipan.com').passwordHash,adminHash);sr.close();await stop(p);
  const upgradedConfig=JSON.parse(await fs.readFile(networkConfig,'utf8'));assert.equal(upgradedConfig.version,1);assert.equal(upgradedConfig.port,restoredPort);assert.equal(upgradedConfig.settingsKey,preservedKey);assert.ok((await fs.readdir(restored)).some(n=>n.startsWith('config.json.antes-de-actualizar-')));
  const drag=path.join(root,'restaurar-desde-exe'),dragPort=await freePort();await config(drag,dragPort);await fs.copyFile('release/Servicios-GrupoMiPan.exe',path.join(drag,'Servicios-GrupoMiPan.exe'));const restoredExe=await launch(drag,dragPort,true,[backupFile],backupPassword);await client(dragPort).login();assert.equal(hash(await fs.readFile(path.join(drag,'data',pdfPath))),pdfHash);await stop(restoredExe);
  const fresh=path.join(root,'exe-nuevo'),freshPort=await freePort();await fs.mkdir(fresh);await fs.writeFile(path.join(fresh,'config.json'),JSON.stringify({port:String(freshPort)}));await fs.copyFile('release/Servicios-GrupoMiPan.exe',path.join(fresh,'Servicios-GrupoMiPan.exe'));const freshExe=await launch(fresh,freshPort,true);const first=new DatabaseSync(path.join(fresh,'data/servicios.sqlite'),{readOnly:true});const profiles=first.prepare('SELECT email,name,roleId,mustChangePassword FROM User ORDER BY email').all();assert.equal(profiles.length,2);assert.equal(profiles[0].name,'Mario Edwin González Flores');assert.equal(profiles[0].roleId,'ADMIN');assert.equal(profiles[1].name,'Antonio Ismael González Aparicio');assert.equal(profiles[1].roleId,'TECH');assert.equal(profiles[1].mustChangePassword,1);first.close();await stop(freshExe);assert.match(JSON.parse(await fs.readFile(path.join(fresh,'config.json'),'utf8')).settingsKey,/^[a-f0-9]{64}$/);
  console.log('Portable: EXE de recuperación, clave perdida con datos y SMTP/OAuth cifrados');
  const beforeRecovery=JSON.parse(await fs.readFile(networkConfig,'utf8')),iv=randomBytes(12),cipher=createCipheriv('aes-256-gcm',Buffer.from(beforeRecovery.settingsKey,'hex'),iv),encrypted=Buffer.concat([iv,cipher.update('smtp-de-prueba'),cipher.final(),cipher.getAuthTag()]).toString('base64');
  const offline=new DatabaseSync(path.join(restored,'data/servicios.sqlite'));try{offline.prepare('INSERT INTO AppSetting(key,value) VALUES(?,?)').run('smtp',JSON.stringify({host:'127.0.0.1',port:1,secure:false,user:'prueba',from:'prueba@example.test',password:encrypted}));}finally{offline.close();}
  for(const name of await fs.readdir(restored))if(name.startsWith('config.json.antes-de-actualizar-'))await fs.unlink(path.join(restored,name));
  await fs.writeFile(networkConfig,JSON.stringify({...beforeRecovery,settingsKey:'clave-perdida'}));await fs.copyFile('release/Servicios-GrupoMiPan.exe',path.join(restored,'Recuperar-GrupoMiPan.exe'));
  const recovering=await launch(restored,restoredPort,true,[],undefined,'Recuperar-GrupoMiPan.exe'),recoveryClient=client(restoredPort);await recoveryClient.login();const recoveredSettings=await recoveryClient.json('/admin/settings');assert.equal(recoveredSettings.smtp.passwordConfigured,false);assert.ok(recoveredSettings.warnings.length);assert.equal((await recoveryClient.json('/zoho/config')).configured,false);await recoveryClient.json('/audit');
  const afterRecovery=JSON.parse(await fs.readFile(networkConfig,'utf8'));assert.notEqual(afterRecovery.settingsKey,beforeRecovery.settingsKey);assert.match(afterRecovery.settingsKey,/^[a-f0-9]{64}$/);assert.equal(hash(await fs.readFile(path.join(restored,'data',pdfPath))),pdfHash);
  await recoveryClient.json('/admin/smtp','PUT',{host:'127.0.0.1',port:1,secure:false,user:'prueba',password:randomBytes(20).toString('hex'),from:'prueba@example.test'});assert.equal((await recoveryClient.json('/admin/settings')).smtp.passwordConfigured,true);await recoveryClient.json('/zoho/config','PUT',{enabled:false,region:'US',organizationId:'123456',clientId:'prueba',clientSecret:oauthSecret,refreshToken:oauthSecret});assert.equal((await recoveryClient.json('/zoho/config')).configured,true);await stop(recovering);
  const preserved=new DatabaseSync(path.join(restored,'data/servicios.sqlite'),{readOnly:true});try{assert.equal(preserved.prepare('SELECT count(*) n FROM ServiceOrder').get().n,8);assert.equal(preserved.prepare('SELECT passwordHash FROM User WHERE email=?').get('sistemas@grupomipan.com').passwordHash,adminHash);assert.equal(preserved.prepare("SELECT count(*) n FROM AuditLog WHERE action='SETTINGS_KEY_RECOVERED'").get().n,1);assert.equal(preserved.prepare("SELECT count(*) n FROM AppSetting WHERE key LIKE 'recovery:%:smtp'").get().n,1);assert.equal(preserved.prepare("SELECT count(*) n FROM ZohoIntegration WHERE id LIKE 'recovery:%'").get().n,1);}finally{preserved.close();}
  assert.equal((await fs.readdir(path.join(restored,'recuperacion-clave'))).length,1);const repeated=await launch(restored,restoredPort,true,[],undefined,'Recuperar-GrupoMiPan.exe');await client(restoredPort).login();await stop(repeated);assert.equal(JSON.parse(await fs.readFile(networkConfig,'utf8')).settingsKey,afterRecovery.settingsKey);assert.equal((await fs.readdir(path.join(restored,'recuperacion-clave'))).length,1);
 }
 console.log('PASS: portable sin instalación, folios concurrentes, CSRF/CORS, roles, firma única, PDF inmutable, cola, respaldo cifrado, restauración y persistencia'+(process.argv.includes('--exe')?', EXE real.':'.'));
}catch(e){console.error('FAIL portable:',e);throw e;}finally{
 for(const p of children)await stop(p);await fs.writeFile(path.join(stage,'portable/initial-accounts.json'),original);await fs.rm(root,{recursive:true,force:true,maxRetries:10,retryDelay:250});
}
