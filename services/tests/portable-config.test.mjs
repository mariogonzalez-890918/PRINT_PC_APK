import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {randomBytes} from 'node:crypto';
import {readConfig,localAddresses} from '../portable/config.mjs';
import {chooseLocalHost} from '../server/local-network.ts';

async function fixture(fn){const home=await fs.mkdtemp(path.join(os.tmpdir(),'gmp-config-'));try{await fn(home);}finally{await fs.rm(home,{recursive:true,force:true});}}
const valid=()=>({version:1,port:8088,url:'',https:false,allowedOrigins:[],settingsKey:randomBytes(32).toString('hex')});
test('configuración nueva y BOM; metadatos faltantes se completan con respaldo exacto',async()=>fixture(async home=>{
 const file=path.join(home,'config.json'),original='\uFEFF'+JSON.stringify({port:'8088',custom:'conservar'});await fs.writeFile(file,original);
 const {config}=await readConfig(home);assert.equal(config.version,1);assert.equal(config.port,8088);assert.equal(config.custom,'conservar');assert.match(config.settingsKey,/^[a-f0-9]{64}$/);assert.deepEqual(config.allowedOrigins,[]);
 const saved=(await fs.readdir(home)).find(n=>n.startsWith('config.json.antes-de-actualizar-'));assert.ok(saved);assert.equal(await fs.readFile(path.join(home,saved),'utf8'),original);
 const before=await fs.readFile(file,'utf8');await readConfig(home);assert.equal(await fs.readFile(file,'utf8'),before);
}));
test('actualizar metadatos conserva clave y archivos existentes; clave perdida no se regenera',async()=>fixture(async home=>{
 const file=path.join(home,'config.json'),key=randomBytes(32).toString('hex');await fs.mkdir(path.join(home,'data'));await fs.writeFile(path.join(home,'data/servicios.sqlite'),'fixture-protegida');await fs.writeFile(file,JSON.stringify({settingsKey:key,port:'8088'}));
 assert.equal((await readConfig(home)).config.settingsKey,key);assert.equal(await fs.readFile(path.join(home,'data/servicios.sqlite'),'utf8'),'fixture-protegida');
 for(const name of await fs.readdir(home))if(name.startsWith('config.json.antes-de-actualizar-'))await fs.unlink(path.join(home,name));
 const broken=JSON.stringify({port:8088,settingsKey:'CLAVE_INVALIDA_NO_PUBLICAR'});await fs.writeFile(file,broken);
 await assert.rejects(()=>readConfig(home),e=>e.field==='settingsKey'&&!e.message.includes('CLAVE_INVALIDA_NO_PUBLICAR')&&/ya hay datos/.test(e.message));assert.equal(await fs.readFile(file,'utf8'),broken);
}));
test('cada campo inválido se identifica sin sobrescribir ni exponer valores',async()=>fixture(async home=>{
 const file=path.join(home,'config.json');for(const [field,value] of [['version',2],['port','puerto-secreto'],['https','false'],['allowedOrigins','*'],['url',42]]){const text=JSON.stringify({...valid(),[field]:value});await fs.writeFile(file,text);await assert.rejects(()=>readConfig(home),e=>e.field===field&&!e.message.includes('puerto-secreto'));assert.equal(await fs.readFile(file,'utf8'),text);}
 await fs.writeFile(file,'{"port":');await assert.rejects(()=>readConfig(home),e=>e.field==='formato');
}));
test('orígenes locales explícitos coinciden con interfaz y puerto; producción conserva HTTPS',async()=>fixture(async home=>{
 const file=path.join(home,'config.json');await fs.writeFile(file,JSON.stringify({...valid(),url:'http://127.0.0.1:8088',allowedOrigins:['http://localhost:8088']}));assert.ok((await readConfig(home)).allowed.includes('http://localhost:8088'));
 await fs.writeFile(file,JSON.stringify({...valid(),allowedOrigins:['http://203.0.113.7:8088']}));await assert.rejects(()=>readConfig(home),e=>e.field==='allowedOrigins');
 await fs.writeFile(file,JSON.stringify({...valid(),https:true,url:'http://localhost:8088'}));await assert.rejects(()=>readConfig(home),e=>e.field==='url');
 await fs.writeFile(file,JSON.stringify({...valid(),https:true,url:'https://servicios.example',allowedOrigins:['https://servicios.example']}));assert.deepEqual((await readConfig(home)).allowed,['https://servicios.example']);
}));
test('servidor indicado admite LAN exacta y prioriza ZeroTier; no admite otros IP públicos',()=>{
 const iface=address=>({address,family:'IPv4',internal:false,netmask:'255.255.255.0',mac:'00:00:00:00:00:00',cidr:address+'/24'});
 const interfaces={'Wi-Fi':[iface('192.178.0.220')],'ZeroTier One':[iface('10.82.173.226')],Otro:[iface('203.0.113.55')]};
 const hosts=localAddresses(interfaces);assert.ok(hosts.includes('192.178.0.220'));assert.ok(hosts.includes('10.82.173.226'));assert.ok(!hosts.includes('203.0.113.55'));assert.equal(chooseLocalHost(hosts,interfaces),'10.82.173.226');assert.ok(!localAddresses({}).includes('192.178.0.220'));
});
