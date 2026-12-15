import fs from 'node:fs/promises';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {inject} from 'postject';
import {build} from 'esbuild';
import {createRequire} from 'node:module';
if(process.platform!=='win32')throw new Error('Construye el paquete Windows en Windows');
const out=path.resolve('release/Servidor-GrupoMiPan');await fs.mkdir(out,{recursive:true});
const config=path.resolve('tmp/sea-config.json');await fs.mkdir('tmp',{recursive:true});const blob=path.resolve('tmp/launcher.blob');const launcher=path.resolve('tmp/launcher-bundled.cjs');await build({entryPoints:['scripts/launcher.cjs'],bundle:true,platform:'node',format:'cjs',outfile:launcher});await fs.writeFile(config,JSON.stringify({main:launcher,output:blob,disableExperimentalSEAWarning:true}));
const r=spawnSync(process.execPath,['--experimental-sea-config',config],{stdio:'inherit'});if(r.status)throw new Error('No se pudo preparar el ejecutable');
const exe=path.join(out,'Servidor-GrupoMiPan.exe');const binary=await fs.readFile(process.execPath);const pe=binary.readUInt32LE(0x3c),optional=pe+24,cert=optional+(binary.readUInt16LE(optional)===0x20b?112:96)+8*4;binary.writeUInt32LE(0,cert);binary.writeUInt32LE(0,cert+4);await fs.writeFile(exe,binary);await inject(exe,'NODE_SEA_BLOB',await fs.readFile(blob),{sentinelFuse:'NODE_SEA_FUSE_fce680ab2cc467b6e072b8b5df1996b2'});
await fs.mkdir(path.join(out,'runtime'),{recursive:true});await fs.copyFile(process.execPath,path.join(out,'runtime/node.exe'));
for(const name of ['dist','dist-server','prisma','docs','public'])await fs.cp(path.resolve(name),path.join(out,name),{recursive:true,dereference:true});
// Export actual production dependency files rather than machine-specific pnpm junctions.
const manifest=JSON.parse(await fs.readFile('package.json','utf8')),rootRequire=createRequire(path.resolve('package.json')),versions=new Map(),processed=new Set();
const moduleRoot=path.join(out,'node_modules');await fs.mkdir(moduleRoot,{recursive:true});
async function exportDependency(name,fromRequire,parent){
 let entry;try{entry=fromRequire.resolve(name+'/package.json');}catch{for(const folder of fromRequire.resolve.paths(name)||[]){const candidate=path.join(folder,...name.split('/'),'package.json');try{await fs.access(candidate);entry=candidate;break;}catch{}}if(!entry){try{let loc=path.dirname(fromRequire.resolve(name));while(loc!==path.dirname(loc)){try{const p=JSON.parse(await fs.readFile(path.join(loc,'package.json'),'utf8'));if(p.name===name){entry=path.join(loc,'package.json');break;}}catch{}loc=path.dirname(loc);}}catch{}}if(!entry)return;}
 const source=path.dirname(await fs.realpath(entry)),pkg=JSON.parse(await fs.readFile(entry,'utf8'));
 const existing=versions.get(name);
 const destination=existing?path.join(parent,'node_modules',...name.split('/')):path.join(moduleRoot,...name.split('/'));
 const key=source+'>'+destination;if(processed.has(key))return;processed.add(key);
 let needsCopy=true;try{const prev=JSON.parse(await fs.readFile(path.join(destination,'package.json'),'utf8'));if(prev.version===pkg.version)needsCopy=false;}catch{}
 if(!existing)versions.set(name,pkg.version);
 if(needsCopy){await fs.mkdir(path.dirname(destination),{recursive:true});await fs.cp(source,destination,{recursive:true,dereference:true,filter:src=>!path.relative(source,src).split(path.sep).includes('node_modules')});}
 const require=createRequire(path.join(source,'package.json'));for(const dep of Object.keys({...pkg.dependencies,...pkg.optionalDependencies}))await exportDependency(dep,require,destination);
}
if(!process.argv.includes('--refresh'))for(const name of Object.keys(manifest.dependencies)){await exportDependency(name,rootRequire,out);console.log('Dependencia incluida: '+name);}
const prismaRequire=createRequire(rootRequire.resolve('@prisma/client/package.json'));
const generated=path.dirname(prismaRequire.resolve('.prisma/client/package.json'));await fs.cp(generated,path.join(moduleRoot,'.prisma/client'),{recursive:true,dereference:true});
for(const name of ['package.json','.env.example','README.md'])await fs.copyFile(name,path.join(out,name));
await fs.writeFile(path.join(out,'Restaurar.cmd'),'@echo off\r\ncd /d "%~dp0"\r\n"Servidor-GrupoMiPan.exe" --restore "%~1"\r\npause\r\n');
console.log('Paquete generado: '+out+'\nDistribuye la carpeta completa. No copies .env ni data de desarrollo.');
