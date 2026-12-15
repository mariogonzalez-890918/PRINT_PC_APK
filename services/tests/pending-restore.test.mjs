import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {randomUUID} from 'node:crypto';
import {applyPendingRestore} from '../portable/pending-restore.mjs';

for(const interrupted of ['none','old-moved','new-moved'])test('restauración conserva datos y se recupera tras interrupción: '+interrupted,async()=>{
 const home=await fs.mkdtemp(path.join(os.tmpdir(),'gmp-restore-journal-')),id=randomUUID(),stage=path.join(home,'.restauracion-web-'+id,'data'),data=path.join(home,'data'),previous=path.join(home,'Datos-anteriores-'+id);
 try{
  await fs.mkdir(stage,{recursive:true});await fs.mkdir(data);
  await fs.writeFile(path.join(data,'servicios.sqlite'),'datos anteriores');await fs.writeFile(path.join(data,'.clave-servidor'),'clave anterior');
  await fs.writeFile(path.join(stage,'servicios.sqlite'),'datos restaurados');await fs.writeFile(path.join(stage,'.clave-servidor'),'clave restaurada');
  await fs.writeFile(path.join(home,'.restaurar-pendiente.json'),JSON.stringify({id}));
  if(interrupted!=='none')await fs.rename(data,previous);
  if(interrupted==='new-moved')await fs.rename(stage,data);
  await applyPendingRestore(home);await applyPendingRestore(home);
  assert.equal(await fs.readFile(path.join(data,'servicios.sqlite'),'utf8'),'datos restaurados');
  assert.equal(await fs.readFile(path.join(data,'.clave-servidor'),'utf8'),'clave restaurada');
  assert.equal(await fs.readFile(path.join(previous,'servicios.sqlite'),'utf8'),'datos anteriores');
  assert.equal(await fs.readFile(path.join(previous,'.clave-servidor'),'utf8'),'clave anterior');
 }finally{await fs.rm(home,{recursive:true,force:true});}
});
test('un registro inválido o ambiguo no sustituye carpetas existentes',async()=>{
 const home=await fs.mkdtemp(path.join(os.tmpdir(),'gmp-restore-invalid-')),id=randomUUID();
 try{
  await fs.mkdir(path.join(home,'data'));await fs.writeFile(path.join(home,'data','dato'),'original');
  await fs.writeFile(path.join(home,'.restaurar-pendiente.json'),JSON.stringify({id:'../data'}));await assert.rejects(applyPendingRestore(home),/inválido/);
  await fs.mkdir(path.join(home,'.restauracion-web-'+id,'data'),{recursive:true});await fs.mkdir(path.join(home,'Datos-anteriores-'+id));
  await fs.writeFile(path.join(home,'.restaurar-pendiente.json'),JSON.stringify({id}));await assert.rejects(applyPendingRestore(home),/dos carpetas/);
  assert.equal(await fs.readFile(path.join(home,'data','dato'),'utf8'),'original');
 }finally{await fs.rm(home,{recursive:true,force:true});}
});
