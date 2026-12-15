const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process'),http=require('node:http'),crypto=require('node:crypto');
const root=path.dirname(process.execPath);process.chdir(root);
const node=path.join(root,'runtime','node.exe');
function run(args){const p=cp.spawnSync(node,args,{cwd:root,stdio:'inherit',windowsHide:true,env:{...process.env,...(fs.existsSync('.env')?readEnv():{})}});if(p.status!==0)throw new Error('El proceso no terminó correctamente. Revisa la configuración y el mensaje anterior.');}
function readEnv(){const env={};for(const line of fs.readFileSync('.env','utf8').split(/\r?\n/)){const m=line.match(/^([A-Z_]+)=(.*)$/);if(m){let v=m[2];try{v=JSON.parse(v);}catch{}env[m[1]]=String(v);}}return env;}
async function setup(){
 const {startSetup}=require('./setup-server.cjs');
 return new Promise((resolve,reject)=>{
  const server=startSetup({root,onSaved:resolve,verifyDatabase:async(databaseUrl)=>{
   const p=cp.spawnSync(node,['dist-server/verify-database.js'],{cwd:root,windowsHide:true,encoding:'utf8',timeout:15000,env:{...process.env,GMP_SETUP_DATABASE_URL:databaseUrl}});
   try{const result=JSON.parse((p.stdout||'').trim());if(result.ok===true&&p.status===0)return {ok:true};return {ok:false,code:/^[A-Z0-9_]{2,30}$/.test(result.code||'')?result.code:'CONNECTION_FAILED'};}catch{return {ok:false,code:p.error?.code==='ETIMEDOUT'?'CONNECTION_TIMEOUT':'CONNECTION_CHECK_FAILED'};}
  },onReady:({url,port})=>{console.log(`Configuración inicial en puerto temporal ${port}. Abre:\n${url}`);if(process.env.GMP_SETUP_NO_BROWSER!=='1')cp.spawn('explorer.exe',[url],{windowsHide:true,stdio:'ignore'});}});
  server.on('error',()=>reject(new Error('No se pudo abrir la configuración local; revisa los puertos disponibles.')));
 });
}

(async()=>{console.log('Grupo Mi Pan · Gestión de Servicios de Sistemas');if(process.argv[2]==='--check'){run(['dist-server/check.js']);return;}if(!fs.existsSync('.env'))await setup();if(process.argv[2]==='--restore'){if(!process.argv[3])throw new Error('Indica el archivo de respaldo');run(['dist-server/restore.js',path.resolve(process.argv[3])]);return;}run(['node_modules/prisma/build/index.js','migrate','deploy']);run(['dist-server/init.js',...(process.argv[2]==='--apply-initial-accounts'?['--apply-provisioning']:[])]);if(process.argv[2]==='--apply-initial-accounts')return;console.log('Acceso web: '+readEnv().APP_URL);run(['dist-server/index.js']);})().catch(e=>{process.exitCode=1;console.error(e.message);console.error('Presiona Enter para cerrar.');process.stdin.resume();process.stdin.once('data',()=>process.exit(1));});
