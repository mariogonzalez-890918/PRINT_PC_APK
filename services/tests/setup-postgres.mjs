// Integration against an isolated PostgreSQL 18.6 cluster. Never uses DATABASE_URL from the installation.
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import net from 'node:net';
import {randomBytes} from 'node:crypto';
import {spawn,spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import pg from 'pg';
const {startSetup}=createRequire(import.meta.url)('../scripts/setup-server.cjs');
const project=process.cwd(),bin=path.resolve(process.env.TEST_PG_BIN||'tmp/pg-tools/pgsql/bin');
const version=spawnSync(path.join(bin,'postgres.exe'),['--version'],{encoding:'utf8'});assert.match(version.stdout,/18\.6/);
const temp=await fs.mkdtemp(path.join(os.tmpdir(),'gmp-setup-pg186-')),dbDir=path.join(temp,'postgres'),password=randomBytes(24).toString('hex');
const probe=net.createServer();await new Promise(r=>probe.listen(0,'127.0.0.1',r));const dbPort=probe.address().port;await new Promise(r=>probe.close(r));
const appProbe=net.createServer();await new Promise(r=>appProbe.listen(0,'127.0.0.1',r));const appPort=appProbe.address().port;await new Promise(r=>appProbe.close(r));
const packaged=process.env.TEST_PACKAGED_SETUP==='1',releaseRoot=path.resolve('release/Servidor-GrupoMiPan');if(packaged){for(const name of ['.env','data','cuentas-iniciales.json'])assert.equal(await fs.access(path.join(releaseRoot,name)).then(()=>true,()=>false),false,'La carpeta del paquete debe estar libre de datos/configuración antes de probar');}
const databaseUrl=`postgresql://servicios:${password}@127.0.0.1:${dbPort}/servicios`;let child,bootstrap,started=false,client;let logs='';
try{
 console.log('Setup: preparar PostgreSQL 18.6 temporal');await fs.writeFile(path.join(temp,'password'),password,{mode:0o600});
 const init=spawnSync(path.join(bin,'initdb.exe'),['-D',dbDir,'--username=servicios','--pwfile='+path.join(temp,'password'),'--auth=scram-sha-256','--encoding=UTF8','--no-locale'],{encoding:'utf8',windowsHide:true});assert.equal(init.status,0,'No se pudo crear el cluster temporal de prueba');await fs.unlink(path.join(temp,'password'));
 const start=spawnSync(path.join(bin,'pg_ctl.exe'),['start','-D',dbDir,'-o',`-p ${dbPort} -h 127.0.0.1`,'-l',path.join(temp,'postgres.log'),'-w'],{stdio:'ignore',windowsHide:true});assert.equal(start.status,0,'No se pudo iniciar PostgreSQL temporal');started=true;
 const maintenanceUrl=new URL(databaseUrl);maintenanceUrl.pathname='/postgres';client=new pg.Client({connectionString:maintenanceUrl.href,connectionTimeoutMillis:5000});await client.connect();await client.query('CREATE DATABASE servicios');await client.end();
 console.log('Setup: base temporal creada; preparar datos existentes');const env={...process.env,DATABASE_URL:databaseUrl,APP_TEST:'1',NODE_ENV:'test',INITIAL_ACCOUNTS_FILE:'',ADMIN_SYSTEMS_PASSWORD:'',TECH_SUPPORT_PASSWORD:'',ADMIN_SUPPORT_PASSWORD:''};
 const migrate=spawnSync(process.execPath,['node_modules/prisma/build/index.js','migrate','deploy'],{env,encoding:'utf8',windowsHide:true});assert.equal(migrate.status,0,'No se pudieron aplicar las migraciones al fixture temporal');
 client=new pg.Client({connectionString:databaseUrl,connectionTimeoutMillis:5000});await client.connect();await client.query('INSERT INTO "Role" (id,name) VALUES ($1,$2)',['ADMIN','Perfil existente']);const fixtureHash='hash-sintetico-que-no-debe-cambiar';await client.query('INSERT INTO "User" (id,email,name,"passwordHash","roleId") VALUES ($1,$2,$3,$4,$5)',['fixture-existing','existing@example.test','Cuenta existente',fixtureHash,'ADMIN']);await client.query('INSERT INTO "AuditLog" (id,actor,action,entity,details) VALUES ($1,$2,$3,$4,$5)',['fixture-audit','fixture','EXISTING_RECORD','existing','{}']);
 console.log('Setup: enviar formulario desde localhost y verificar SELECT 1');const setupRoot=packaged?releaseRoot:path.join(temp,'setup');await fs.mkdir(setupRoot,{recursive:true});let verified=false;let ready;
 if(packaged){child=spawn(path.join(releaseRoot,'Servidor-GrupoMiPan.exe'),[],{cwd:releaseRoot,env:{...process.env,GMP_SETUP_NO_BROWSER:'1',APP_TEST:'0',INITIAL_ACCOUNTS_FILE:''},windowsHide:true,stdio:['ignore','pipe','pipe']});child.stdout.on('data',b=>logs+=b);child.stderr.on('data',b=>logs+=b);const deadline=Date.now()+60000;while(Date.now()<deadline){const match=logs.match(/http:\/\/127\.0\.0\.1:(\d+)\/[a-f0-9]{64}/);if(match){ready={url:match[0],port:Number(match[1])};break;}await new Promise(r=>setTimeout(r,150));}assert.ok(ready,'El exe no abrió la configuración temporal');}
 else ready=await new Promise(r=>{bootstrap=startSetup({root:setupRoot,onReady:r,log:()=>{},verifyDatabase:async(url)=>{assert.equal(url,databaseUrl);const check=spawnSync(process.execPath,['dist-server/verify-database.js'],{env:{...env,GMP_SETUP_DATABASE_URL:url},encoding:'utf8',windowsHide:true});const result=JSON.parse(check.stdout);verified=result.ok;return result;}});});

 const html=await (await fetch(ready.url)).text(),csrf=html.match(/name="_csrf" value="([^"]+)"/)[1];const body=new URLSearchParams({_csrf:csrf,host:'127.0.0.1',dbport:String(dbPort),database:'servicios',dbuser:'servicios',dbpassword:password,environment:'development',port:String(appPort),url:`http://localhost:${appPort}`,backup:randomBytes(24).toString('hex')});
 const saved=await fetch(ready.url,{method:'POST',headers:{Origin:`http://localhost:${ready.port}`,'Content-Type':'application/x-www-form-urlencoded'},body});assert.equal(saved.status,200,await saved.text());assert.ok(packaged||verified);
 const config=Object.fromEntries((await fs.readFile(path.join(setupRoot,'.env'),'utf8')).split('\n').map(l=>{const i=l.indexOf('=');return [l.slice(0,i),JSON.parse(l.slice(i+1))];}));assert.equal(config.PORT,String(appPort));assert.equal(config.APP_URL,`http://localhost:${appPort}`);
 console.log('Setup: iniciar servidor sin alterar cuentas existentes');const before=(await client.query('SELECT id,email,"passwordHash","roleId","mustChangePassword" FROM "User" ORDER BY id')).rows;
 // This is the launcher's normal initialization path: an existing account must stay unchanged.
 if(!packaged){const initialize=spawnSync(process.execPath,['dist-server/init.js'],{cwd:project,env:{...env,...config,INITIAL_ACCOUNTS_FILE:'',DATA_DIR:path.join(temp,'files')},encoding:'utf8',windowsHide:true});assert.equal(initialize.status,0,'No se pudo iniciar con la base existente de prueba');}
 assert.deepEqual((await client.query('SELECT id,email,"passwordHash","roleId","mustChangePassword" FROM "User" ORDER BY id')).rows,before);
 if(!packaged){child=spawn(process.execPath,['dist-server/index.js'],{cwd:project,env:{...env,...config,APP_TEST:'0',DATA_DIR:path.join(temp,'files')},windowsHide:true,stdio:['ignore','pipe','pipe']});child.stdout.on('data',b=>logs+=b);child.stderr.on('data',b=>logs+=b);}
 const until=Date.now()+240000;let readyApp=false;while(Date.now()<until){try{readyApp=(await fetch(`http://127.0.0.1:${appPort}/api/health`,{signal:AbortSignal.timeout(1500)})).ok;if(readyApp)break;}catch{}await new Promise(r=>setTimeout(r,150));}assert.ok(readyApp,'El servidor de prueba no inició');
 for(const host of ['localhost','127.0.0.1']){const origin=`http://${host}:${appPort}`;const response=await fetch(`http://127.0.0.1:${appPort}/api/auth/me`,{method:'OPTIONS',headers:{Origin:origin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'Content-Type, X-CSRF-Token'}});assert.equal(response.status,204);assert.equal(response.headers.get('access-control-allow-origin'),origin);}
 const denied=await fetch(`http://127.0.0.1:${appPort}/api/health`,{headers:{Origin:'https://untrusted.example'}});assert.equal(denied.status,403);
 assert.deepEqual((await client.query('SELECT id,email,"passwordHash","roleId","mustChangePassword" FROM "User" ORDER BY id')).rows,before);assert.equal((await client.query('SELECT count(*)::int n FROM "AuditLog" WHERE id=$1',['fixture-audit'])).rows[0].n,1);assert.ok(!logs.includes(password));
 console.log((packaged?'EXE REAL: ':'')+'PASS SETUP PostgreSQL 18.6: guardado desde localhost en puerto temporal, SELECT 1, PORT/APP_URL coherentes, arranque real, CORS local permitido, origen ajeno bloqueado y cuentas/hashes/datos existentes conservados.');
}finally{
 if(bootstrap?.listening)await new Promise(r=>bootstrap.close(r));if(child)spawnSync('taskkill',['/pid',String(child.pid),'/t','/f'],{windowsHide:true,stdio:'ignore'});if(packaged){const file=path.join(releaseRoot,'.env');const saved=await fs.readFile(file,'utf8').catch(()=>null);if(saved?.includes(JSON.stringify(databaseUrl)))await fs.unlink(file);await fs.rmdir(path.join(releaseRoot,'data')).catch(()=>{});}if(client)await client.end().catch(()=>{});if(started)spawnSync(path.join(bin,'pg_ctl.exe'),['stop','-D',dbDir,'-m','fast','-w'],{windowsHide:true,stdio:'ignore'});await fs.rm(temp,{recursive:true,force:true,maxRetries:10,retryDelay:250});
}
