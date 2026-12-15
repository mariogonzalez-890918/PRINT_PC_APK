// Run from services/. Keeps application code and data separate; never copies provisioning credentials.
import fs from 'node:fs/promises';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {build} from '../services/node_modules/esbuild/lib/main.js';
import {exportDependencies} from '../services/scripts/export-dependencies.mjs';
const project=path.resolve('..'),stage=path.join(project,'.build/services-app');
function run(args,env={}){const r=spawnSync(process.execPath,args,{env:{...process.env,...env},encoding:'utf8',maxBuffer:20*1024**2});if(r.status!==0)throw new Error((r.stdout||'')+(r.stderr||''));}
await fs.mkdir('tmp',{recursive:true});
const schema=(await fs.readFile('prisma/schema.prisma','utf8')).replace('provider = "prisma-client-js"','provider = "prisma-client-js"\n output = "../tmp/portable-generated"').replace('provider = "postgresql"','provider = "sqlite"');
await fs.writeFile('portable/schema.prisma',schema);
run(['node_modules/prisma/build/index.js','generate','--schema','portable/schema.prisma'],{DATABASE_URL:'file:./servicios.sqlite'});
run(['node_modules/typescript/bin/tsc','--noEmit','--pretty','false']);run(['node_modules/vite/bin/vite.js','build']);
await fs.mkdir(stage,{recursive:true});
await fs.mkdir(path.join(stage,'runtime'),{recursive:true});await fs.copyFile('Node-LICENSE.txt',path.join(stage,'runtime/LICENSE.txt'));
await fs.mkdir(path.join(stage,'licenses'),{recursive:true});
for(const name of ['react','react-dom'])await fs.copyFile(path.join('node_modules',name,'LICENSE'),path.join(stage,'licenses',name+'-LICENSE.txt'));
if(!process.argv.includes('--refresh')){
 const manifest=JSON.parse(await fs.readFile('package.json','utf8'));
 await exportDependencies(Object.keys(manifest.dependencies).filter(n=>!['prisma','pg','react','react-dom'].includes(n)),stage);
 await fs.mkdir(path.join(stage,'runtime'),{recursive:true});await fs.copyFile(process.execPath,path.join(stage,'runtime/node.exe'));
}
await fs.cp('tmp/portable-generated',path.join(stage,'node_modules/.prisma/client'),{recursive:true,dereference:true});
const plugins=[{name:'portable-storage',setup(b){b.onResolve({filter:/^\.\/backup\.js$/},a=>a.importer.replaceAll('\\','/').includes('/server/')?{path:path.resolve('portable/backup.ts')}:null);}}];
await build({entryPoints:{index:'server/index.ts'},bundle:true,platform:'node',format:'esm',packages:'external',outdir:path.join(stage,'dist-server'),plugins});
for(const name of ['dist','public'])await fs.cp(name,path.join(stage,name),{recursive:true});
await fs.mkdir(path.join(stage,'portable'),{recursive:true});
for(const file of ['entry.mjs','restore.mjs','pending-restore.mjs','unified-config.mjs','schema.sql','recover-key.mjs','key-check.mjs'])await fs.copyFile('portable/'+file,path.join(stage,'portable',file));
for(const file of ['config.mjs','managed.mjs'])await build({entryPoints:['portable/'+file],outfile:path.join(stage,'portable',file),bundle:true,platform:'node',format:'esm',packages:'external'});
await fs.writeFile(path.join(stage,'package.json'),JSON.stringify({name:'printer-tab-servicios',type:'module',version:'0.9.6'}));
console.log('Módulo completo preparado: '+stage);
