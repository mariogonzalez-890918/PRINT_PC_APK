import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
export async function exportDependencies(names,out){
 const rootRequire=createRequire(path.resolve('package.json')),versions=new Map(),processed=new Set(),moduleRoot=path.join(out,'node_modules');
 async function copy(name,fromRequire,parent){
  let entry;try{entry=fromRequire.resolve(name+'/package.json');}catch{for(const folder of fromRequire.resolve.paths(name)||[]){const candidate=path.join(folder,...name.split('/'),'package.json');try{await fs.access(candidate);entry=candidate;break;}catch{}}if(!entry){try{let loc=path.dirname(fromRequire.resolve(name));while(loc!==path.dirname(loc)){try{const p=JSON.parse(await fs.readFile(path.join(loc,'package.json'),'utf8'));if(p.name===name){entry=path.join(loc,'package.json');break;}}catch{}loc=path.dirname(loc);}}catch{}}if(!entry)return;}
  const source=path.dirname(await fs.realpath(entry)),pkg=JSON.parse(await fs.readFile(entry,'utf8')),existing=versions.get(name);
  if(existing===pkg.version)return;
  const dest=existing?path.join(parent,'node_modules',...name.split('/')):path.join(moduleRoot,...name.split('/'));
  const key=source+'>'+dest;if(processed.has(key))return;processed.add(key);if(!existing)versions.set(name,pkg.version);
  await fs.mkdir(path.dirname(dest),{recursive:true});await fs.cp(source,dest,{recursive:true,dereference:true,filter:src=>!path.relative(source,src).split(path.sep).includes('node_modules')});
  const req=createRequire(path.join(source,'package.json'));for(const dep of Object.keys({...pkg.dependencies,...pkg.optionalDependencies}))await copy(dep,req,dest);
 }
 for(const name of names)await copy(name,rootRequire,out);
}
