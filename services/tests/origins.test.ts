import test from 'node:test';
import assert from 'node:assert/strict';
import {originPolicy,isAllowedOrigin} from '../server/origins.js';
import os from 'node:os';
const dev={NODE_ENV:'development',PORT:'3000',APP_URL:'http://localhost:3000'};
test('desarrollo admite ambos nombres locales y bloquea puertos y sitios ajenos',()=>{
 assert.ok(isAllowedOrigin('http://localhost:3000',dev));assert.ok(isAllowedOrigin('http://127.0.0.1:3000',dev));
 assert.equal(isAllowedOrigin('http://localhost:3001',dev),false);assert.equal(isAllowedOrigin('https://malicioso.example',dev),false);assert.equal(isAllowedOrigin('null',dev),false);
});
test('un puerto local alternativo debe coincidir con APP_URL',()=>{
 assert.throws(()=>originPolicy({...dev,PORT:'3001'}),/puerto/);const env={...dev,PORT:'3001',APP_URL:'http://localhost:3001'};assert.ok(isAllowedOrigin('http://127.0.0.1:3001',env));
});
test('producción exige HTTPS y una lista explícita sin comodines',()=>{
 assert.throws(()=>originPolicy({NODE_ENV:'production',APP_URL:'https://servicios.example'}),/ALLOWED_ORIGINS/);
 assert.throws(()=>originPolicy({NODE_ENV:'production',APP_URL:'https://servicios.example',ALLOWED_ORIGINS:'http://localhost:3000'}),/HTTP/);
 const env={NODE_ENV:'production',PORT:'3000',APP_URL:'https://servicios.example',ALLOWED_ORIGINS:'https://servicios.example,https://panel.example'};
 assert.ok(isAllowedOrigin('https://servicios.example',env));assert.equal(isAllowedOrigin('http://localhost:3000',env),false);assert.equal(isAllowedOrigin('https://servicios.example.evil.test',env),false);
});
test('portable local limita puertos, entorno e interfaces; HTTPS mantiene la política de producción',()=>{
 const local={NODE_ENV:'local-server',PORTABLE_MODE:'1',PORT:'8088',APP_URL:'http://127.0.0.1:8088',ALLOWED_ORIGINS:'http://127.0.0.1:8088,http://localhost:8088'};
 assert.ok(isAllowedOrigin('http://localhost:8088',local));assert.equal(isAllowedOrigin('http://localhost:3000',local),false);
 assert.throws(()=>originPolicy({...local,NODE_ENV:'development'}),/entorno/);
 assert.throws(()=>originPolicy({...local,ALLOWED_ORIGINS:local.ALLOWED_ORIGINS+',http://203.0.113.77:8088'}),/interfaces/);
 assert.throws(()=>originPolicy({...local,ALLOWED_ORIGINS:local.ALLOWED_ORIGINS+',http://localhost:8089'}),/puerto/);
 assert.throws(()=>originPolicy({...local,NODE_ENV:'production'}),/HTTPS/);
 const https={...local,NODE_ENV:'production',APP_URL:'https://servicios.example',ALLOWED_ORIGINS:'https://servicios.example'};assert.ok(isAllowedOrigin('https://servicios.example',https));assert.equal(isAllowedOrigin('http://localhost:8088',https),false);
});
test('LAN y ZeroTier del servidor se admiten solo cuando pertenecen a sus interfaces',()=>{
 const original=os.networkInterfaces;const address=(ip:string)=>({address:ip,family:'IPv4' as const,internal:false,netmask:'255.255.255.0',mac:'00:00:00:00:00:00',cidr:ip+'/24'});
 try{os.networkInterfaces=()=>({'LAN':[address('192.178.0.220')],'ZeroTier':[address('10.82.173.226')]});
  const env={NODE_ENV:'local-server',PORTABLE_MODE:'1',PORT:'8088',APP_URL:'http://10.82.173.226:8088',ALLOWED_ORIGINS:'http://localhost:8088,http://127.0.0.1:8088,http://192.178.0.220:8088,http://10.82.173.226:8088'};
  for(const value of env.ALLOWED_ORIGINS.split(','))assert.ok(isAllowedOrigin(value,env));
  assert.equal(isAllowedOrigin('http://192.178.0.221:8088',env),false);assert.equal(isAllowedOrigin('http://10.82.173.226:3000',env),false);
  os.networkInterfaces=()=>({});assert.throws(()=>originPolicy(env),/interfaces/);
 }finally{os.networkInterfaces=original;}
});
