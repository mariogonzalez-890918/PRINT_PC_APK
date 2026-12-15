import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {DatabaseSync} from 'node:sqlite';
import {randomBytes,createCipheriv} from 'node:crypto';
import {recoverSettingsKey} from '../portable/recover-settings.mjs';
import {readConfig} from '../portable/config.mjs';
const encrypt=(key,value)=>{const iv=randomBytes(12),c=createCipheriv('aes-256-gcm',Buffer.from(key,'hex'),iv);return Buffer.concat([iv,c.update(value),c.final(),c.getAuthTag()]).toString('base64');};
async function fixture(fn){const home=await fs.mkdtemp(path.join(os.tmpdir(),'gmp-key-recovery-'));try{
 await fs.mkdir(path.join(home,'data'));await fs.mkdir(path.join(home,'data/documents'));await fs.writeFile(path.join(home,'data/documents/signed.pdf'),'PDF-firmado-no-modificar');await fs.writeFile(path.join(home,'config.json'),JSON.stringify({port:8088,settingsKey:'perdida'}));
 const db=new DatabaseSync(path.join(home,'data/servicios.sqlite'));const key=randomBytes(32).toString('hex');let smtp,zoho;
 try{db.exec(await fs.readFile('portable/schema.sql','utf8'));db.exec('PRAGMA user_version=1');db.prepare('INSERT INTO Role(id,name) VALUES(?,?)').run('ADMIN','Administrador');db.prepare('INSERT INTO User(id,email,name,passwordHash,roleId) VALUES(?,?,?,?,?)').run('mario','sistemas@grupomipan.com','Mario','hash-original-no-cambiar','ADMIN');smtp=JSON.stringify({host:'smtp.example.test',password:encrypt(key,'smtp-secreto')});zoho=JSON.stringify(encrypt(key,JSON.stringify({refreshToken:'token-secreto'})));db.prepare('INSERT INTO AppSetting(key,value) VALUES(?,?)').run('smtp',smtp);db.prepare('INSERT INTO ZohoIntegration(id,enabled,configuration) VALUES(?,?,?)').run('default',1,zoho);}finally{db.close();}
 await fn({home,key,smtp,zoho});
 }finally{await fs.rm(home,{recursive:true,force:true,maxRetries:4,retryDelay:150});}}
test('sin autorización ni copia de clave no modifica la base ni genera otra',async()=>fixture(async({home})=>{assert.equal(await recoverSettingsKey(home),null);assert.equal((await fs.readdir(home)).some(n=>n.startsWith('recuperacion')),false);}));
test('recupera una clave válida desde copia y comprueba SMTP/OAuth antes de usarla',async()=>fixture(async({home,key,smtp,zoho})=>{
 await fs.writeFile(path.join(home,'config.json.antes-de-actualizar-1'),JSON.stringify({settingsKey:key}));await fs.writeFile(path.join(home,'config.json.antes-de-actualizar-2'),JSON.stringify({settingsKey:randomBytes(32).toString('hex')}));
 const r=await recoverSettingsKey(home);assert.equal(r.key,key);const db=new DatabaseSync(path.join(home,'data/servicios.sqlite'),{readOnly:true});try{assert.equal(db.prepare("SELECT value FROM AppSetting WHERE key='smtp'").get().value,smtp);assert.equal(db.prepare("SELECT configuration FROM ZohoIntegration WHERE id='default'").get().configuration,zoho);}finally{db.close();}
}));
test('clave nueva con copia consistente: conserva usuarios, documentos y ciphertext; recuperación reanudable',async()=>fixture(async({home,key,smtp,zoho})=>{
 const first=await recoverSettingsKey(home,{allowNew:true});assert.match(first.key,/^[a-f0-9]{64}$/);assert.notEqual(first.key,key);
 const prepared=JSON.parse(await fs.readFile(path.join(home,'.recuperacion-clave-pendiente.json'),'utf8'));
 const saved=new DatabaseSync(path.join(prepared.directory,'data/servicios.sqlite'),{readOnly:true});try{assert.equal(saved.prepare("SELECT value FROM AppSetting WHERE key='smtp'").get().value,smtp);assert.equal(saved.prepare('SELECT passwordHash FROM User').get().passwordHash,'hash-original-no-cambiar');}finally{saved.close();}
 assert.equal(await fs.readFile(path.join(prepared.directory,'data/documents/signed.pdf'),'utf8'),'PDF-firmado-no-modificar');
 const resumed=await recoverSettingsKey(home);assert.equal(resumed.key,first.key);
 const db=new DatabaseSync(path.join(home,'data/servicios.sqlite'),{readOnly:true});try{assert.equal(db.prepare('SELECT passwordHash FROM User').get().passwordHash,'hash-original-no-cambiar');assert.equal(db.prepare("SELECT value FROM AppSetting WHERE key LIKE 'recovery:%:smtp'").get().value,smtp);assert.equal(db.prepare("SELECT configuration FROM ZohoIntegration WHERE id LIKE 'recovery:%'").get().configuration,zoho);assert.equal(db.prepare("SELECT count(*) n FROM AppSetting WHERE key='smtp'").get().n,0);assert.equal(db.prepare('SELECT count(*) n FROM AuditLog').get().n,1);}finally{db.close();}
 const loaded=await readConfig(home);assert.equal(loaded.config.settingsKey,first.key);assert.equal(await fs.access(path.join(home,'.recuperacion-clave-pendiente.json')).then(()=>true,()=>false),false);assert.equal(await fs.readFile(path.join(home,'data/documents/signed.pdf'),'utf8'),'PDF-firmado-no-modificar');
}));
