import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {DatabaseSync} from 'node:sqlite';
import {createDecipheriv} from 'node:crypto';
const kit=path.dirname(fileURLToPath(import.meta.url));
try{
 let home=path.resolve(process.argv[2]||'');
 if(await fs.stat(path.join(home,'servicios.sqlite')).then(s=>s.isFile(),()=>false))home=path.dirname(home);
 const key=await fs.readFile(path.join(kit,'.clave-servidor'));
 if(key.length!==32)throw Error('El archivo de clave del paquete está incompleto.');
 const identity=JSON.parse(await fs.readFile(path.join(kit,'identidad.json'),'utf8'));
 const database=path.join(home,'data','servicios.sqlite');
 await fs.access(database);
 const db=new DatabaseSync(database,{readOnly:true});
 let checked=0;
 function verify(value){
  if(typeof value!=='string'||!value)return;
  const b=Buffer.from(value,'base64');if(b.length<28)throw Error('Configuración cifrada incompleta.');
  const decipher=createDecipheriv('aes-256-gcm',key,b.subarray(0,12));decipher.setAuthTag(b.subarray(-16));
  decipher.update(b.subarray(12,-16));decipher.final();checked++;
 }
 try{
  const users=db.prepare('SELECT id FROM User').all(),services=db.prepare('SELECT id FROM ServiceOrder').all();
  if(!users.some(r=>identity.users.includes(r.id))&&!services.some(r=>identity.services.includes(r.id)))throw Error('Esta base no coincide con el respaldo original. No se modificó nada.');
  for(const row of db.prepare('SELECT key,value FROM AppSetting').all()){
   let v;try{v=JSON.parse(row.value);}catch{continue;}
   if(row.key==='smtp')verify(v?.password);
   if(v&&typeof v==='object'){verify(v.encryptedImage);verify(v.cipher);}
  }
  for(const row of db.prepare('SELECT configuration FROM ZohoIntegration').all())verify(row.configuration);
 }finally{db.close();}
 const target=path.join(home,'data','.clave-servidor');
 const existing=await fs.readFile(target).catch(e=>{if(e.code==='ENOENT')return null;throw e;});
 if(existing&&!existing.equals(key))throw Error('Ya existe otra clave. Se conserva y no se reemplaza.');
 if(process.argv.includes('--verify-only')){
  console.log(JSON.stringify({ok:true,checked}));
 }else{
 if(!existing)await fs.writeFile(target,key,{flag:'wx',mode:0o600});
 console.log('CLAVE ORIGINAL RECUPERADA. Base de datos conservada. Configuraciones cifradas verificadas: '+checked+'.');
 console.log('Ahora abre Printer Tab y selecciona: '+home);
 }
}catch(e){console.error('No se aplicó la reparación: '+(/authenticate|auth tag/i.test(String(e.message))?'La clave del respaldo no puede leer la configuración de esta base. Se conservó la información.':e.message));process.exitCode=1;}
