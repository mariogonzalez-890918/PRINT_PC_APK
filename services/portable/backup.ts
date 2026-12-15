import fs from 'node:fs/promises';
import {createReadStream,createWriteStream} from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {pipeline} from 'node:stream/promises';
import {randomBytes,scryptSync,createCipheriv} from 'node:crypto';
import {DatabaseSync,backup} from 'node:sqlite';
import * as tar from 'tar';
import {dataDir,db,audit,sha,fail} from '../server/core.js';
export let maintenance=false,workerBusy=false,activeMutations=0;
export function setMaintenance(value:boolean){maintenance=value;}
export function setWorkerBusy(v:boolean){workerBusy=v;}
export function beginMutation(){activeMutations++;}
export function endMutation(){activeMutations--;}
async function copyFiles(source:string,target:string,prefix=''):Promise<string[]>{
 const files:string[]=[];await fs.mkdir(target,{recursive:true});
 for(const e of await fs.readdir(source,{withFileTypes:true})){
  if(!prefix&&['servicios.sqlite','servicios.sqlite-wal','servicios.sqlite-shm','.clave-servidor'].includes(e.name))continue;
  if(e.isSymbolicLink())throw new Error('El almacenamiento contiene enlaces no permitidos');
  const from=path.join(source,e.name),to=path.join(target,e.name),rel=path.posix.join(prefix,e.name);
  if(e.isDirectory())files.push(...await copyFiles(from,to,rel));else if(e.isFile()){await fs.copyFile(from,to);files.push('files/'+rel);}
 }return files;
}
export async function createBackup(actor:string,password?:string){
 if(typeof password!=='string'||password.length<4||password.length>256)fail('Elige una contraseña de respaldo de entre 4 y 256 caracteres');
 if(maintenance)fail('Ya hay un respaldo en curso',409);maintenance=true;let temp='';
 try{
  const until=Date.now()+60000;while(activeMutations||workerBusy){if(Date.now()>until)fail('Hay operaciones pendientes; vuelve a intentar',409);await new Promise(r=>setTimeout(r,100));}
  await audit(actor,'BACKUP_CREATED','portable');temp=await fs.mkdtemp(path.join(os.tmpdir(),'gmp-portable-backup-'));
  const source=new DatabaseSync(path.join(dataDir,'servicios.sqlite'),{readOnly:true});try{await backup(source,path.join(temp,'database.sqlite'));}finally{source.close();}
  const files=await copyFiles(dataDir,path.join(temp,'files'));
  // Only the encryption key travels with the backup. Network addresses are detected on the destination.
  await fs.writeFile(path.join(temp,'recovery.json'),JSON.stringify({settingsKey:process.env.SETTINGS_KEY}),{mode:0o600});
  const manifest:any={format:'gmp-portable-v1',schema:1,createdAt:new Date().toISOString(),files:{}};
  for(const f of ['database.sqlite','recovery.json',...files])manifest.files[f]=sha(await fs.readFile(path.join(temp,f)));
  await fs.writeFile(path.join(temp,'manifest.json'),JSON.stringify(manifest));
  await tar.c({file:path.join(temp,'archive.tgz'),gzip:true,cwd:temp},['manifest.json','database.sqlite','recovery.json','files']);
  const salt=randomBytes(16),iv=randomBytes(12),cipher=createCipheriv('aes-256-gcm',scryptSync(password,salt,32),iv),output=path.join(temp,'backup.gmpportable');
  await fs.writeFile(output,Buffer.concat([Buffer.from('GMPPORT1'),salt,iv]),{mode:0o600});
  await pipeline(createReadStream(path.join(temp,'archive.tgz')),cipher,createWriteStream(output,{flags:'a'}));await fs.appendFile(output,cipher.getAuthTag());return {output,temp};
 }catch(e){if(temp)await fs.rm(temp,{recursive:true,force:true});throw e;}finally{maintenance=false;}
}
