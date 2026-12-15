import React,{useEffect,useState} from 'react';
import {PasswordField} from './password-field';
export function BackupPanel({api,getCsrf,act,notice}:any){
 const [portable,setPortable]=useState<boolean|null>(null),[busy,setBusy]=useState(false),[password,setPassword]=useState(''),[confirm,setConfirm]=useState(''),[file,setFile]=useState<File|null>(null),[restorePassword,setRestorePassword]=useState(''),[accepted,setAccepted]=useState(false),[restoring,setRestoring]=useState(false);
 useEffect(()=>{void act(async()=>setPortable((await api('/health')).storage==='portable'));},[]);
 const download=()=>{setBusy(true);void act(async()=>{
  const r=await fetch('/servicios/api/admin/backup',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':getCsrf()},body:JSON.stringify(portable?{password}:{})});
  if(!r.ok)throw new Error((await r.json()).error);
  const url=URL.createObjectURL(await r.blob()),a=document.createElement('a');a.href=url;a.download=`GrupoMiPan-${new Date().toISOString().slice(0,10)}.${portable?'gmpportable':'gmpbackup'}`;a.click();setTimeout(()=>URL.revokeObjectURL(url),60000);setPassword('');setConfirm('');notice('Respaldo descargado. Guarda su contraseña por separado.');
 }).finally(()=>setBusy(false));};
 const restore=()=>{setBusy(true);void act(async()=>{
  if(!file||file.size>2*1024**3)throw new Error('Selecciona un respaldo .gmpportable de hasta 2 GB.');
  const data=new FormData();data.append('password',restorePassword);data.append('confirm','RESTAURAR');data.append('backup',file);
  const r=await fetch('/servicios/api/admin/restore',{method:'POST',headers:{'X-CSRF-Token':getCsrf()},body:data}),result=await r.json();
  if(!r.ok)throw new Error(result.error);setRestorePassword('');setRestoring(true);notice(result.message);
  let attempts=0;const poll=setInterval(()=>{void fetch('/servicios/api/health',{cache:'no-store'}).then(r=>{if(r.ok){clearInterval(poll);location.href='/servicios/';}}).catch(()=>{});if(++attempts>=90){clearInterval(poll);setRestoring(false);setBusy(false);notice('La restauración fue preparada. Revisa la ventana del servidor y vuelve a abrir la aplicación.');}},2000);
 }).finally(()=>{setBusy(false);});};
 return <section className="card narrow"><h2>Respaldos</h2><p>Incluye usuarios, inventario, hojas, evidencias, firmas, PDF y configuración.</p>
 {portable&&<><PasswordField label="Contraseña del respaldo (mínimo 4 caracteres)" minLength={4} maxLength={256} autoComplete="new-password" value={password} onChange={e=>setPassword(e.target.value)}/><PasswordField label="Confirma la contraseña" value={confirm} onChange={e=>setConfirm(e.target.value)}/></>}
 <button className="primary" disabled={busy||restoring||portable===null||!!portable&&(password.length<4||password!==confirm)} onClick={download}>{busy?'Procesando…':'Descargar respaldo'}</button>
 {portable?<><h3>Subir respaldo</h3><p>Selecciona el archivo y escribe su contraseña. Se verifica antes de restaurar. El servidor se reinicia automáticamente y tendrás que iniciar sesión con las cuentas del respaldo.</p><label className="field"><span>Archivo de respaldo (.gmpportable, hasta 2 GB)</span><input type="file" accept=".gmpportable" disabled={busy||restoring} onChange={e=>setFile(e.target.files?.[0]||null)}/></label><PasswordField label="Contraseña del respaldo que vas a subir" minLength={4} maxLength={256} autoComplete="off" value={restorePassword} onChange={e=>setRestorePassword(e.target.value)}/><label className="accept"><input type="checkbox" checked={accepted} onChange={e=>setAccepted(e.target.checked)}/>Restaurar este respaldo como datos activos. Los datos actuales se conservarán en una carpeta «Datos-anteriores» del servidor.</label><button className="primary" disabled={busy||restoring||!file||restorePassword.length<4||!accepted} onClick={restore}>{restoring?'Reiniciando servidor…':busy?'Verificando respaldo…':'Subir respaldo y restaurar'}</button><p className="hint">Para otro servidor: abre el EXE en una carpeta, entra como administrador y usa Subir respaldo. Mantén abierta la ventana del servidor.</p></>:<p>La edición PostgreSQL utiliza Restaurar.cmd con el servidor detenido.</p>}
 </section>;
}
