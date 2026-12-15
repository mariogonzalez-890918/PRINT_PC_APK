const http=require('node:http'),net=require('node:net'),crypto=require('node:crypto'),fs=require('node:fs'),path=require('node:path');
function error(code,message,status=400){return Object.assign(new Error(message),{code,status});}
function parseOrigin(value){try{const u=new URL(value);if(u.username||u.password||u.pathname!=='/'||u.search||u.hash||!['http:','https:'].includes(u.protocol))return null;return u.origin===value?u:null;}catch{return null;}}
function validateAccess(form){
 const mode=form.environment||'development',port=Number(form.port||3000);if(!['development','production'].includes(mode))throw error('ENVIRONMENT_INVALID','Selecciona desarrollo local o producción.');
 if(!Number.isInteger(port)||port<1||port>65535)throw error('APP_PORT_INVALID','El puerto del servidor debe estar entre 1 y 65535.');
 let url;try{url=new URL(form.url);}catch{throw error('APP_URL_INVALID','La URL de acceso no es válida. Usa protocolo, dirección y puerto.');}
 if(!parseOrigin(url.origin)||url.username||url.password||url.pathname!=='/'||url.search||url.hash)throw error('APP_URL_INVALID','La URL de acceso no debe contener credenciales, rutas ni parámetros.');
 const local=['localhost','127.0.0.1'].includes(url.hostname);
 if(mode==='production'&&url.protocol!=='https:')throw error('HTTPS_REQUIRED','En producción, la URL de acceso debe utilizar HTTPS.');
 if(mode==='development'&&(url.protocol!=='http:'||!local))throw error('LOCAL_URL_REQUIRED','En desarrollo local usa http://localhost:PUERTO o http://127.0.0.1:PUERTO.');
 if(mode==='development'&&Number(url.port||80)!==port)throw error('APP_PORT_MISMATCH',`La URL utiliza el puerto ${url.port||80}, pero el servidor está configurado en ${port}. Haz coincidir ambos puertos.`);
 const list=(form.origins||'').split(',').map(s=>s.trim()).filter(Boolean);
 if(mode==='production'&&!list.length)throw error('ORIGINS_REQUIRED','En producción debes indicar la lista explícita de orígenes permitidos.');
 const allowed=new Set();for(const value of list){const u=parseOrigin(value);if(!u)throw error('ALLOWED_ORIGIN_INVALID','Cada origen permitido debe contener solo protocolo, dominio y puerto.');if(mode==='production'&&u.protocol!=='https:')throw error('ORIGIN_HTTPS_REQUIRED','Todos los orígenes de producción deben utilizar HTTPS.');if(mode==='development'&&(u.protocol!=='http:'||!['localhost','127.0.0.1'].includes(u.hostname)))throw error('ORIGIN_LOCAL_REQUIRED','En desarrollo solo se permiten orígenes HTTP locales.');allowed.add(u.origin);}
 if(mode==='development'){for(const p of new Set([3000,port]))for(const h of ['localhost','127.0.0.1'])allowed.add(`http://${h}:${p}`);}
 if(!allowed.has(url.origin))throw error('APP_ORIGIN_NOT_LISTED','Incluye la URL de acceso en la lista de orígenes permitidos.');
 return {mode,port,url:url.origin,allowed:[...allowed]};
}
async function checkPort(port){for(const host of ['127.0.0.1','0.0.0.0']){const probe=net.createServer();await new Promise((resolve,reject)=>{probe.once('error',()=>reject(error('APP_PORT_IN_USE',`No se puede escuchar en el puerto ${port}; comprueba si otra instancia lo está utilizando.`,409)));probe.listen({port,host,exclusive:true},()=>probe.close(resolve));});}}
function startSetup({root,verifyDatabase,onSaved=()=>{},onReady=()=>{},log=entry=>console.warn(JSON.stringify(entry)),listenPort=0,checkAvailablePort=checkPort}){
 const nonce=crypto.randomBytes(32).toString('hex'),csrf=crypto.randomBytes(32).toString('hex'),hasAccounts=fs.existsSync(path.join(root,'cuentas-iniciales.json'));let busy=false;
 const server=http.createServer(async(req,res)=>{
  res.setHeader('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'");res.setHeader('Referrer-Policy','same-origin');res.setHeader('Cache-Control','no-store');res.setHeader('X-Content-Type-Options','nosniff');
  const actualPort=server.address().port,allowed=[`http://127.0.0.1:${actualPort}`,`http://localhost:${actualPort}`];
  const reject=(e,details={})=>{log({event:'SETUP_REJECTED',code:e.code||'SETUP_FAILED',setupPort:actualPort,...details});res.writeHead(e.status||400,{'Content-Type':'text/plain; charset=utf-8'}).end(e.message);};
  if(!['127.0.0.1','::1','::ffff:127.0.0.1'].includes(req.socket.remoteAddress))return reject(error('SETUP_NOT_LOCAL','La configuración inicial solo está disponible desde este equipo.',403));
  if(!allowed.some(value=>new URL(value).host===req.headers.host))return reject(error('SETUP_HOST_INVALID','La dirección local o el puerto de configuración no coinciden. Usa el enlace mostrado en la consola.',403));
  if(req.url!=='/'+nonce){res.writeHead(404).end();return;}
  if(req.method==='GET'){
   res.setHeader('Content-Type','text/html; charset=utf-8');res.end(`<!doctype html><html lang="es"><meta charset="utf-8"><title>Configurar servidor Grupo Mi Pan</title><style>body{font:16px Segoe UI;background:#f3f5f8;color:#142f53;max-width:700px;margin:40px auto}form{background:white;padding:30px;border-radius:12px}label{display:block;margin:16px 0}input,select{display:block;width:95%;padding:10px;margin-top:5px}button{background:#142f53;color:white;padding:14px;border:0;border-radius:6px}small{display:block}</style><h1>Servidor de Servicios · Grupo Mi Pan</h1><p>Configuración local de primera instalación. PostgreSQL y la base deben existir. Esta pantalla usa el puerto temporal ${actualPort}; la aplicación utilizará el puerto indicado abajo.</p><form method="POST"><input type="hidden" name="_csrf" value="${csrf}"><label>Servidor PostgreSQL<input name="host" value="localhost" required></label><label>Puerto PostgreSQL<input name="dbport" type="number" min="1" max="65535" value="5432" required></label><label>Base de datos existente<input name="database" value="servicios" required></label><label>Usuario PostgreSQL<input name="dbuser" value="servicios" required></label><label>Contraseña PostgreSQL<input name="dbpassword" type="password" required></label><label>Entorno<select name="environment"><option value="development">Desarrollo local (HTTP)</option><option value="production">Producción (HTTPS y proxy)</option></select></label><label>Puerto real de la aplicación<input name="port" type="number" min="1" max="65535" value="3000" required></label><label>URL de acceso<input name="url" type="url" value="http://localhost:3000" required></label><label>Orígenes permitidos, separados por comas<input name="origins" placeholder="https://servicios.tu-dominio.com"><small>Obligatorio en producción. HTTPS público puede usar 443 mientras el proxy se comunica con el puerto interno 3000.</small></label>${hasAccounts?'<p>Archivo protegido de cuentas detectado. Las cuentas existentes no se alteran al iniciar.</p>':'<p>Si la base ya contiene cuentas, conserva sus credenciales. Estos campos se utilizan únicamente para una instalación nueva.</p><label>Contraseña inicial de Mario<input name="admin1" type="password" minlength="10"></label><label>Contraseña provisional inicial de Antonio<input name="admin2" type="password" minlength="10"></label>'}<label>Clave de respaldos (consérvala fuera del servidor)<input name="backup" type="password" minlength="20" required></label><button>Guardar e iniciar servidor</button></form></html>`);return;
  }
  if(req.method!=='POST'){res.writeHead(405).end();return;}
  const supplied=req.headers.origin;
  let refOrigin=null;try{refOrigin=new URL(req.headers.referer).origin;}catch{}
  if(supplied?!allowed.includes(supplied):!allowed.includes(refOrigin))return reject(error('SETUP_ORIGIN_INVALID','El origen de la solicitud no coincide con esta pantalla. Abre el enlace local mostrado en la consola y vuelve a guardar; localhost y 127.0.0.1 deben usar el puerto temporal de configuración.',403),{origin:parseOrigin(supplied)?.origin||(supplied==='null'?'opaque':'missing-or-invalid'),allowed});
  if(req.headers['sec-fetch-site']==='cross-site')return reject(error('SETUP_CROSS_SITE','La solicitud proviene de otro sitio. Abre la configuración directamente en este equipo.',403));
  if(!String(req.headers['content-type']||'').startsWith('application/x-www-form-urlencoded'))return reject(error('SETUP_CONTENT_TYPE','El formulario debe enviarse como formulario web.',415));
  let ownsLock=false;try{
   let body='';for await(const b of req){body+=b;if(Buffer.byteLength(body)>20000)throw error('SETUP_TOO_LARGE','El formulario supera el tamaño permitido.',413);}
   const form=Object.fromEntries(new URLSearchParams(body)),value=Buffer.from(form._csrf||''),expected=Buffer.from(csrf);
   if(value.length!==expected.length||!crypto.timingSafeEqual(value,expected))throw error('SETUP_CSRF_INVALID','La protección CSRF no es válida. Recarga la pantalla de configuración.',403);
   if(busy)throw error('SETUP_BUSY','Ya hay un guardado en curso. Espera a que termine.',409);busy=true;ownsLock=true;
   const access=validateAccess(form),dbPort=Number(form.dbport);
   if(!form.host||!/^[a-zA-Z0-9.-]+$/.test(form.host)||!Number.isInteger(dbPort)||dbPort<1||dbPort>65535||!form.database||!form.dbuser||!form.dbpassword)throw error('DATABASE_FIELDS_INVALID','Revisa servidor, puerto, base, usuario y contraseña de PostgreSQL.');
   if(!form.backup||form.backup.length<20)throw error('BACKUP_KEY_INVALID','La clave de respaldos debe contener al menos 20 caracteres.');
   if((form.admin1&&form.admin1.length<10)||(form.admin2&&form.admin2.length<10))throw error('INITIAL_FIELDS_INVALID','Las contraseñas iniciales, si se indican para una instalación nueva, deben tener al menos 10 caracteres.');
   await checkAvailablePort(access.port);
   const databaseUrl=`postgresql://${encodeURIComponent(form.dbuser)}:${encodeURIComponent(form.dbpassword)}@${form.host}:${dbPort}/${encodeURIComponent(form.database)}`;
   const check=await verifyDatabase(databaseUrl);if(!check.ok)throw error('DATABASE_CONNECTION_'+check.code,`No se pudo verificar PostgreSQL (${check.code}). No se guardó la configuración; revisa conexión y permisos.`);
   const env={DATABASE_URL:databaseUrl,APP_URL:access.url,PORT:String(access.port),NODE_ENV:access.mode,ALLOWED_ORIGINS:access.allowed.join(','),TRUST_PROXY:access.mode==='production'?'1':'0',DATA_DIR:'./data',SETTINGS_KEY:crypto.randomBytes(32).toString('hex'),BACKUP_KEY:form.backup,ADMIN_SYSTEMS_PASSWORD:form.admin1||'',TECH_SUPPORT_PASSWORD:form.admin2||'',PG_DUMP_PATH:'pg_dump',PG_RESTORE_PATH:'pg_restore'};
   try{fs.writeFileSync(path.join(root,'.env'),Object.entries(env).map(([k,v])=>`${k}=${JSON.stringify(v)}`).join('\n'),{mode:0o600,flag:'wx'});}catch(e){if(e.code==='EEXIST')throw error('CONFIG_EXISTS','Ya existe .env. Se conserva su configuración; no se sobrescribe.',409);throw error('CONFIG_WRITE_FAILED','No se pudo guardar .env. Comprueba permisos de la carpeta del servidor.',500);}
   log({event:'SETUP_SAVED',setupPort:actualPort,applicationPort:access.port,appOrigin:access.url,environment:access.mode,databaseVerified:true});res.setHeader('Content-Type','text/html; charset=utf-8');res.end(`<h2>Configuración guardada</h2><p>PostgreSQL verificado. Revisa la consola para confirmar el inicio en el puerto ${access.port}.</p>`);server.close(()=>onSaved(env));
  }catch(e){reject(e.code?e:error('SETUP_FAILED','No fue posible completar la configuración. Revisa la consola del servidor.',500));}finally{if(ownsLock)busy=false;}
 });
 server.listen(listenPort,'127.0.0.1',()=>onReady({url:`http://127.0.0.1:${server.address().port}/${nonce}`,port:server.address().port}));return server;
}
module.exports={startSetup,validateAccess};
