import fs from 'node:fs/promises';
import path from 'node:path';
// Journal lives beside data, never in the uploaded archive. Renames stay on one disk.
export async function applyPendingRestore(home){
 const journal=path.join(home,'.restaurar-pendiente.json');
 const raw=await fs.readFile(journal,'utf8').catch(e=>{if(e.code==='ENOENT')return null;throw e;});
 if(!raw)return;
 const {id}=JSON.parse(raw);
 if(!/^[a-f0-9-]{36}$/.test(id))throw new Error('Registro de restauración inválido');
 const stage=path.join(home,'.restauracion-web-'+id,'data'),data=path.join(home,'data'),previous=path.join(home,'Datos-anteriores-'+id);
 const exists=p=>fs.stat(p).then(()=>true,e=>{if(e.code==='ENOENT')return false;throw e;});
 if(await exists(stage)){
  if(await exists(data)){
   if(await exists(previous))throw new Error('Restauración interrumpida: hay dos carpetas de datos. Se conservaron ambas; revisa el servidor.');
   await fs.rename(data,previous);
  }
  try{await fs.rename(stage,data);}catch(e){if(!await exists(data)&&await exists(previous))await fs.rename(previous,data);throw e;}
 }else if(!await exists(data)||!await exists(previous))throw new Error('Restauración pendiente incompleta; se conservaron las carpetas.');
 await fs.unlink(journal);
 console.log('Restauración completada. Datos anteriores conservados en: '+previous);
}
