import type {Request,Response,NextFunction} from 'express';
import {localAddresses} from './local-network.js';

const loopback=(host:string)=>host==='localhost'||host==='127.0.0.1';
function origin(value:string){const u=new URL(value);if(u.username||u.password||u.pathname!=='/'||u.search||u.hash||!['https:','http:'].includes(u.protocol))throw new Error('Un origen debe contener solamente protocolo, dominio y puerto');return u;}
export function originPolicy(env:NodeJS.ProcessEnv=process.env){
 const production=env.NODE_ENV==='production',app=origin(new URL(env.APP_URL||'http://localhost:3000').origin);
 const configured=(env.ALLOWED_ORIGINS||'').split(',').map(v=>v.trim()).filter(Boolean);
 if(env.GMP_SUPERVISED==='1'){
  const hosts=new Set(localAddresses()),allowed=new Set<string>();
  for(const item of configured){const u=origin(item);if(!hosts.has(u.hostname)||!['http:','https:'].includes(u.protocol))throw new Error('Origen integrado ajeno al servidor');allowed.add(u.origin);}
  if(!allowed.has(app.origin)||new URL(env.APP_URL!).pathname!=='/servicios')throw new Error('URL integrada inválida');
  return {production,appOrigin:app.origin,allowed};
 }

 if(env.PORTABLE_MODE==='1'&&!production){
  if(env.NODE_ENV!=='local-server')throw new Error('El modo portable HTTP requiere el entorno de servidor local');
  const hosts=new Set(localAddresses());
  const allowed=new Set<string>();for(const item of configured){const u=origin(item);if(u.protocol!=='http:'||!hosts.has(u.hostname)||Number(u.port||80)!==Number(env.PORT))throw new Error('El servidor local solo acepta direcciones de sus interfaces de red y el puerto configurado');allowed.add(u.origin);}
  if(!allowed.has(app.origin))throw new Error('La URL local debe corresponder a este equipo y figurar en los orígenes permitidos');
  return {production,appOrigin:app.origin,allowed};
 }
 if(production&&(app.protocol!=='https:'||!configured.length))throw new Error('Producción requiere APP_URL HTTPS y ALLOWED_ORIGINS explícito');
 const allowed=new Set<string>();
 for(const item of configured){const u=origin(item);if(u.protocol==='http:'&&(production||!loopback(u.hostname)))throw new Error('HTTP solo se permite para localhost y 127.0.0.1 en desarrollo');allowed.add(u.origin);}
 if(!production){
  if(app.protocol==='http:'&&Number(app.port||80)!==Number(env.PORT||3000))throw new Error('APP_URL y PORT deben indicar el mismo puerto en desarrollo local');
  if(app.protocol==='http:'&&!loopback(app.hostname))throw new Error('APP_URL HTTP debe ser local en desarrollo');
  allowed.add('http://localhost:3000');allowed.add('http://127.0.0.1:3000');
  if(loopback(app.hostname)&&app.protocol==='http:'){const port=app.port||'80';allowed.add(`http://localhost:${port}`);allowed.add(`http://127.0.0.1:${port}`);}else allowed.add(app.origin);
 }
 if(!allowed.has(app.origin))throw new Error('APP_URL debe figurar en ALLOWED_ORIGINS');
 return {production,appOrigin:app.origin,allowed};
}
export function isAllowedOrigin(value:string,env:NodeJS.ProcessEnv=process.env){try{const u=origin(value);return value===u.origin&&originPolicy(env).allowed.has(u.origin);}catch{return false;}}
export function corsOrigins(req:Request,res:Response,next:NextFunction){
 // The scoped history bridge has its own constant-time key check and rejects Origin.
 // Its private loopback port is deliberately not an allowed browser origin.
 if(process.env.GMP_SUPERVISED==='1'&&['/printer-tab/bridge/history','/printer-tab/bridge/access'].includes(req.path)&&!req.get('origin')&&['127.0.0.1','::ffff:127.0.0.1','::1'].includes(req.socket.remoteAddress||''))return next();
 if(process.env.PORTABLE_MODE==='1'&&process.env.NODE_ENV==='local-server'&&![...originPolicy().allowed].some(v=>new URL(v).host===req.get('host')))return res.status(403).json({error:'La dirección solicitada no corresponde a este servidor. Usa una de las URL mostradas al abrir el EXE.'});
 const value=req.get('origin');if(value&&!isAllowedOrigin(value)){
  let detail='invalid';try{detail=new URL(value).origin;}catch{}
  console.warn(JSON.stringify({event:'API_ORIGIN_REJECTED',origin:detail,path:req.path.startsWith('/public/')?'/public/[redacted]':req.path.split('?')[0],allowed:[...originPolicy().allowed]}));
  return res.status(403).json({error:'El origen de la solicitud no está permitido. Abre la aplicación desde su URL configurada.'});
 }
 if(value){res.setHeader('Access-Control-Allow-Origin',value);res.setHeader('Access-Control-Allow-Credentials','true');res.vary('Origin');}
 if(req.method==='OPTIONS'){res.setHeader('Access-Control-Allow-Methods','GET, HEAD, POST, PUT, OPTIONS');res.setHeader('Access-Control-Allow-Headers','Content-Type, X-CSRF-Token');return res.sendStatus(204);}
 next();
}
