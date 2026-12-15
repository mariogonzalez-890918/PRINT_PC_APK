import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import net from 'node:net';
import {spawn,spawnSync} from 'node:child_process';
import {randomBytes,createHash} from 'node:crypto';
import {DatabaseSync} from 'node:sqlite';
import bcrypt from 'bcryptjs';
let unifiedKey='',unifiedId='';
const stage=path.resolve(process.env.UNIFIED_APP_PATH||'tmp/portable-app'),stageOnly=process.argv.includes('--stage'),root=await fs.mkdtemp(path.join(os.tmpdir(),'mipan-printer-integration-')),children=[];
const probe=net.createServer();await new Promise(r=>probe.listen(0,'0.0.0.0',r));const port=probe.address().port;await new Promise(r=>probe.close(r));const base='http://127.0.0.1:'+port;
const password=randomBytes(20).toString('hex'),pause=ms=>new Promise(r=>setTimeout(r,ms));
async function stop(p){if(!p||p.exitCode!==null)return;if(p.unified){p.stdin.write('shutdown\n');for(let i=0;i<150&&p.exitCode===null;i++)await pause(100);assert.equal(p.exitCode,0,'cierre supervisado');return;}spawnSync('taskkill',['/PID',String(p.pid),'/T','/F'],{stdio:'ignore'});for(let i=0;i<50&&p.exitCode===null;i++)await pause(100);}
function client(){let cookie='',csrf='';return {async api(url,method='GET',body,status=200){const r=await fetch(base+'/api'+url,{method,headers:{Origin:base,Cookie:cookie,'X-CSRF-Token':csrf,...(body===undefined?{}:{'Content-Type':'application/json'})},body:body===undefined?undefined:JSON.stringify(body)});if(r.headers.get('set-cookie'))cookie=r.headers.get('set-cookie').split(';')[0];const data=await r.json();assert.equal(r.status,status,JSON.stringify(data));return data;},async login(){await this.api('/auth/login','POST',{email:'sistemas@grupomipan.com',password});csrf=(await this.api('/auth/me')).csrf;},async sync(){for(let i=0;i<30;i++){const r=await fetch(base+'/api/printer-tab/replicate',{method:'POST',headers:{Origin:base,Cookie:cookie,'X-CSRF-Token':csrf,'Content-Type':'application/json'},body:'{}'});const result=await r.json();if(r.status===409&&/en curso/.test(result.error||'')){await pause(200);continue;}assert.equal(r.status,200,JSON.stringify(result));return result;}throw Error('Sincronización ocupada');}};}
const home=path.join(root,'Datos-ServiciosMiPan'),dbFile=path.join(home,'data/servicios.sqlite');
async function launchNode(){if(stageOnly){await fs.mkdir(home,{recursive:true});await fs.writeFile(path.join(home,'servidor.json'),JSON.stringify({port}));}let log='';const p=spawn(stageOnly?(process.env.UNIFIED_APP_PATH?path.join(stage,'runtime/node.exe'):process.execPath):path.join(root,'Servicios-Test.exe'),stageOnly?['portable/entry.mjs']:[],{cwd:stageOnly?stage:root,env:{...process.env,GMP_HOME:home,GMP_MANAGED:'1',GMP_NO_BROWSER:'1',GMP_TEST_NO_FIREWALL:'1',GMP_TEST_PORT:String(port),...(unifiedKey?{GMP_SUPERVISED:'1',PT_UNIFIED_KEY:unifiedKey,PT_UNIFIED_ID:unifiedId}:{})},windowsHide:true,stdio:['pipe','pipe','pipe']});p.unified=!!unifiedKey;children.push(p);p.stdout.on('data',b=>log+=b);p.stderr.on('data',b=>log+=b);for(let i=0;i<600;i++){if(p.exitCode!==null)throw Error(log);if(log.includes('Este equipo:')){if((await fetch(base+'/api/health')).ok)return p;}await pause(150);}throw Error('No inició Mantenimientos: '+log);}
let printerToken='';
async function printer(endpoint,body,status=200){const r=await fetch('http://127.0.0.1:8765/api/'+endpoint,{method:body===undefined?'GET':'POST',headers:{Authorization:'Bearer '+printerToken,...(body===undefined?{}:{'Content-Type':'application/json'})},body:body===undefined?undefined:JSON.stringify(body)});const data=await r.json();assert.equal(r.status,status,JSON.stringify(data));return data;}
try{
 console.log('Integración aislada Printer Tab 8765 ↔ Mantenimientos 8090; solo datos sintéticos');
 const printerHome=path.join(root,'printer'),pkg=process.env.PRINTER_TAB_TEST_PACKAGE;
 const py=pkg?path.join(pkg,'runtime/python.exe'):path.resolve('../impresion-red/.build/python/python.exe');
 let printerLog='',printerErr='';const pp=spawn(py,[path.resolve('tests/printer-fixture.py'),printerHome],{cwd:path.resolve('../impresion-red'),env:{...process.env,...(pkg?{PRINTER_TAB_PC:path.join(pkg,'pc')}:{})},windowsHide:true,stdio:['pipe','pipe','pipe']});children.push(pp);pp.stdout.on('data',b=>printerLog+=b);pp.stderr.on('data',b=>printerErr+=b);pp.stdin.end(JSON.stringify({password,servicesPort:port})+'\n');
 for(let i=0;i<200&&!printerLog.includes('\n');i++){if(pp.exitCode!==null)throw Error(printerErr);await pause(100);}const fixture=JSON.parse(printerLog.split('\n')[0]);
 if(!stageOnly)await fs.copyFile('release/MiPan-Servicios-8090.exe',path.join(root,'Servicios-Test.exe'));
 let running=await launchNode();await stop(running);const sql=new DatabaseSync(dbFile);try{sql.prepare('UPDATE User SET passwordHash=?,mustChangePassword=0').run(await bcrypt.hash(password,12));}finally{sql.close();}running=await launchNode();
 const c=client();await c.login();printerToken=(await printer('login',{email:'printer@example.test',password})).token;
 const pairing=await printer('admin/ti/service-bridge',{confirm:true});assert.equal(pairing.key.length,43);
 const list=await printer('admin/ti/assets'),original=list.items.find(a=>a.id===fixture.ids[0]),originalBranchCount=(await printer('admin/ti/catalogs')).branches.length;
 const norm=s=>s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase();
 const branches=(await c.api('/catalogs')).branches,branch=branches.find(b=>norm(b.name)===norm(fixture.branch))||await c.api('/admin/branches','POST',{name:fixture.branch});
 const legacy=await c.api('/assets','POST',{name:original.description,branchId:branch.id,details:{serial:original.serial_number,area:'TI',technicalNotes:'Nota manual original'}},201);
 const service=await c.api('/services','POST',{serviceDate:'2026-12-01',startTime:'09:00',endTime:'10:00',branchId:branch.id,typeId:'1',assetId:legacy.id,requester:'Solicitante de prueba',requesterEmail:'qa@example.test',area:'TI',status:'BORRADOR',details:{equipmentName:legacy.name,diagnosis:'Diagnóstico original',result:'Servicio original'},actions:[{description:'Mantenimiento previo'}],materials:[]},201);
 if(process.env.UNIFIED_APP_PATH){await stop(running);unifiedKey=pairing.key;unifiedId=fixture.serverId;running=await launchNode();await c.login();assert.equal((await c.api('/printer-tab/config')).configured,true);console.log('PASS arranque integrado: datos anteriores y vinculación automática, sin abrir un segundo EXE');}
 await c.api('/printer-tab/config','PUT',{key:pairing.key});
 assert.equal((await fetch(base+'/api/printer-tab/bridge/history?serverId='+fixture.serverId+'&assetId='+original.id)).status,403);
 assert.equal((await fetch('http://127.0.0.1:8765/api/service-bridge/assets')).status,403);
 let preview=await c.api('/printer-tab/sync','POST',{});assert.equal(preview.summary.matched,1);assert.equal(preview.summary.new,2);assert.equal(preview.summary.conflicts,0);
 await c.api('/printer-tab/sync','POST',{commit:true,preview:preview.preview});
 assert.equal((await c.api('/assets')).length,3);assert.equal((await c.api('/services/'+service.id)).assetId,legacy.id);assert.equal((await c.api('/assets')).find(a=>a.id===legacy.id).details.technicalNotes,'Nota manual original');
 preview=await c.api('/printer-tab/sync','POST',{});assert.equal(preview.summary.new,0);assert.equal(preview.summary.linked,3);await c.api('/printer-tab/sync','POST',{commit:true,preview:preview.preview});assert.equal((await c.api('/assets')).length,3);
 const history=await printer('admin/ti/service-history?id='+original.id);assert.equal(history.linked,true);assert.equal(history.items[0].id,service.id);
 const resolved=await c.api('/printer-tab/resolve?serverId='+fixture.serverId+'&assetId='+original.id);assert.equal(resolved.asset.id,legacy.id);
 console.log('PASS vínculo estable, coincidencia por serie/sucursal, sin duplicados y servicio previo conservado y visible desde Printer Tab');
 let pa=(await printer('admin/ti/asset?id='+original.id)).asset;
 await printer('admin/ti/edit',{...pa,cost:String(pa.cost_cents/100),description:'PC renombrada en Printer',location:'Sucursal - área nueva'});
 await c.sync();let local=(await c.api('/assets')).find(a=>a.id===legacy.id);assert.equal(local.name,'PC renombrada en Printer');assert.equal(local.details.location,'Sucursal - área nueva');
 await c.api('/admin/assets/'+local.id,'PUT',{...local,details:{...local.details,responsible:'Responsable desde Mantenimientos',ramGB:'16'}});
 await c.sync();pa=(await printer('admin/ti/asset?id='+original.id)).asset;assert.equal(pa.responsible,'Responsable desde Mantenimientos');assert.equal(pa.ram_gb,16);
 console.log('PASS replica cambios Printer → Mantenimientos y Mantenimientos → Printer con control de versión');
 local=(await c.api('/assets')).find(a=>a.id===legacy.id);
 await c.api('/admin/assets/'+local.id,'PUT',{...local,details:{...local.details,area:'Área local simultánea'}});
 pa=(await printer('admin/ti/asset?id='+original.id)).asset;await printer('admin/ti/edit',{...pa,cost:String(pa.cost_cents/100),area:'Área Printer simultánea'});
 assert.equal((await c.sync()).conflicts,1);assert.equal((await c.api('/assets')).find(a=>a.id===legacy.id).details.area,'Área local simultánea');assert.equal((await printer('admin/ti/asset?id='+original.id)).asset.area,'Área Printer simultánea');
 const conflict=(await c.api('/printer-tab/status')).conflicts.find(x=>x.localId===legacy.id);await c.api('/printer-tab/resolve-conflict','POST',{remoteId:original.id,direction:'printer',conflictHash:conflict.conflictHash});assert.equal((await c.api('/assets')).find(a=>a.id===legacy.id).details.area,'Área Printer simultánea');
 await c.sync();assert.equal((await printer('admin/ti/catalogs')).branches.length,originalBranchCount);assert.equal((await c.api('/assets')).find(a=>a.id===legacy.id).details.technicalNotes,'Nota manual original');
 console.log('PASS conflicto simultáneo no sobrescribe ninguno y permite resolución explícita; acentos y mayúsculas no duplican sucursales');
 const mouse=(await c.api('/printer-tab/resolve?serverId='+fixture.serverId+'&assetId='+fixture.ids[1])).asset;
 await c.api('/assets/'+mouse.id+'/retire','POST',{reason:'Sustitución de mouse',replacementId:null});await c.sync();assert.equal((await printer('admin/ti/asset?id='+fixture.ids[1])).asset.state,'Baja');assert.equal((await c.api('/assets')).find(a=>a.id===mouse.id).active,false);
 await printer('admin/ti/delete',{ids:[original.id],confirm:true});await c.sync();assert.equal((await c.api('/assets')).find(a=>a.id===legacy.id).active,false);assert.equal((await c.api('/services/'+service.id)).details.diagnosis,'Diagnóstico original');assert.equal((await c.api('/assets')).length,3);
 await c.api('/printer-tab/resolve?serverId='+fixture.serverId+'&assetId='+original.id,'GET',undefined,409);
 console.log('PASS bajas replicadas en ambos sentidos; eliminación en Printer conserva ficha e historial de servicio en Mantenimientos');
 if(process.argv.includes('--preview')){await fs.mkdir('tmp/qa',{recursive:true});await fs.writeFile('tmp/qa/printer-bridge-preview.json',JSON.stringify({base,printer:'http://127.0.0.1:8765',password,root,ids:fixture.ids}));console.log('PREVIEW_READY: interfaces con datos sintéticos. Enviar una línea para terminar.');await new Promise(r=>process.stdin.once('data',r));}
 const before=await c.api('/assets');await stop(pp);await c.api('/printer-tab/replicate','POST',{},502);assert.deepEqual(await c.api('/assets'),before);
 console.log('PASS caída de Printer Tab no elimina fichas ni altera datos');
 await stop(running);running=await launchNode();const afterRestart=client();await afterRestart.login();assert.equal((await afterRestart.api('/assets')).length,3);assert.equal((await afterRestart.api('/services/'+service.id)).assetId,legacy.id);
 let resumeLog='';const resume=spawn(py,[path.resolve('tests/printer-fixture.py'),printerHome,'--resume'],{cwd:path.resolve('../impresion-red'),env:{...process.env,...(pkg?{PRINTER_TAB_PC:path.join(pkg,'pc')}:{})},windowsHide:true,stdio:['pipe','pipe','pipe']});children.push(resume);resume.stdout.on('data',b=>resumeLog+=b);resume.stdin.end(JSON.stringify({password})+'\n');
 for(let i=0;i<100&&!resumeLog.includes('\n');i++)await pause(100);assert.equal(JSON.parse(resumeLog.split('\n')[0]).serverId,fixture.serverId);
 assert.equal((await printer('admin/ti/service-bridge',{confirm:true})).key,pairing.key);await afterRestart.sync();assert.equal((await afterRestart.api('/assets')).length,3);assert.equal((await printer('admin/ti/assets')).total,3);
 console.log('PASS ambos servidores reiniciados: claves, identificación, vínculos e historial preservados sin recrear equipos');
}finally{for(const p of children.reverse())await stop(p);const resolved=path.resolve(root);if(!resolved.startsWith(path.resolve(os.tmpdir())+path.sep))throw Error('Ruta temporal inesperada');await fs.rm(resolved,{recursive:true,force:true,maxRetries:6,retryDelay:200});}
