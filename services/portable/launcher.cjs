const fs=require('node:fs/promises');
const path=require('node:path');
const os=require('node:os');
const {spawn}=require('node:child_process');
const {createHash}=require('node:crypto');
const tar=require('tar');
async function run(){
 const home=path.dirname(process.execPath);
 console.log('Grupo Mi Pan · Preparando servidor portable…');
 const sea=require('node:sea'),payload=Buffer.from(sea.getAsset('application'));
 const version=createHash('sha256').update(payload).digest('hex').slice(0,24);
 const base=path.join(process.env.LOCALAPPDATA||os.tmpdir(),'GrupoMiPan','ServiciosPortable'),cache=path.join(base,version);
 if(!await fs.stat(path.join(cache,'.ready')).then(()=>true,()=>false)){
  await fs.mkdir(base,{recursive:true});const temp=await fs.mkdtemp(path.join(base,'extraer-'));
  try{await fs.writeFile(path.join(temp,'payload.tgz'),payload);await tar.x({file:path.join(temp,'payload.tgz'),cwd:temp,strict:true});await fs.unlink(path.join(temp,'payload.tgz'));await fs.writeFile(path.join(temp,'.ready'),version);try{await fs.rename(temp,cache);}catch(e){if(!await fs.stat(path.join(cache,'.ready')).then(()=>true,()=>false))throw e;}}
  finally{await fs.rm(temp,{recursive:true,force:true});}
 }
 const args=process.argv.slice(2),recover=path.basename(process.execPath).toLowerCase()==='recuperar-grupomipan.exe'||args[0]==='--recuperar-clave';if(args[0]==='--recuperar-clave')args.shift();if(args.length>1||args[0]?.startsWith('-'))throw new Error('Para restaurar, arrastra un archivo .gmpportable sobre el EXE en una carpeta nueva.');
 const child=spawn(path.join(cache,'runtime/node.exe'),['--disable-warning=ExperimentalWarning',path.join(cache,'portable/entry.mjs'),...args.map(a=>path.resolve(a))],{cwd:cache,env:{...process.env,GMP_HOME:home,...(recover?{GMP_RECOVER_SETTINGS:'1'}:{})},windowsHide:true,stdio:['inherit','inherit','inherit','ipc']});
 let closing=false;for(const signal of ['SIGINT','SIGTERM'])process.on(signal,()=>{if(closing)return;closing=true;if(child.connected)child.send({type:'shutdown'},()=>{});setTimeout(()=>{if(child.exitCode===null)child.kill();},10000).unref();});
 const code=await new Promise((resolve,reject)=>{child.on('error',reject);child.on('exit',code=>resolve(code||0));});
 if(code){console.log('\nPresiona Enter para cerrar.');if(process.stdin.isTTY)await new Promise(r=>{process.stdin.resume();process.stdin.once('data',r);});}process.exitCode=code;
}
run().catch(async e=>{console.error('No se pudo abrir el servidor:',e.message);if(process.stdin.isTTY){console.log('Presiona Enter para cerrar.');await new Promise(r=>{process.stdin.resume();process.stdin.once('data',r);});}process.exitCode=1;});
