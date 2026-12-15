import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {spawn} from 'node:child_process';
import assert from 'node:assert/strict';
import {restorePortable} from '../portable/restore.mjs';
let password='';for await(const chunk of process.stdin)password+=chunk;password=password.trim();
const temp=await fs.mkdtemp(path.join(os.tmpdir(),'mipan-key-inapp-qa-')),home=path.join(temp,'current'),backup=process.argv[2],app=path.resolve('../impresion-red/.build/package/maintenance');
const hash=async f=>createHash('sha256').update(await fs.readFile(f)).digest('hex');
async function recover(pass){const p=spawn(path.join(app,'runtime/node.exe'),['--disable-warning=ExperimentalWarning',path.join(app,'portable/recover-key.mjs')],{windowsHide:true,stdio:['pipe','pipe','pipe']});let log='';p.stdout.on('data',b=>log+=b);p.stderr.on('data',b=>log+=b);p.stdin.end(JSON.stringify({password:pass,home,backup}));const code=await new Promise(r=>p.once('exit',r));return {code,log};}
try{
 await fs.mkdir(home);await restorePortable(backup,home,password,{managed:true});
 const db=path.join(home,'data/servicios.sqlite'),keyFile=path.join(home,'data/.clave-servidor'),originalKey=await fs.readFile(keyFile),before=await hash(db);await fs.unlink(keyFile);
 const wrong=await recover('contraseña equivocada');assert.equal(wrong.code,1);assert.equal(await fs.access(keyFile).then(()=>true,()=>false),false);assert.equal(await hash(db),before);
 console.log('PASS contraseña incorrecta: no crea clave ni cambia servicios.sqlite');
 const result=await recover(password);assert.equal(result.code,0,result.log);assert.deepEqual(await fs.readFile(keyFile),originalKey);assert.equal(await hash(db),before);
 console.log('PASS recuperación integrada desde respaldo real: clave original idéntica y base actual idéntica byte por byte');
}finally{if(!path.resolve(temp).startsWith(path.resolve(os.tmpdir())+path.sep))throw Error('Ruta temporal inesperada');await fs.rm(temp,{recursive:true,force:true});}
