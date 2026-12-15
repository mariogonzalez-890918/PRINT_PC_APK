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
 if(typeof password!=='string'||password.length<4||password.length>256)throw Error('La contraseña del respaldo debe tener entre 4 y 256 caracteres.');
 await fs.access(path.join(home,'data/servicios.sqlite'));
 temp=await fs.mkdtemp(path.join(os.tmpdir(),'mipan-key-inapp-'));
 const restored=path.join(temp,'backup');await fs.mkdir(restored);
 const log=console.log;console.log=()=>{};try{await restorePortable(backup,restored,password,{managed:true});}finally{console.log=log;}
 const db=new DatabaseSync(path.join(restored,'data/servicios.sqlite'),{readOnly:true});
 let identity;try{identity={users:db.prepare('SELECT id FROM User').all().map(r=>r.id),services:db.prepare('SELECT id FROM ServiceOrder').all().map(r=>r.id)};}finally{db.close();}
 const kit=path.join(temp,'check');await fs.mkdir(kit);
 await fs.copyFile(path.join(restored,'data/.clave-servidor'),path.join(kit,'.clave-servidor'));
 await fs.writeFile(path.join(kit,'identidad.json'),JSON.stringify(identity));
 await fs.copyFile(path.join(path.dirname(fileURLToPath(import.meta.url)),'key-check.mjs'),path.join(kit,'check.mjs'));
 const check=spawnSync(process.execPath,['--disable-warning=ExperimentalWarning',path.join(kit,'check.mjs'),home],{windowsHide:true,encoding:'utf8',timeout:60000});
 if(check.status!==0)throw Error((check.stderr||'La clave no corresponde a la base actual; no se modificó la información.').trim());
 console.log(JSON.stringify({ok:true,message:'Clave original recuperada. La base actual se conserva sin reemplazar.'}));
}catch(e){console.log(JSON.stringify({error:String(e.message||'No se pudo recuperar la clave.')}));process.exitCode=1;}
finally{if(temp)await fs.rm(temp,{recursive:true,force:true});}
