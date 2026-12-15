import {Router} from 'express';
import multer from 'multer';
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {randomUUID} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {roles} from './auth.js';
import {fail,audit} from './core.js';
import {maintenance,activeMutations,workerBusy,setMaintenance} from './backup.js';

export const portableRestoreRouter=Router();
portableRestoreRouter.use(roles('ADMIN'));
portableRestoreRouter.post('/',async(req,res,next)=>{
 if(process.env.PORTABLE_MODE!=='1')return next(Object.assign(new Error('Subir respaldo requiere la edición portable.'),{status:400}));
 let upload='',stage='',locked=false,prepared=false,failure:unknown;
 try{
  upload=await fs.mkdtemp(path.join(os.tmpdir(),'gmp-upload-'));
  await new Promise<void>((resolve,reject)=>multer({dest:upload,limits:{fileSize:2*1024**3,files:1,fields:2,fieldSize:1024,parts:4}}).single('backup')(req,res,e=>e?reject(Object.assign(new Error('Adjunta un solo respaldo .gmpportable de hasta 2 GB.'),{status:400})):resolve()));
  if(!req.file||!req.file.originalname.toLowerCase().endsWith('.gmpportable'))fail('Selecciona el archivo .gmpportable.',400);
  if(typeof req.body.password!=='string'||req.body.password.length<4||req.body.password.length>256)fail('La contraseña del respaldo debe tener entre 4 y 256 caracteres.',400);
  if(req.body.confirm!=='RESTAURAR')fail('Confirma que deseas restaurar este respaldo.',400);
  if(maintenance)fail('Hay otro respaldo o restauración en curso.',409);
  setMaintenance(true);locked=true;
  const until=Date.now()+60000;
  while(activeMutations||workerBusy){if(Date.now()>until)fail('Hay operaciones pendientes. Vuelve a intentar.',409);await new Promise(r=>setTimeout(r,100));}
  const home=path.resolve(process.env.GMP_HOME!),id=randomUUID();stage=path.join(home,'.restauracion-web-'+id);
  await fs.mkdir(stage,{recursive:false});
  const moduleUrl=pathToFileURL(path.resolve('portable/restore.mjs')).href;
  const {restorePortable}=await import(moduleUrl);
  try{await restorePortable(req.file.path,stage,req.body.password,{managed:true});}
  catch(e:any){console.error(JSON.stringify({event:'RESTORE_VALIDATION_FAILED',code:e.code||'INVALID_ARCHIVE'}));const message=String(e.message||'');fail(/^(La contraseña|Este archivo|El respaldo|Manifiesto|Clave de configuración|La base del respaldo|El PDF firmado|La integridad|Ruta o tipo)/.test(message)?message:'No se pudo verificar el respaldo. Revisa el archivo y el espacio libre del servidor.',400);}
  await audit(req.user!.id,'RESTORE_REQUESTED','portable',{id});
  await fs.writeFile(path.join(home,'.restaurar-pendiente.json'),JSON.stringify({id}),{flag:'wx',mode:0o600});
  prepared=true;process.env.GMP_RESTART_AFTER_RESTORE='1';
  res.json({ok:true,message:'Respaldo verificado. El servidor se reiniciará; los datos anteriores quedan guardados. Vuelve a iniciar sesión con las cuentas del respaldo.'});
  setTimeout(()=>process.emit('SIGTERM'),750).unref();
 }catch(e){failure=e;}
 finally{if(upload)await fs.rm(upload,{recursive:true,force:true}).catch(()=>{});if(!prepared){if(stage)await fs.rm(stage,{recursive:true,force:true}).catch(()=>{});if(locked)setMaintenance(false);}}
 if(failure)next(failure);
});
