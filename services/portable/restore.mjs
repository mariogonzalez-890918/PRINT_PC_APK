import fs from 'node:fs/promises';
import {createReadStream,createWriteStream} from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import readline from 'node:readline/promises';
import {Writable} from 'node:stream';
import {pipeline} from 'node:stream/promises';
import {createDecipheriv,scryptSync,createHash} from 'node:crypto';
import {DatabaseSync} from 'node:sqlite';
import * as tar from 'tar';
import {readConfig} from './config.mjs';

async function askPassword(){
 process.stdout.write('Contraseña del respaldo: ');
 const muted=new Writable({write(_chunk,_encoding,cb){cb();}}),rl=readline.createInterface({input:process.stdin,output:muted,terminal:!!process.stdin.isTTY});
 try{return await rl.question('');}finally{rl.close();process.stdout.write('\n');}
}
const hash=b=>createHash('sha256').update(b).digest('hex');
const validPath=p=>typeof p==='string'&&p.length<500&&!p.includes('\\')&&!p.includes(':')&&!p.includes('\0')&&!p.split('/').some(v=>v==='..'||v==='.')&&!path.posix.isAbsolute(p)&&/^(manifest\.json|database\.sqlite|recovery\.json|files(?:\/.*)?)$/.test(p);
export async function restorePortable(file,home,password,{managed=false}={}){
 const target=path.join(home,'data');
 if(await fs.stat(target).then(()=>true,()=>false))throw new Error('Esta carpeta ya contiene datos. Para restaurar, copia el EXE a una carpeta nueva y arrastra el respaldo sobre él. No se sobrescribe información.');
 const temp=await fs.mkdtemp(path.join(os.tmpdir(),'gmp-portable-restore-'));
 const staged=path.join(home,'.restauracion-'+path.basename(temp));
 try{
  const stat=await fs.stat(file);if(stat.size<53||stat.size>20*1024**3)throw new Error('El respaldo está incompleto o excede 20 GB');
  const handle=await fs.open(file,'r'),header=Buffer.alloc(36),tag=Buffer.alloc(16);try{await handle.read(header,0,36,0);await handle.read(tag,0,16,stat.size-16);}finally{await handle.close();}
  if(header.subarray(0,8).toString()!=='GMPPORT1')throw new Error('Este archivo no es un respaldo de la versión portable. Los respaldos PostgreSQL se recuperan con su versión original.');
  password??=await askPassword();if(typeof password!=='string'||password.length<4||password.length>256)throw new Error('La contraseña del respaldo debe tener entre 4 y 256 caracteres');
  const decipher=createDecipheriv('aes-256-gcm',scryptSync(password,header.subarray(8,24),32),header.subarray(24,36));decipher.setAuthTag(tag);
  try{await pipeline(createReadStream(file,{start:36,end:stat.size-17}),decipher,createWriteStream(path.join(temp,'archive.tgz')));}catch{throw new Error('La contraseña es incorrecta o el respaldo fue alterado');}
  let total=0;const entries=new Set();
  await tar.t({file:path.join(temp,'archive.tgz'),onReadEntry:e=>{const p=e.path.replace(/\/$/,'');if(!validPath(p)||!['File','Directory'].includes(e.type)||entries.has(p))throw new Error('Ruta o tipo de archivo no permitido en el respaldo');entries.add(p);total+=e.size;if(total>20*1024**3||entries.size>100000)throw new Error('El respaldo excede los límites permitidos');}});
  await tar.x({file:path.join(temp,'archive.tgz'),cwd:temp,strict:true,noChmod:true,preservePaths:false});
  const m=JSON.parse(await fs.readFile(path.join(temp,'manifest.json'),'utf8'));
  if(m.format!=='gmp-portable-v1'||m.schema!==1||typeof m.files!=='object'||!m.files['database.sqlite']||!m.files['recovery.json'])throw new Error('Manifiesto incompatible o incompleto');
  for(const [name,digest] of Object.entries(m.files)){if(!validPath(name)||name==='manifest.json'||!entries.has(name)||!/^[a-f0-9]{64}$/.test(digest)||hash(await fs.readFile(path.join(temp,name)))!==digest)throw new Error('La integridad del respaldo no es válida');}
  const recovery=JSON.parse(await fs.readFile(path.join(temp,'recovery.json'),'utf8'));if(!/^[a-f\d]{64}$/i.test(recovery.settingsKey||''))throw new Error('Clave de configuración inválida');
  const db=new DatabaseSync(path.join(temp,'database.sqlite'));
  try{
   if(db.prepare('PRAGMA integrity_check').get().integrity_check!=='ok'||db.prepare('PRAGMA user_version').get().user_version!==1||db.prepare('PRAGMA foreign_key_check').all().length)throw new Error('La base del respaldo no superó la verificación');
   for(const row of db.prepare('SELECT pdfPath,pdfHash FROM DocumentVersion WHERE pdfPath IS NOT NULL').all()){if(!validPath('files/'+row.pdfPath)||m.files['files/'+row.pdfPath]!==row.pdfHash)throw new Error('El PDF firmado no coincide con la base de datos');}
   db.exec('PRAGMA foreign_keys=ON; DELETE FROM Session; DELETE FROM AccountToken;');
  }finally{db.close();}
  await fs.mkdir(staged,{recursive:false});await fs.cp(path.join(temp,'files'),staged,{recursive:true});await fs.copyFile(path.join(temp,'database.sqlite'),path.join(staged,'servicios.sqlite'));
  if(managed){await fs.writeFile(path.join(staged,'.clave-servidor'),Buffer.from(recovery.settingsKey,'hex'),{mode:0o600});}
  else{const {config,file:configFile}=await readConfig(home);config.settingsKey=recovery.settingsKey;const next=configFile+'.restore';await fs.writeFile(next,JSON.stringify(config,null,2),{flag:'wx',mode:0o600});await fs.rename(next,configFile);}
  await fs.rename(staged,target);
  console.log('Respaldo restaurado y verificado. Se conservaron usuarios, firmas, PDF y configuración.');
 }finally{await fs.rm(temp,{recursive:true,force:true});await fs.rm(staged,{recursive:true,force:true});}
}
