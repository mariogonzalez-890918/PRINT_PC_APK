import fs from 'node:fs/promises';
import path from 'node:path';
import net from 'node:net';
import {randomBytes} from 'node:crypto';

import {localAddresses,chooseLocalHost} from '../server/local-network.ts';
export {localAddresses};
function invalid(field,message){const e=new Error(`config.json: ${field} ${message}`);e.code='PORTABLE_CONFIG_INVALID';e.field=field;return e;}
export async function readConfig(home){
 const file=path.join(home,'config.json');let c,original=null;
 try{original=await fs.readFile(file,'utf8');c=JSON.parse(original.replace(/^\uFEFF/,''));}catch(e){if(e.code!=='ENOENT')throw invalid('formato','debe ser un objeto JSON válido; no borres el archivo ni su clave');c={};}
 if(!c||typeof c!=='object'||Array.isArray(c))throw invalid('formato','debe ser un objeto JSON');
 const next={...c};next.version??=1;if(next.version==='1')next.version=1;
 if(next.version!==1)throw invalid('version','debe ser 1; utiliza el EXE correspondiente si tu versión es posterior');
 next.port??=8088;if(typeof next.port==='string'&&/^\d+$/.test(next.port))next.port=Number(next.port);
 if(!Number.isInteger(next.port)||next.port<1024||next.port>65535)throw invalid('port','debe ser un número entero entre 1024 y 65535 (predeterminado: 8088)');
 next.url??='';if(typeof next.url!=='string')throw invalid('url','debe ser una URL o una cadena vacía para detección automática');
 next.https??=false;if(typeof next.https!=='boolean')throw invalid('https','debe ser true o false, sin comillas');
 next.allowedOrigins??=[];if(!Array.isArray(next.allowedOrigins)||!next.allowedOrigins.every(v=>typeof v==='string'))throw invalid('allowedOrigins','debe ser una lista de URLs, por ejemplo [] en modo local');
 let recovery=null;const pending=await fs.access(path.join(home,'.recuperacion-clave-pendiente.json')).then(()=>true,()=>false);
 if(!/^[a-f\d]{64}$/i.test(next.settingsKey||'')||pending){
  let existing;try{existing=(await fs.readdir(path.join(home,'data'))).length>0;}catch(e){if(e.code!=='ENOENT')throw e;existing=false;}
  if(existing||pending){
   const {recoverSettingsKey}=await import('./recover-settings.mjs');recovery=await recoverSettingsKey(home,{allowNew:process.env.GMP_RECOVER_SETTINGS==='1'});
   if(!recovery)throw invalid('settingsKey','falta o no contiene 64 caracteres hexadecimales y ya hay datos. Recupera la clave original de config.json o ejecuta Recuperar-GrupoMiPan.exe para generar otra con copia previa, conservando cuentas y documentos');
   next.settingsKey=recovery.key;
  }else next.settingsKey=randomBytes(32).toString('hex');
 }
 const hosts=localAddresses(),url=next.url||`http://${chooseLocalHost(hosts)}:${next.port}`;
 let app;try{app=new URL(url);}catch{throw invalid('url','no tiene un formato válido; usa http://10.82.173.226:8088 o deja "" para detección automática');}
 if(app.username||app.password||app.pathname!=='/'||app.search||app.hash)throw invalid('url','solo debe contener protocolo, dirección y puerto');
 const allowed=next.https?next.allowedOrigins:[...new Set(hosts.map(h=>`http://${h}:${next.port}`))];
 if(next.https){
  if(app.protocol!=='https:')throw invalid('url','debe usar HTTPS cuando https es true');
  if(!allowed.length||!allowed.includes(app.origin))throw invalid('allowedOrigins','debe incluir explícitamente la URL HTTPS de acceso');
  for(const value of allowed){let u;try{u=new URL(value);}catch{throw invalid('allowedOrigins','contiene una URL inválida');}if(u.protocol!=='https:'||u.origin!==value||u.username||u.password)throw invalid('allowedOrigins','solo admite orígenes HTTPS exactos, sin rutas ni comodines');}
 }else{
  if(app.protocol!=='http:'||!hosts.includes(app.hostname)||Number(app.port||80)!==next.port)throw invalid('url',`debe usar una dirección de este equipo y el puerto ${next.port}. Direcciones detectadas: ${hosts.join(', ')}. Deja url en "" para elegir automáticamente`);
  for(const value of next.allowedOrigins)if(!allowed.includes(value))throw invalid('allowedOrigins',`contiene un origen que no corresponde a una interfaz local y al puerto ${next.port}; usa [] para detección automática`);
 }
 if(original===null)await fs.writeFile(file,JSON.stringify(next,null,2),{flag:'wx',mode:0o600});
 else if(JSON.stringify(c)!==JSON.stringify(next)){
  const backup=file+'.antes-de-actualizar-'+Date.now()+'-'+randomBytes(3).toString('hex');await fs.writeFile(backup,original,{flag:'wx',mode:0o600});
  const temp=file+'.actualizando-'+randomBytes(6).toString('hex');try{await fs.writeFile(temp,JSON.stringify(next,null,2),{flag:'wx',mode:0o600});await fs.rename(temp,file);}finally{await fs.rm(temp,{force:true});}
 }
 if(recovery)await recovery.complete();
 return {config:next,url,allowed,hosts,file};
}
export async function reservePort(port){return new Promise((resolve,reject)=>{const s=net.createServer(socket=>socket.destroy());s.once('error',()=>reject(new Error(`El puerto ${port} está ocupado. Cierra la otra instancia o cambia port en config.json.`)));s.listen({host:'0.0.0.0',port,exclusive:true},()=>resolve(s));});}
