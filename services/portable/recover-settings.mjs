import fs from 'node:fs/promises';
import path from 'node:path';
import {DatabaseSync,backup} from 'node:sqlite';
import {randomBytes,randomUUID,createDecipheriv} from 'node:crypto';

const validKey=v=>typeof v==='string'&&/^[a-f\d]{64}$/i.test(v);
const journalName='.recuperacion-clave-pendiente.json';
const backupNames=n=>n.startsWith('config.json.antes-de-actualizar-')||['config.json.bak','config.json.backup'].includes(n);
async function exists(file){return fs.access(file).then(()=>true,()=>false);}
function openDatabase(file,readOnly=true){
 const db=new DatabaseSync(file,{readOnly});
 try{if(db.prepare('PRAGMA user_version').get().user_version!==1||db.prepare('PRAGMA integrity_check').get().integrity_check!=='ok')throw new Error();
  for(const table of ['User','AppSetting','ZohoIntegration','AuditLog'])if(!db.prepare("SELECT name FROM sqlite_master WHERE type='table' AND name=?").get(table))throw new Error();return db;
 }catch{db.close();throw new Error('La base integrada no superó la verificación. No se modificó; restaura un respaldo válido.');}
}
function decrypt(key,text){const b=Buffer.from(String(text),'base64');if(b.length<29)throw new Error('cipher');const cipher=createDecipheriv('aes-256-gcm',Buffer.from(key,'hex'),b.subarray(0,12));cipher.setAuthTag(b.subarray(-16));return Buffer.concat([cipher.update(b.subarray(12,-16)),cipher.final()]).toString();}
function matches(key,db){try{if(!db)return true;const smtp=db.prepare("SELECT value FROM AppSetting WHERE key='smtp'").get();if(smtp){const c=JSON.parse(smtp.value);if(c?.password)decrypt(key,c.password);}const zoho=db.prepare("SELECT configuration FROM ZohoIntegration WHERE id='default'").get();if(zoho)JSON.parse(decrypt(key,typeof zoho.configuration==='string'?JSON.parse(zoho.configuration):zoho.configuration));return true;}catch{return false;}}
async function copyEvidence(source,target){
 await fs.mkdir(target,{recursive:true});for(const e of await fs.readdir(source,{withFileTypes:true})){if(e.isSymbolicLink())throw new Error('El almacenamiento contiene enlaces; no se recuperó la clave');if(['servicios.sqlite','servicios.sqlite-wal','servicios.sqlite-shm'].includes(e.name))continue;const from=path.join(source,e.name),to=path.join(target,e.name);if(e.isDirectory())await copyEvidence(from,to);else if(e.isFile())await fs.copyFile(from,to);}
}
export async function recoverSettingsKey(home,{allowNew=false}={}){
 const journalFile=path.join(home,journalName),database=path.join(home,'data/servicios.sqlite');let journal=null;
 try{journal=JSON.parse(await fs.readFile(journalFile,'utf8'));}catch(e){if(e.code!=='ENOENT')throw new Error('El registro de recuperación no es válido; conserva recuperacion-clave y solicita revisión');}
 if(!journal){
  const names=(await fs.readdir(home)).filter(backupNames).sort().reverse(),candidates=[];
  for(const name of names)try{const c=JSON.parse((await fs.readFile(path.join(home,name),'utf8')).replace(/^\uFEFF/,''));if(validKey(c.settingsKey))candidates.push(c.settingsKey);}catch{}
  // Without either a candidate or explicit authorization, do not touch the DB.
  if(!candidates.length&&!allowNew)return null;
  const hasDatabase=await exists(database);let db=hasDatabase?openDatabase(database):null;
  try{
   for(const key of candidates)if(matches(key,db)){console.log('Clave interna recuperada de una copia de config.json.');return {key,complete:async()=>{}};}
   if(!allowNew)return null;
   const id=randomUUID(),directory=path.join(home,'recuperacion-clave',id);await fs.mkdir(directory,{recursive:true,mode:0o700});
   const configFile=path.join(home,'config.json');if(await exists(configFile))await fs.copyFile(configFile,path.join(directory,'config-original.json'));
   const data=path.join(home,'data');if(await exists(data))await copyEvidence(data,path.join(directory,'data'));
   if(db)await backup(db,path.join(directory,'data/servicios.sqlite'));
   journal={version:1,id,key:randomBytes(32).toString('hex'),directory,hadDatabase:hasDatabase,createdAt:new Date().toISOString()};
   await fs.writeFile(journalFile,JSON.stringify(journal),{flag:'wx',mode:0o600});
  }finally{db?.close();}
 }
 if(journal.version!==1||!validKey(journal.key)||!/^[-a-f\d]{36}$/i.test(journal.id)||path.resolve(journal.directory)!==path.resolve(home,'recuperacion-clave',journal.id))throw new Error('Registro de recuperación incompatible; conserva los archivos originales');
 if(journal.hadDatabase){
  if(!await exists(path.join(journal.directory,'data/servicios.sqlite')))throw new Error('No se encontró la copia de seguridad de la recuperación; no se modificó la base');
  const db=openDatabase(database,false);try{
   db.exec('PRAGMA busy_timeout=1000; BEGIN IMMEDIATE;');
   try{
    const marker='settingsKeyRecovery:'+journal.id;
    if(!db.prepare('SELECT key FROM AppSetting WHERE key=?').get(marker)){
     const smtp=!!db.prepare("SELECT key FROM AppSetting WHERE key='smtp'").get(),zoho=!!db.prepare("SELECT id FROM ZohoIntegration WHERE id='default'").get();
     // Preserve the original ciphertext under archived IDs; active configuration
     // is intentionally empty until its owner supplies the external credentials.
     db.prepare("UPDATE AppSetting SET key=? WHERE key='smtp'").run('recovery:'+journal.id+':smtp');
     db.prepare("UPDATE ZohoIntegration SET id=?,enabled=0 WHERE id='default'").run('recovery:'+journal.id);
     if(smtp)db.prepare("UPDATE EmailNotification SET status='ERROR',lockedAt=NULL,error=? WHERE status IN ('PENDIENTE','REINTENTO')").run('Configura SMTP tras la recuperación de la clave y reintenta el envío.');
     const notice=JSON.stringify({at:journal.createdAt,smtpNeedsConfiguration:smtp,zohoNeedsConfiguration:zoho});
     db.prepare('INSERT INTO AppSetting(key,value) VALUES(?,?)').run(marker,notice);
     db.prepare('INSERT INTO AppSetting(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value').run('cryptoRecovery',notice);
     db.prepare('INSERT INTO AuditLog(id,at,actor,action,entity,details) VALUES(?,?,?,?,?,?)').run(journal.id,Date.now(),'local-recovery','SETTINGS_KEY_RECOVERED','server',JSON.stringify({smtpArchived:smtp,zohoArchived:zoho,usersChanged:false}));
    }
    db.exec('COMMIT;');
   }catch(e){db.exec('ROLLBACK;');throw e;}
  }finally{db.close();}
 }
 console.log('Nueva clave interna preparada. Se conservaron las cuentas, hojas, firmas y PDF.');
 console.log('Copia anterior guardada en: '+journal.directory);
 console.log('Si había SMTP o Zoho configurados, introduce de nuevo sus credenciales en la aplicación.');
 return {key:journal.key,complete:async()=>{await fs.rename(journalFile,path.join(journal.directory,'recuperacion-completada.json'));}};
}
