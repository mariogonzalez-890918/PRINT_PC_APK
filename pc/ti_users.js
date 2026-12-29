/* Visibility follows server-provided capabilities; the API independently enforces roles. */
function applyUserRole(identity){
 currentUser=identity;$('inventoryRemote').style.display=identity.can_activate?'inline-flex':'none';$('roleBadge').textContent=identity.role_label+' · '+identity.email;$('workspace').classList.toggle('auditor',identity.role==='auditor');
 for(const n of document.querySelectorAll('[data-edit-only]'))n.hidden=!identity.can_edit_inventory;
 for(const n of document.querySelectorAll('[data-admin-only]'))n.hidden=!identity.can_manage_users;
}
async function initUsers(){
 if(!currentUser.can_manage_users)return;const form=$('userForm');let editingEmail='';
 function reset(){editingEmail='';form.reset();field(form,'email').disabled=false;field(form,'password').required=true;field(form,'password').placeholder='';$('saveUser').textContent='Crear usuario';}
 async function refreshUsers(){
  const data=await legacy('users');$('ownerIdentity').textContent=data.owner;$('userRows').replaceChildren();
  for(const user of data.users){const row=node('tr');for(const v of [user.name,user.email,({auditor:'Auditor',sistemas:'Sistemas',administrador_ti:'Administrador'}[user.role]||user.role),user.enabled?'Activo':'Inactivo'])row.append(node('td',v));const cell=node('td'),edit=node('button','Editar perfil','secondary');edit.onclick=()=>{editingEmail=user.email;for(const key of ['name','email','role'])field(form,key).value=user[key];field(form,'enabled').value=String(Boolean(user.enabled));field(form,'email').disabled=true;field(form,'password').value='';field(form,'password').required=false;field(form,'password').placeholder='Vacía para conservar la actual';$('saveUser').textContent='Guardar usuario';form.scrollIntoView({block:'start'});};cell.append(edit);row.append(cell);$('userRows').append(row);}
 }
 $('cancelUser').onclick=reset;form.onsubmit=run(async()=>{const b=Object.fromEntries(new FormData(form));b.email=editingEmail||b.email;b.operation=editingEmail?'update':'create';b.enabled=b.enabled==='true';await legacy('users/save',b);reset();await refreshUsers();notify('Usuario guardado. Si se modificó el perfil o contraseña, sus sesiones anteriores quedaron cerradas.');});
 await refreshUsers();
}

async function initFleet(){
 if(!currentUser.can_edit_inventory)return;
 async function refreshFleet(){
  const data=await legacy('updates');$('fleetGuide').textContent=data.bootstrap_required;if(!$('targetVersion').value)$('targetVersion').value=data.version;
  for(const [id,suffix] of [['bootstrap64',''],['bootstrap32','-x86'],['bootstrapXP','-XP-x86'],['bootstrap7','-Windows7-x86']]){$(id).href=data.releases+'/download/v'+(suffix==='-XP-x86'||suffix==='-Windows7-x86'?'0.9.5':data.version)+'/PRINTER-TAB-Instalador-'+(suffix==='-XP-x86'||suffix==='-Windows7-x86'?'0.9.5':data.version)+suffix+'.exe';$(id).target='_blank';$(id).rel='noopener';}
  $('bootstrapKit').href=data.releases+'/download/v'+data.version+'/PRINTER-TAB-Kit-Actualizacion-'+data.version+'.zip';
  $('fleetRows').replaceChildren();for(const pc of data.devices){const row=node('tr'),cell=node('td'),check=node('input');check.type='checkbox';check.value=pc.id;check.dataset.updatePc='1';check.disabled=!currentUser.can_manage_users||!pc.enabled||!pc.capable||Boolean(pc.server_host);check.setAttribute('aria-label','Homologar '+pc.name);cell.append(check);row.append(cell);for(const value of [pc.name,pc.branch||'Sin sucursal',pc.version||'No reportada',pc.architecture||'Edición anterior',pc.os_name||'Sin reporte; requiere instalación inicial',(pc.update_seen||pc.seen)&&Date.now()/1000-(pc.update_seen||pc.seen)<90?'Conectada':'Sin conexión reciente',pc.server_host?'Servidor: actualización manual':!pc.capable?'Requiere instalación inicial compatible':({queued:'Pendiente',downloading:'Descargando',deferred:'En espera',ready:'Lista para instalar',installing:'Instalando',completed:'Actualizada',error:'Error'}[pc.update_status]||pc.update_status||'Disponible')+' · '+(pc.update_message||'')])row.append(node('td',value));$('fleetRows').append(row);}
  $('fleetAll').checked=false;$('fleetAll').disabled=!currentUser.can_manage_users;
 }
 $('checkUpdateVersion').onclick=run(async()=>{const data=await legacy('updates/check',{version:$('targetVersion').value});notify(data.message);});
 $('fleetAll').onchange=()=>{for(const box of $('fleetRows').querySelectorAll('input:not(:disabled)'))box.checked=$('fleetAll').checked;};$('refreshFleet').onclick=run(refreshFleet);$('scheduleUpdates').onclick=run(async()=>{const ids=[...$('fleetRows').querySelectorAll('input:checked')].map(c=>c.value);if(!ids.length)throw Error('Selecciona al menos una PC compatible.');if(!confirm('¿Enviar la versión '+$('targetVersion').value+' a '+ids.length+' PC(s)? Se instalará cuando no tengan trabajos pendientes. Mantén el panel y agente abiertos.'))return;const data=await legacy('updates/schedule',{devices:ids,version:$('targetVersion').value});await refreshFleet();notify(data.scheduled+' actualización(es) programadas. '+data.skipped.join(' · '));});
 await refreshFleet();
}
