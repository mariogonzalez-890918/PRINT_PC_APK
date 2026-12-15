import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {fileURLToPath} from 'node:url';
import {DatabaseSync} from 'node:sqlite';
import {spawnSync} from 'node:child_process';
import {restorePortable} from './restore.mjs';
let temp='';
try{
 let input='';for await(const chunk of process.stdin){input+=chunk;if(input.length>32768)throw Error('Solicitud demasiado grande');}
 const {backup,password,home}=JSON.parse(input);
 if(backup&&(typeof password!=='string'||password.length<4||password.length>256))throw Error('La contraseña del respaldo debe tener entre 4 y 256 caracteres.');
 await fs.access(path.join(home,'data/servicios.sqlite'));
 temp=await fs.mkdtemp(path.join(os.tmpdir(),'mipan-key-inapp-'));
 const restored=path.join(temp,'backup');await fs.mkdir(restored);
 if(backup){const log=console.log;console.log=()=>{};try{await restorePortable(backup,restored,password,{managed:true});}finally{console.log=log;}}
 const db=new DatabaseSync(path.join(backup?restored:home,'data/servicios.sqlite'),{readOnly:true});
 let identity;try{identity={users:db.prepare('SELECT id FROM User').all().map(r=>r.id),services:db.prepare('SELECT id FROM ServiceOrder').all().map(r=>r.id)};}finally{db.close();}
 const kit=path.join(temp,'check');await fs.mkdir(kit);
 await fs.writeFile(path.join(kit,'identidad.json'),JSON.stringify(identity));
 await fs.copyFile(path.join(path.dirname(fileURLToPath(import.meta.url)),'key-check.mjs'),path.join(kit,'check.mjs'));
 const candidates=[];
 if(backup)candidates.push(await fs.readFile(path.join(restored,'data/.clave-servidor')));
 else{
  const loose=path.join(home,'.clave-servidor');try{const key=await fs.readFile(loose);if(key.length===32)candidates.push(key);}catch(e){if(e.code!=='ENOENT')throw e;}
  const names=(await fs.readdir(home)).filter(n=>['config.json','servidor.json','config.json.bak','config.json.backup'].includes(n)||n.startsWith('config.json.antes-de-actualizar-')).sort();
  for(const name of names){try{const file=path.join(home,name);if((await fs.stat(file)).size>65536)continue;const value=JSON.parse((await fs.readFile(file,'utf8')).replace(/^\uFEFF/,''));if(typeof value.settingsKey==='string'&&/^[a-f\d]{64}$/i.test(value.settingsKey))candidates.push(Buffer.from(value.settingsKey,'hex'));}catch{}}
 }
 const valid=new Map();
 for(const key of candidates){
  if(key.length!==32)continue;await fs.writeFile(path.join(kit,'.clave-servidor'),key);
  const probe=spawnSync(process.execPath,['--disable-warning=ExperimentalWarning',path.join(kit,'check.mjs'),home,'--verify-only'],{windowsHide:true,encoding:'utf8',timeout:60000});
  if(probe.status===0)valid.set(key.toString('hex'),key);
 }
 if(!valid.size)throw Error(backup?'La clave del respaldo no corresponde a los datos actuales. No se modificó la base.':'No se encontró una clave original verificable en la configuración anterior. Selecciona un respaldo .gmpportable de este mismo servidor.');
 if(valid.size!==1)throw Error('Hay varias claves posibles en la configuración anterior. Utiliza un respaldo de este servidor para identificar la original.');
 await fs.writeFile(path.join(kit,'.clave-servidor'),[...valid.values()][0]);
 const check=spawnSync(process.execPath,['--disable-warning=ExperimentalWarning',path.join(kit,'check.mjs'),home],{windowsHide:true,encoding:'utf8',timeout:60000});
 if(check.status!==0)throw Error((check.stderr||'La clave no corresponde a la base actual; no se modificó la información.').trim());
 console.log(JSON.stringify({ok:true,method:backup?'backup':'configuration',message:'Clave original recuperada y verificada. La base actual se conserva sin reemplazar.'}));
}catch(e){console.log(JSON.stringify({error:String(e.message||'No se pudo recuperar la clave.')}));process.exitCode=1;}
finally{if(temp)await fs.rm(temp,{recursive:true,force:true});}
