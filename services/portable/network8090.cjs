const fs=require('node:fs/promises'),syncFS=require('node:fs'),path=require('node:path'),os=require('node:os'),net=require('node:net'),{spawnSync}=require('node:child_process'),{createHash,randomBytes}=require('node:crypto');
const firewallScript=typeof GMP_ZT_FIREWALL_SCRIPT==='string'?GMP_ZT_FIREWALL_SCRIPT:syncFS.readFileSync(path.join(__dirname,'zerotier-firewall.ps1'),'utf8');
async function configure(home){
 const qaPort=Number(process.env.GMP_TEST_PORT),port=process.env.GMP_TEST_NO_FIREWALL==='1'&&process.env.GMP_NO_BROWSER==='1'&&Number.isInteger(qaPort)&&qaPort>=1024&&qaPort<=65535?qaPort:8090;
 await fs.mkdir(home,{recursive:true});
 try{const pid=Number(await fs.readFile(path.join(home,'.servidor.lock'),'utf8'));if(Number.isInteger(pid)&&pid>0){try{process.kill(pid,0);throw new Error('Cierra la ventana anterior de Servicios (Ctrl+C) antes de iniciar el puerto 8090.');}catch(e){if(e.code!=='ESRCH')throw e;}}}catch(e){if(e.code!=='ENOENT')throw e;}
 await new Promise((resolve,reject)=>{const s=net.createServer(socket=>socket.destroy());s.once('error',()=>reject(new Error('El puerto '+port+' no esta disponible. No se inicia otro proyecto ni se elige 8080 o 8766.')));s.listen({host:'0.0.0.0',port,exclusive:true},()=>s.close(resolve));});
 const file=path.join(home,'servidor.json');let original=null,config={};try{original=await fs.readFile(file,'utf8');config=JSON.parse(original.replace(/^\uFEFF/,''));}catch(e){if(e.code!=='ENOENT')throw new Error('No se pudo leer servidor.json; conserva el archivo para revisarlo.');}
 if(!config||typeof config!=='object'||Array.isArray(config))throw new Error('servidor.json debe contener un objeto de opciones de red');
 const next={...config,port};if(next.https!==true){next.url='';next.allowedOrigins=[];}
 if(JSON.stringify(config)!==JSON.stringify(next)){
  if(original!==null)await fs.writeFile(file+'.antes-de-8090-'+Date.now()+'-'+randomBytes(3).toString('hex'),original,{flag:'wx',mode:0o600});
  const temp=file+'.tmp-'+randomBytes(6).toString('hex');try{await fs.writeFile(temp,JSON.stringify(next,null,2),{flag:'wx',mode:0o600});await fs.rename(temp,file);}finally{await fs.rm(temp,{force:true});}
 }
 console.log('Servicios configurado en puerto '+port+'. Los puertos 8080 y 8766 quedan disponibles para sus proyectos.');
}
const psLiteral=v=>"'"+v.replaceAll("'","''")+"'";
function parseResult(text){const lines=String(text||'').split(/\r?\n/).filter(v=>v.trim().startsWith('{'));for(const line of lines.reverse())try{return JSON.parse(line);}catch{}return null;}
async function firewall(home){
 if(process.env.GMP_TEST_NO_FIREWALL==='1'){console.log('Prueba automatizada: no se modifican reglas de Windows.');return;}
 const script=path.join(home,'Habilitar-ZeroTier-8090.ps1');await fs.writeFile(script,firewallScript,{mode:0o600});
 const payload=Buffer.from(require('node:sea').getAsset('application')),version=createHash('sha256').update(payload).digest('hex').slice(0,24),program=path.join(process.env.LOCALAPPDATA||os.tmpdir(),'GrupoMiPan/ServiciosPortable',version,'runtime/node.exe');
 const powershell=path.join(process.env.SystemRoot||'C:\\Windows','System32/WindowsPowerShell/v1.0/powershell.exe');
 const args=['-NoLogo','-NoProfile','-ExecutionPolicy','Bypass','-File',script,'-ProgramPath',program];
 const check=spawnSync(powershell,[...args,'-CheckOnly'],{windowsHide:true,encoding:'utf8',timeout:20000}),state=parseResult(check.stdout);
 if(state?.status==='READY'){console.log('Acceso ZeroTier TCP 8090 verificado en el firewall.');return;}
 if(state?.status==='NO_ZEROTIER'){console.log('No se detecto ZeroTier. Conecta el servidor a tu red ZeroTier para acceso remoto.');return;}
 console.log('Windows solicitara permiso para habilitar Servicios TCP 8090 exclusivamente en ZeroTier.');
 const argumentText='-NoLogo -NoProfile -ExecutionPolicy Bypass -File "'+script+'" -ProgramPath "'+program+'"';
 const command='$ErrorActionPreference="Stop";try{$p=Start-Process -FilePath '+psLiteral(powershell)+' -ArgumentList '+psLiteral(argumentText)+' -Verb RunAs -WindowStyle Hidden -Wait -PassThru;exit $p.ExitCode}catch{exit 1}';
 const elevated=spawnSync(powershell,['-NoLogo','-NoProfile','-EncodedCommand',Buffer.from(command,'utf16le').toString('base64')],{windowsHide:true,stdio:'ignore',timeout:90000});
 if(elevated.status===0){const verify=spawnSync(powershell,[...args,'-CheckOnly'],{windowsHide:true,encoding:'utf8',timeout:20000});if(parseResult(verify.stdout)?.status==='READY'){console.log('Firewall verificado: Servicios TCP 8090 habilitado por ZeroTier.');return;}}
 console.log('No se pudo confirmar la regla. Para habilitar acceso remoto vuelve a abrir este EXE como administrador. El firewall sigue activo.');
}
module.exports={configure,firewall,parseResult};
