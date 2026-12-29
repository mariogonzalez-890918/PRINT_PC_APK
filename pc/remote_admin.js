'use strict';
function renderAdministration(data){
 fleetTasks=data.tasks||[];const previous=$('adminPc').value,select=$('adminPc');select.replaceChildren(new Option('Selecciona una PC',''));
 for(const pc of devices){const option=new Option(pc.name+(pc.admin_capable?'':' · requiere 1.0.0'),pc.id);option.disabled=!pc.admin_capable||!pc.online;select.append(option);}select.value=previous;
 $('taskRows').replaceChildren();const names={users:'Consultar usuarios',shutdown:'Apagar',restart:'Reiniciar',cancel_shutdown:'Cancelar apagado',password:'Cambiar contraseña Windows',send_file:'Enviar archivo'};
 for(const task of fleetTasks){const row=document.createElement('tr');for(const value of [task.name||'PC',names[task.action]||task.action,task.state,task.detail+(task.result?.file?' · '+task.result.file:'')])row.append(node('td',value));$('taskRows').append(row);}
 updateWindowsUsers();
}
function updateWindowsUsers(){const result=fleetTasks.find(t=>t.device===$('adminPc').value&&t.action==='users'&&t.state==='completed'),previous=$('windowsUser').value;$('windowsUser').replaceChildren(new Option('Primero consulta los usuarios locales',''));for(const name of result?.result?.users||[])$('windowsUser').append(new Option(name,name));$('windowsUser').value=previous;}
$('adminPc').onchange=updateWindowsUsers;
function selectedAdminPc(){const pc=devices.find(p=>p.id===$('adminPc').value);if(!pc||!pc.admin_capable||!pc.online)throw Error('Selecciona una PC actualizada y conectada.');return pc;}
async function task(action,extra={},route='task'){
 const pc=selectedAdminPc();if(['shutdown','restart'].includes(action)&&!confirm((action==='shutdown'?'Apagar':'Reiniciar')+' '+pc.name+' en 1 segundo después de recibir la orden. Se pueden perder cambios sin guardar. ¿Continuar?'))return;
 if(action==='password'&&!confirm('¿Cambiar la contraseña de la cuenta local seleccionada en '+pc.name+'?'))return;
 const answer=await api(route,{device:pc.id,action,confirmation:pc.name,...extra});notice('Operación registrada. Se ejecutará una vez al recibirla la PC.');await refresh();
 let attempts=0;const poll=async()=>{try{await refresh();const item=fleetTasks.find(t=>t.id===answer.id);if(item&&['queued','claimed'].includes(item.state)&&++attempts<65)setTimeout(poll,3000);}catch(e){notice(e.message,true);}};setTimeout(poll,1500);
}
for(const action of ['users','shutdown','restart','cancel_shutdown'])$('task_'+action).onclick=()=>task(action).catch(e=>notice(e.message,true));
$('windowsPassword').onsubmit=async event=>{event.preventDefault();const old=$('windowsCurrent').value,next=$('windowsNew').value,repeat=$('windowsRepeat').value;try{if(next!==repeat)throw Error('Las contraseñas nuevas no coinciden.');await task('password',{username:$('windowsUser').value,currentPassword:old,newPassword:next});}catch(e){notice(e.message,true);}finally{$('windowsCurrent').value='';$('windowsNew').value='';$('windowsRepeat').value='';}};
$('sendRemoteFile').onclick=async()=>{$('sendRemoteFile').disabled=true;try{const file=$('remoteFile').files[0];if(!file||file.size>10*1024*1024)throw Error('Selecciona un archivo de hasta 10 MB.');notice('Enviando archivo…');const bytes=new Uint8Array(await file.arrayBuffer());let text='';for(let n=0;n<bytes.length;n+=32768)text+=String.fromCharCode(...bytes.subarray(n,n+32768));await task('send_file',{name:file.name,data:btoa(text)},'send-file');$('remoteFile').value='';}catch(e){notice(e.message,true);}finally{$('sendRemoteFile').disabled=false;}};
