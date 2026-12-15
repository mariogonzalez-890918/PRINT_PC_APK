import fs from 'node:fs/promises';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {build} from 'esbuild';
import {sealPortable} from './seal-portable.mjs';
import * as tar from 'tar';
import {exportDependencies} from './export-dependencies.mjs';

if(process.platform!=='win32')throw new Error('Construye este EXE en Windows');
const stage=path.resolve('tmp/portable-app'),temp=path.resolve('tmp'),release=path.resolve('release');await fs.mkdir(temp,{recursive:true});await fs.mkdir(release,{recursive:true});
function run(args,env={}){const r=spawnSync(process.execPath,args,{env:{...process.env,...env},encoding:'utf8',maxBuffer:20*1024**2});if(r.status!==0)throw new Error((r.stdout||'')+(r.stderr||'')||'Falló la construcción');return r.stdout;}
const schema=(await fs.readFile('prisma/schema.prisma','utf8')).replace('provider = "prisma-client-js"','provider = "prisma-client-js"\n output = "../tmp/portable-generated"').replace('provider = "postgresql"','provider = "sqlite"');
await fs.writeFile('portable/schema.prisma',schema);console.log('Generando almacenamiento integrado…');
run(['node_modules/prisma/build/index.js','generate','--schema','portable/schema.prisma'],{DATABASE_URL:'file:./servicios.sqlite'});
const sql=run(['node_modules/prisma/build/index.js','migrate','diff','--from-empty','--to-schema-datamodel','portable/schema.prisma','--script'],{DATABASE_URL:'file:./servicios.sqlite'});
await fs.writeFile('portable/schema.sql',sql+'\n'+await fs.readFile('portable/immutability.sql','utf8'));
run(['node_modules/typescript/bin/tsc','--noEmit','--pretty','false']);run(['node_modules/vite/bin/vite.js','build']);
await fs.mkdir(stage,{recursive:true});
if(!process.argv.includes('--refresh')){
 const manifest=JSON.parse(await fs.readFile('package.json','utf8'));
 await exportDependencies(Object.keys(manifest.dependencies).filter(n=>!['prisma','pg','react','react-dom'].includes(n)),stage);
 await fs.mkdir(path.join(stage,'runtime'),{recursive:true});await fs.copyFile(process.execPath,path.join(stage,'runtime/node.exe'));
}
await fs.cp('tmp/portable-generated',path.join(stage,'node_modules/.prisma/client'),{recursive:true,dereference:true});
const plugins=[{name:'portable-storage',setup(b){b.onResolve({filter:/^\.\/backup\.js$/},a=>a.importer.replaceAll('\\','/').includes('/server/')?{path:path.resolve('portable/backup.ts')}:null);}}];
await build({entryPoints:{index:'server/index.ts',init:'portable/initialize.ts'},bundle:true,platform:'node',format:'esm',packages:'external',outdir:path.join(stage,'dist-server'),plugins});
for(const name of ['dist','public','docs'])await fs.cp(name,path.join(stage,name),{recursive:true});
await fs.mkdir(path.join(stage,'portable'),{recursive:true});
for(const file of ['entry.mjs','restore.mjs','pending-restore.mjs','recover-key.mjs','key-check.mjs','schema.sql'])await fs.copyFile('portable/'+file,path.join(stage,'portable',file));
await build({entryPoints:['portable/config.mjs'],outfile:path.join(stage,'portable/config.mjs'),bundle:true,platform:'node',format:'esm',packages:'external'});
await build({entryPoints:['portable/managed.mjs'],outfile:path.join(stage,'portable/managed.mjs'),bundle:true,platform:'node',format:'esm',packages:'external'});
const accounts=process.env.GMP_INITIAL_ACCOUNTS||path.join(process.env.USERPROFILE,'.codex/private/servicios-sistemas/cuentas-iniciales.json');
// Private packaging input contains bcrypt hashes, never plaintext credentials.
const provisioning=JSON.parse(await fs.readFile(accounts,'utf8'));if(provisioning.version!==2||provisioning.accounts?.length!==2||!provisioning.accounts.every(a=>/^\$2[aby]\$12\$[./A-Za-z0-9]{53}$/.test(a.passwordHash)))throw new Error('Archivo protegido de cuentas iniciales inválido');
await fs.writeFile(path.join(stage,'portable/initial-accounts.json'),JSON.stringify(provisioning));
await fs.writeFile(path.join(stage,'package.json'),JSON.stringify({name:'servicios-grupomipan-portable',type:'module',version:'1.0.0'}));
if(process.argv.includes('--stage-only')){console.log('Aplicación preparada: '+stage);process.exit(0);}
console.log('Integrando aplicación y motor dentro del EXE…');
const archive=path.join(temp,'portable-payload.tgz');await tar.c({file:archive,cwd:stage,gzip:{level:6}},await fs.readdir(stage));
await sealPortable(archive,temp,release,{standalone:process.argv.includes('--standalone')||process.argv.includes('--network8090'),network8090:process.argv.includes('--network8090')});
