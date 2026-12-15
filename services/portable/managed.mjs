import fs from 'node:fs/promises';
import path from 'node:path';
import {randomBytes} from 'node:crypto';
import {localAddresses,chooseLocalHost} from '../server/local-network.ts';
import {reservePort} from './config.mjs';
export const managedKeyFile='.clave-servidor';

// New edition: no config.json, no user-supplied encryption key. All state lives
// in its own directory, leaving previous installations untouched.
export async function readManagedConfig(home){
 let network={};try{network=JSON.parse(await fs.readFile(path.join(home,'servidor.json'),'utf8'));}catch(e){if(e.code!=='ENOENT')throw new Error('servidor.json opcional no es válido. Conserva los datos y revisa solo la configuración de red.');}
 if(!network||typeof network!=='object'||Array.isArray(network))throw new Error('servidor.json debe contener un objeto con las opciones de red');
 const explicitPort=network.port!==undefined,port=Number(network.port??8088);
 if(!Number.isInteger(port)||port<1024||port>65535)throw new Error('El puerto opcional debe estar entre 1024 y 65535');
 if(network.https!==undefined&&typeof network.https!=='boolean')throw new Error('https debe ser true o false');
 const c={version:1,port,url:network.url??'',https:network.https??false,allowedOrigins:network.allowedOrigins??[]};
 if(typeof c.url!=='string'||!Array.isArray(c.allowedOrigins)||!c.allowedOrigins.every(v=>typeof v==='string'))throw new Error('Revisa URL y orígenes en servidor.json');
 let reservation;
 try{
  for(let i=0;i<11;i++){try{reservation=await reservePort(c.port);break;}catch(e){if(explicitPort||c.https||i===10)throw e;c.port++;}}
  const hosts=localAddresses(),url=c.url||`http://${chooseLocalHost(hosts)}:${c.port}`;let parsed;try{parsed=new URL(url);}catch{throw new Error('La URL opcional del servidor no es válida');}
  if(parsed.username||parsed.password||parsed.pathname!=='/'||parsed.search||parsed.hash)throw new Error('La URL solo admite protocolo, dirección y puerto');
  const allowed=c.https?c.allowedOrigins:hosts.map(h=>`http://${h}:${c.port}`);
  if(c.https){if(parsed.protocol!=='https:'||!allowed.length||!allowed.includes(parsed.origin))throw new Error('HTTPS requiere URL y una lista explícita de orígenes HTTPS');for(const value of allowed){const u=new URL(value);if(u.protocol!=='https:'||u.origin!==value||u.username||u.password)throw new Error('Solo se permiten orígenes HTTPS exactos en modo público');}}
  else if(parsed.protocol!=='http:'||!hosts.includes(parsed.hostname)||Number(parsed.port||80)!==c.port||c.allowedOrigins.some(v=>!allowed.includes(v)))throw new Error('La URL local debe corresponder a una interfaz del servidor y al puerto elegido');
  const store=path.join(home,'data'),keyPath=path.join(store,managedKeyFile);await fs.mkdir(store,{recursive:true});let key;
  try{key=await fs.readFile(keyPath);}catch(e){if(e.code!=='ENOENT')throw e;if(await fs.access(path.join(store,'servicios.sqlite')).then(()=>true,()=>false))throw new Error('Falta un archivo interno de los datos. Restaura el respaldo completo en una carpeta nueva; no se cambia la clave de una base existente.');key=randomBytes(32);await fs.writeFile(keyPath,key,{flag:'wx',mode:0o600});}
  if(key.length!==32)throw new Error('Un archivo interno de datos está dañado. Conserva la carpeta y recupera un respaldo completo.');
  c.settingsKey=key.toString('hex');return {config:c,url,allowed,hosts,reservation};
 }catch(e){if(reservation)await new Promise(r=>reservation.close(r));throw e;}
}
