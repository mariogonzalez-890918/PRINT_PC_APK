import fs from 'node:fs/promises';
import path from 'node:path';
import {DatabaseSync} from 'node:sqlite';
import {readConfig,reservePort} from './config.mjs';

const home=path.resolve(process.env.GMP_HOME||'.');
const lock=path.join(home,'.servidor.lock');
let owned=false,reservation;
process.on('message',message=>{if(message?.type==='shutdown')process.emit('SIGTERM');});
async function acquire(){
 for(let i=0;i<2;i++)try{const h=await fs.open(lock,'wx');owned=true;await h.writeFile(String(process.pid));await h.close();return;}catch(e){if(e.code!=='EEXIST')throw e;const pid=Number(await fs.readFile(lock,'utf8'));if(!Number.isInteger(pid)||pid<=0)throw new Error('Bloqueo de servidor inválido; revisa que no exista otra instancia');try{process.kill(pid,0);throw new Error('El servidor ya está abierto en esta carpeta. Usa la ventana existente.');}catch(e){if(e.code!=='ESRCH')throw e;await fs.unlink(lock);}}
 throw new Error('No fue posible reservar esta carpeta');
}
try{
 await fs.mkdir(home,{recursive:true});await acquire();
 await (await import('./pending-restore.mjs')).applyPendingRestore(home);
 const arg=process.argv[2];
 const managed=process.env.GMP_MANAGED==='1';
 if(arg){const {restorePortable}=await import('./restore.mjs');await restorePortable(path.resolve(arg),home,undefined,{managed});}
 const settings=process.env.GMP_SUPERVISED==='1'?await (await import('./unified-config.mjs')).unifiedConfig(home):managed?await (await import('./managed.mjs')).readManagedConfig(home):await readConfig(home);
 const {config:c,url,allowed}=settings;
 reservation=settings.reservation;
 const store=path.join(home,'data');await fs.mkdir(store,{recursive:true});
 const database=path.join(store,'servicios.sqlite');
 const sql=new DatabaseSync(database);sql.exec('PRAGMA foreign_keys=ON; PRAGMA journal_mode=WAL; PRAGMA busy_timeout=15000;');
 const v=sql.prepare('PRAGMA user_version').get().user_version;
 if(v===0){sql.exec('BEGIN IMMEDIATE');try{sql.exec(await fs.readFile(path.resolve('portable/schema.sql'),'utf8'));sql.exec('PRAGMA user_version=1; COMMIT;');}catch(e){sql.exec('ROLLBACK');throw e;}}
 else if(v!==1)throw new Error('La versión de esta base es más reciente; utiliza el ejecutable correspondiente');sql.close();
 Object.assign(process.env,{GMP_HOME:home,PORTABLE_MODE:'1',DATABASE_PROVIDER:'sqlite',NODE_ENV:c.https?'production':'local-server',PORT:String(c.port),APP_URL:url,ALLOWED_ORIGINS:allowed.join(','),DATA_DIR:store,DATABASE_URL:`file:${database.replaceAll('\\','/')}?connection_limit=1&socket_timeout=15`,SETTINGS_KEY:c.settingsKey,APP_TEST:'1',INITIAL_ACCOUNTS_FILE:path.resolve('portable/initial-accounts.json'),TRUST_PROXY:c.https?'1':'0'});
 if(process.env.GMP_SUPERVISED!=='1'){const {initializePortable}=await import('../dist-server/init.js');await initializePortable();}
 const {start,configureUnified}=await import('../dist-server/index.js');
 if(process.env.GMP_SUPERVISED==='1'){await configureUnified(process.env.PT_UNIFIED_KEY,process.env.PT_UNIFIED_ID);delete process.env.PT_UNIFIED_KEY;delete process.env.PT_UNIFIED_ID;;}if(reservation)await new Promise(r=>reservation.close(r));reservation=null;
 const server=await start();await new Promise((r,j)=>{if(server.listening)r();else{server.once('listening',r);server.once('error',j);}});
 if(process.env.GMP_SUPERVISED==='1'){setInterval(()=>{try{process.kill(Number(process.env.PT_PARENT_PID),0);}catch{process.emit('SIGTERM');}},2000).unref();process.stdin.setEncoding('utf8');let pending='';process.stdin.on('data',chunk=>{pending+=chunk;if(pending.includes('shutdown'))process.emit('SIGTERM');});process.stdin.on('end',()=>process.emit('SIGTERM'));}
 console.log(`\nGRUPO MI PAN · HOJAS DE SERVICIO\nEste equipo: http://127.0.0.1:${c.port}\nOtros equipos y firmas: ${url}\nDirecciones permitidas: ${allowed.join(', ')}\nDatos: ${store}\nMantén esta ventana abierta. Ctrl+C para detener.\n`);
 if(process.env.GMP_NO_BROWSER!=='1'){const {spawn}=await import('node:child_process');spawn('rundll32.exe',['url.dll,FileProtocolHandler',c.https?url:`http://127.0.0.1:${c.port}`],{windowsHide:true,stdio:'ignore'}).on('error',()=>{});}
 process.on('exit',()=>{if(owned){try{const {unlinkSync}=requireSync();unlinkSync(lock);}catch{}}});
}catch(e){console.error('No se pudo iniciar:',/^P\d{4}$/.test(e?.code||'')?'Base integrada: '+e.code+'; revisa permisos y espacio del disco':e?.message||'Error de inicio');if(reservation)await new Promise(r=>reservation.close(r));if(owned)await fs.unlink(lock).catch(()=>{});process.exit(1);}
// Synchronous cleanup is necessary during the exit event.
import * as syncFS from 'node:fs';
function requireSync(){return syncFS;}
