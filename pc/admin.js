'use strict';
let currentRole='administrador';
let token = sessionStorage.getItem('jadPrintAdmin') || '';
const $ = id => document.getElementById(id);
const message = text => { $('message').textContent = text; };
function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
async function api(path,body){
 const r=await fetch('/api/'+path,{method:body?'POST':'GET',headers:{'Authorization':'Bearer '+token,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
 const result=await r.json();if(!r.ok)throw Error(result.error||'No se pudo completar la solicitud.');return result;
}
function safely(fn){return async()=>{try{await fn();}catch(e){message(e.message);}};}
function rememberFold(details,key,initial=false){
 details.dataset.fold=key;let saved=null;try{saved=localStorage.getItem('printerTabFold:'+key);}catch{}
 details.open=saved===null?initial:saved==='1';details.addEventListener('toggle',()=>{try{localStorage.setItem('printerTabFold:'+key,details.open?'1':'0');}catch{}});return details;
}
function deviceFold(title,key,badge){
 const card=el('details',undefined,'device'),summary=el('summary'),body=el('div',undefined,'fold-body');summary.append(el('span',title));if(badge)summary.append(el('span',badge,'badge'));card.append(summary,body);rememberFold(card,key);return {card,body,summary};
}
function wrapSection(id,title,nodes,initial=false){
 const details=el('details',undefined,'fold'),summary=el('summary',title),body=el('div',undefined,'fold-body');
 nodes[0].before(details);for(const node of nodes){if(node.id===id)node.removeAttribute('id');if(node.tagName==='H2')node.remove();else{if(node.tagName==='SECTION')node.querySelector(':scope > h2')?.remove();body.append(node);}}
 details.id=id;details.append(summary,body);rememberFold(details,id,initial);return details;
}
function revealAnchor(){
 if($('dashboard').hidden||!location.hash)return;
 const target=$(decodeURIComponent(location.hash.slice(1)));if(!target)return;
 let parent=target;while(parent){if(parent.tagName==='DETAILS')parent.open=true;parent=parent.parentElement;}
 target.scrollIntoView({block:'start'});
}
function organizeSections(){
 const style=el('style',`.fold,.device{background:white;border:1px solid #dce5ee;border-radius:14px;margin:14px 0;overflow:hidden;padding:0}.fold>summary,.device>summary{padding:18px 22px;cursor:pointer;font-size:20px;font-weight:650;overflow-wrap:anywhere}.fold>summary::marker,.device>summary::marker{color:#1464c0}.fold[open]>summary,.device[open]>summary{border-bottom:1px solid #e7edf4}.fold-body{padding:18px 22px}.fold-body>section{margin:0;padding:0;border:0}.device{margin:0}.device>summary{padding:16px;font-size:16px}.device>summary .badge{display:block;width:fit-content;margin-top:8px}.device>.fold-body{padding:14px 16px}.grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr))}.check{overflow-wrap:anywhere}summary:focus-visible{outline:3px solid #1464c0;outline-offset:-4px}`);document.head.append(style);
 const accountSection=$('account').closest('section');accountSection.querySelector('p').textContent='Abre solo la sección y el equipo que necesitas administrar.';
 const toolbar=el('div');for(const [title,open] of [['Contraer todo',false],['Expandir todo',true]]){const button=el('button',title,'secondary');button.onclick=()=>document.querySelectorAll('details[data-fold]').forEach(d=>{d.open=open;});toolbar.append(button);}accountSection.append(toolbar);
 wrapSection('registration','Registrar equipos',[$('addPC'),$('addTablet'),$('pairing')]);
 wrapSection('connections','Conexión del servidor · LAN y VPN',[$('serviceUrl').closest('section')]);
 wrapSection('preparation','Cómo compartir y usar impresoras',[$('printerStatus').closest('section')]);
 wrapSection('computers','Computadoras',[$('pcs').previousElementSibling,$('pcs')]);
 const heading=$('permissions'),description=heading.nextElementSibling;wrapSection('permissions','Asignación avanzada por equipo',[heading,description,$('tablets')]);
 const quick=el('section');quick.id='quickAssignment';quick.append(el('h2','Compartir impresoras · 3 pasos'),el('p','1. Elige la PC que tiene la impresora. 2. Marca las impresoras. 3. Marca quién podrá imprimir.','muted'));
 const grid=el('div',undefined,'grid'),sourceLabel=el('label','1 · PC con las impresoras'),source=el('select');source.id='quickSource';source.style.width='100%';sourceLabel.append(source);
 const printBox=el('div'),receiveBox=el('div');printBox.append(el('h3','2 · Impresoras'));receiveBox.append(el('h3','3 · Equipos autorizados'));const prints=el('div'),receivers=el('div');prints.id='quickPrinters';receivers.id='quickReceivers';printBox.append(prints);receiveBox.append(receivers);grid.append(sourceLabel,printBox,receiveBox);
 const filter=el('input');filter.type='search';filter.id='quickSearch';filter.placeholder='Buscar equipo o sucursal';filter.setAttribute('aria-label','Buscar equipos para autorizar');receivers.before(filter);filter.oninput=()=>{for(const label of receivers.children)label.hidden=!label.textContent.toLocaleLowerCase('es').includes(filter.value.toLocaleLowerCase('es'));};for(const box of [prints,receivers]){box.style.maxHeight='320px';box.style.overflowY='auto';}
 const save=el('button','Compartir y autorizar');save.id='quickSave';quick.append(grid,el('p','Se habilitarán las impresoras marcadas y se agregarán permisos a los equipos elegidos. Las demás asignaciones se conservan. La PC de origen debe mantener su agente activo para imprimir.','hint'),save);accountSection.after(quick);
 save.onclick=safely(async()=>{const printerIds=[...prints.querySelectorAll('input:checked')].map(c=>c.value),deviceIds=[...receivers.querySelectorAll('input:checked')].map(c=>c.value);if(!printerIds.length||!deviceIds.length)throw Error('Marca al menos una impresora y un equipo receptor.');const result=await api('admin/quick-assignment',{source:source.value,printers:printerIds,receivers:deviceIds});await refresh();message('Listo: '+result.receivers+' equipo(s) autorizado(s) para '+result.printers+' impresora(s). En Windows usa el agente y sus colas instaladas; en Android activa el servicio PRINTER-TAB.');});
 wrapSection('jobsSection','Últimos trabajos',[$('jobs').closest('section')]);
 wrapSection('inventory','Inventario de TI, auditorías y respaldo',[$('inventory')]);
 const branding=$('branding');branding.classList.add('fold');const body=el('div',undefined,'fold-body');for(const node of Array.from(branding.children))if(node.tagName!=='SUMMARY')body.append(node);branding.append(body);rememberFold(branding,'branding');
 for(const link of document.querySelectorAll('a[href^="#"]'))link.addEventListener('click',()=>setTimeout(revealAnchor,0));
 window.addEventListener('hashchange',revealAnchor);
}
function renderQuickAssignment(data){
 const source=$('quickSource'),previous=source.value;source.replaceChildren();const pcs=data.devices.filter(d=>d.role==='pc'&&d.enabled);for(const pc of pcs){const option=el('option',pc.name+(pc.branch?' · '+pc.branch:''));option.value=pc.id;source.append(option);}if(pcs.some(pc=>pc.id===previous))source.value=previous;
 function choices(){
  $('quickSearch').value='';$('quickPrinters').replaceChildren();$('quickReceivers').replaceChildren();const printers=data.printers.filter(p=>p.pc===source.value);for(const printer of printers){const label=el('label',undefined,'check'),cb=el('input');cb.type='checkbox';cb.value=printer.id;label.append(cb,document.createTextNode(printer.name+(printer.shared===0?' · se habilitará':'')));$('quickPrinters').append(label);}
  if(!printers.length)$('quickPrinters').append(el('p','Esta PC aún no publica impresoras. Inicia su agente y pulsa Actualizar.','muted'));
  for(const device of data.devices.filter(d=>d.enabled)){const label=el('label',undefined,'check'),cb=el('input');cb.type='checkbox';cb.value=device.id;label.append(cb,document.createTextNode((device.role==='pc'?'PC · ':'Tablet / celular · ')+device.name+(device.branch?' · '+device.branch:'')));$('quickReceivers').append(label);}
  $('quickSave').disabled=!printers.length;
 }
 source.onchange=choices;choices();
}
const BRANCHES=['EJIDOS','SAN PABLO','EJE8','CUAUTITLAN'];
function branchInput(labelText){
 const label=el('label',labelText),input=el('select');const empty=el('option','Sin sucursal');empty.value='';input.append(empty);for(const name of BRANCHES){const option=el('option',name);option.value=name;input.append(option);}label.append(input);return {label,input};
}
function branchEditor(d){
 const box=el('div'),field=branchInput('Sucursal');field.input.value=d.branch||'';field.input.setAttribute('aria-label','Sucursal de '+d.name);
 const areaLabel=el('label','ÁREA'),area=el('input');area.type='text';area.maxLength=80;area.value=d.area||'';area.placeholder='Captura manual, por ejemplo: Ventas';area.setAttribute('aria-label','Área de '+d.name);areaLabel.append(area);
 const ownerLabel=el('label','Usuario responsable / asignado'),owner=el('input');owner.type='text';owner.maxLength=120;owner.value=d.responsible||'';owner.placeholder='Nombre de la persona asignada';owner.setAttribute('aria-label','Usuario responsable / asignado de '+d.name);ownerLabel.append(owner);
 const save=el('button','Guardar datos del equipo','secondary');save.onclick=safely(async()=>{await api('admin/device/branch',{devices:[d.id],branch:field.input.value,area:area.value,responsible:owner.value});await refresh();message('Datos guardados para '+d.name+'.');});box.append(field.label,areaLabel,ownerLabel,save);return box;
}
function branchGroup(container,branch){
 const key=branch||'',found=[...container.children].find(n=>n.dataset.branch===key);if(found)return found.querySelector('.branch-grid');
 const details=el('details',undefined,'branch-group'),summary=el('summary'),grid=el('div',undefined,'grid branch-grid');details.dataset.branch=key;summary.append(el('span',branch||'Sin sucursal'),el('span','0 equipos','badge'));details.append(summary,grid);rememberFold(details,container.id+':branch:'+key,true);container.append(details);return grid;
}
function countBranchGroups(container){for(const group of container.children){const grid=group.querySelector('.branch-grid');if(grid)group.querySelector('.badge').textContent=grid.children.length+' equipo(s)';}}
function setupBranches(){
 const style=el('style',`.branch-group{grid-column:1/-1;border:1px solid #dce5ee;border-radius:12px;background:#f8fafd;margin:0}.branch-group>summary{padding:14px 16px;cursor:pointer;font-size:18px;font-weight:650}.branch-group>summary .badge{margin-left:12px}.branch-grid{padding:14px;align-items:start}.branch-toolbar{display:flex;flex-wrap:wrap;gap:12px;align-items:end;margin-bottom:18px}.branch-toolbar label{min-width:220px;margin:0}.branch-toolbar input{margin-bottom:0}.branch-toolbar select{display:block;width:100%;margin-top:6px}.fold-body label>select{display:block;width:100%;margin-top:6px}.branch-select{display:flex;align-items:center;gap:8px}.branch-select input{width:auto}.branch-group[open]>summary{border-bottom:1px solid #dce5ee}`);document.head.append(style);

 const toolbar=el('div',undefined,'branch-toolbar'),field=branchInput('Sucursal para los equipos seleccionados');field.input.id='bulkBranch';const save=el('button','Asignar sucursal a seleccionados');save.onclick=safely(async()=>{
  const ids=[...$('tablets').querySelectorAll('input[data-branch-device]:checked')].map(c=>c.dataset.branchDevice);if(!ids.length)throw Error('Selecciona al menos un equipo dentro de su tarjeta.');
  await api('admin/device/branch',{devices:ids,branch:field.input.value});await refresh();message('Sucursal actualizada en '+ids.length+' equipo(s).');
 });toolbar.append(field.label,save);$('tablets').before(toolbar,el('p','Selecciona equipos dentro de sus tarjetas para asignarlos juntos. Elige Sin sucursal para quitarla. La asignación en grupo conserva el área de cada equipo.','muted'));
}
function toggleDevice(d){if(currentRole!=='administrador'&&d.enabled)return el('span','Activo · solo el Administrador puede desactivar','muted');const b=el('button',d.enabled?'Desactivar':'Reactivar','secondary');b.onclick=safely(async()=>{await api('admin/device',{id:d.id,enabled:!d.enabled});await refresh();});return b;}
function deleteDevice(d){if(currentRole!=='administrador')return el('span');const b=el('button','Eliminar equipo','secondary');b.style.color='#a21d26';b.onclick=safely(async()=>{
 if(!confirm('¿Eliminar definitivamente '+d.name+'?\n\nSe retirarán su vinculación, inventario, impresoras publicadas y permisos. Los trabajos en espera se cancelarán; el historial de impresión y la copia patrimonial con sus etiquetas se conservarán. Para volver a usarlo necesitarás registrarlo con un código nuevo.'))return;
 b.disabled=true;
 try{const result=await api('admin/device/delete',{id:d.id,confirmation:d.id});await refresh();message('Equipo eliminado: '+d.name+'.'+(result.cancelled?' Trabajos en espera cancelados: '+result.cancelled+'.':'')+(result.cleanup_errors?.length?' Algunos archivos de trabajos cancelados no se pudieron limpiar; revisa el almacenamiento del servidor.':''));}finally{if(b.isConnected)b.disabled=false;}
 });return b;}
async function refresh(){
 const me=await api('admin/me');currentRole=me.role;$('openRemote').style.display=['administrador','administrador_ti'].includes(me.role)?'inline-flex':'none';if(me.role==='auditor'){location.replace('/ti');return;}$('profileBadge').textContent=me.role_label+' · '+me.email;$('branding').hidden=me.role!=='administrador';$('saveServiceUrl').hidden=me.role!=='administrador';$('serviceUrl').readOnly=me.role!=='administrador';
 const data=await api('admin/state');$('login').hidden=true;$('dashboard').hidden=false;$('account').textContent=data.email;
 renderQuickAssignment(data);
 $('serviceUrl').value=data.service_url||'';
 $('printerStatus').textContent=data.printers.length?data.printers.length+' impresora(s) registradas. Controla cuáles se comparten y a qué equipos.':'Une las PCs con correo y código de registro; después pulsa Compartir impresoras en cada EXE.';
 const devices=new Map(data.devices.map(d=>[d.id,d]));
 data.devices.sort((a,b)=>(a.branch||'\uffff').localeCompare(b.branch||'\uffff','es')||a.name.localeCompare(b.name,'es'));
 $('pcs').replaceChildren();$('tablets').replaceChildren();$('jobs').replaceChildren();
 for(const d of data.devices){
  if(d.role==='pc'){
   const online=d.enabled&&Date.now()/1000-d.seen<45;
   const panel=deviceFold(d.name+(d.area?' · '+d.area:''),'pc:'+d.id,!d.enabled?'Desactivada':online?'Conectada':'Sin conexión'),card=panel.card,content=panel.body;
   const report=(data.printer_reports||[]).find(r=>r.device===d.id);if(report?.warning)content.append(el('p','Impresoras de esta PC: '+report.warning,'muted'));
   for(const p of data.printers.filter(p=>p.pc===d.id)){
    const label=el('label',undefined,'check'),cb=el('input');cb.type='checkbox';cb.checked=p.shared!==0;
    label.append(cb,document.createTextNode('Compartir '+p.name+(p.available?'':' · no disponible')));content.append(label);
    cb.onchange=async()=>{const requested=cb.checked;cb.disabled=true;try{await api('admin/printer-sharing',{printer:p.id,enabled:requested});p.shared=requested?1:0;message(p.name+(requested?' habilitada para compartir.':' deshabilitada para compartir.'));}catch(error){cb.checked=!requested;message(error.message);}finally{cb.disabled=false;}};
   }
   content.append(toggleDevice(d));if(!d.enabled)content.append(deleteDevice(d));content.append(branchEditor(d));branchGroup($('pcs'),d.branch).append(card);
  }
  const assigned=data.grants.filter(g=>g.tablet===d.id).length,panel=deviceFold((d.role==='pc'?'PC · ':'Móvil · ')+d.name+(d.area?' · '+d.area:''),'receiver:'+d.id,(d.enabled?'Registrado':'Desactivado')+' · '+assigned+' asignada(s)'),receiver=panel.body;
  const select=el('label','Seleccionar para asignar sucursal', 'branch-select'),selection=el('input');selection.type='checkbox';selection.dataset.branchDevice=d.id;selection.setAttribute('aria-label','Seleccionar '+d.name+' para sucursal');select.prepend(selection);receiver.append(select,branchEditor(d));
  for(const p of data.printers){const label=el('label',undefined,'check'),cb=el('input');cb.type='checkbox';cb.dataset.printer='1';cb.value=p.id;cb.checked=data.grants.some(g=>g.tablet===d.id&&g.printer===p.id);label.append(cb,document.createTextNode((devices.get(p.pc)?.name||'PC')+' · '+p.name+(p.shared===0?' · compartición desactivada':'')));receiver.append(label);}
  if(!data.printers.length)receiver.append(el('p','No hay impresoras publicadas todavía.','muted'));
  const save=el('button','Guardar asignación');save.onclick=safely(async()=>{const selected=[...receiver.querySelectorAll('input[data-printer]:checked')].map(c=>c.value);await api('admin/grants',{tablet:d.id,printers:selected});panel.summary.querySelector('.badge').textContent=(d.enabled?'Registrado':'Desactivado')+' · '+selected.length+' asignada(s)';message('Asignación guardada para '+d.name+'.');});receiver.append(save);if(d.role!=='pc')receiver.append(toggleDevice(d));if(!d.enabled)receiver.append(deleteDevice(d));branchGroup($('tablets'),d.branch).append(panel.card);
 }
 countBranchGroups($('pcs'));countBranchGroups($('tablets'));
 if(!$('pcs').children.length)$('pcs').append(el('p','Genera un código de PC y únela con su correo.','muted'));
 if(!$('tablets').children.length)$('tablets').append(el('p','Todavía no hay equipos registrados.','muted'));
 const names={queued:'En espera',claimed:'Entregado a PC · sin confirmar',submitted:'Enviado a Windows',error:'Error',unknown:'Resultado incierto · revisar'};
 for(const j of data.jobs){const row=el('tr');row.append(el('td',j.name),el('td',(devices.get(j.tablet)?.name||'Equipo')+' / '+(devices.get(j.pc)?.name||'PC')));const status=el('td');status.append(el('strong',names[j.status]||j.status),el('div',j.message,'muted'));row.append(status,el('td',new Date(j.created*1000).toLocaleString('es-MX')));$('jobs').append(row);}

 if(!refresh.anchorShown){revealAnchor();refresh.anchorShown=true;}
}
async function pair(role){const r=await api('admin/code',{role});const box=$('pairing');box.replaceChildren(el('p','Registro de '+(role==='pc'?'PC':'tablet o celular')+' · vence en 15 minutos y se usa una vez. Correo: '+$('account').textContent));const code=el('textarea');code.readOnly=true;code.value=r.registration;code.rows=5;code.style.width='100%';code.setAttribute('aria-label','Código de registro completo');const copy=el('button','Copiar código de registro');copy.onclick=async()=>{try{await navigator.clipboard.writeText(code.value);message('Código copiado. Úsalo con el correo registrado en el EXE o APK.');}catch{code.focus();code.select();message('Código seleccionado: cópialo completo con Ctrl+C.');}};box.append(code,copy);}
$('loginForm').onsubmit=async e=>{e.preventDefault();try{const r=await api('login',{email:$('email').value,password:$('password').value,remember:$('rememberLogin').checked});token=r.token;sessionStorage.setItem('jadPrintAdmin',token);$('password').value='';message('');await refresh();}catch(error){message(error.message);}};
$('addPC').onclick=safely(()=>pair('pc'));$('addTablet').onclick=safely(()=>pair('tablet'));$('refresh').onclick=safely(refresh);
$('logout').onclick=async()=>{try{await api('logout',{});}catch{}sessionStorage.removeItem('jadPrintAdmin');token='';$('dashboard').hidden=true;$('login').hidden=false;message('Sesión cerrada en este navegador.');};
(async()=>{if(!token)token=await window.printerRemember();if(token)await safely(refresh)();})();
const refreshLogo=()=>{$('brandLogo').src='/branding/logo?v='+Date.now();};
$('saveLogo').onclick=safely(async()=>{
 const file=$('logoFile').files[0];if(!file)throw Error('Selecciona una imagen para el logo.');
 if(file.size>2*1024*1024)throw Error('El logo debe pesar hasta 2 MB.');
 const r=await fetch('/api/admin/logo',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':file.type||'application/octet-stream'},body:file});
 const result=await r.json();if(!r.ok)throw Error(result.error||'No se pudo guardar el logo.');
 $('logoFile').value='';refreshLogo();message('Logo guardado. También se actualizará al volver al panel de Windows.');
});
$('resetLogo').onclick=safely(async()=>{await api('admin/logo/reset',{});refreshLogo();message('Logo original restaurado.');});
$('passwordForm').onsubmit=async e=>{e.preventDefault();try{
 if($('newPassword').value!==$('repeatPassword').value)throw Error('Las contraseñas nuevas no coinciden.');
 await api('admin/password',{current:$('currentPassword').value,password:$('newPassword').value});
 $('passwordForm').reset();message('Contraseña actualizada. Las otras sesiones de administrador se cerraron.');
}catch(error){message(error.message);}};
$('saveIcon').onclick=safely(async()=>{
 const file=$('iconFile').files[0];if(!file)throw Error('Selecciona un archivo para el icono.');
 if(file.size>2*1024*1024)throw Error('El icono debe pesar hasta 2 MB.');
 const r=await fetch('/api/admin/icon',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':file.type||'application/octet-stream'},body:file});
 const result=await r.json();if(!r.ok)throw Error(result.error||'No se pudo guardar el icono.');
 $('iconFile').value='';message('Icono guardado. Vuelve al panel de Windows para aplicarlo a la ventana, bandeja y accesos directos.');
});
$('resetIcon').onclick=safely(async()=>{await api('admin/icon/reset',{});message('Icono original restaurado. Vuelve al panel de Windows para aplicarlo.');});

organizeSections();setupBranches();

$('saveServiceUrl').onclick=safely(async()=>{await api('admin/service-url',{url:$('serviceUrl').value});message('Direcciones guardadas. Los códigos nuevos incluyen LAN, ZeroTier y Radmin; los clientes actualizados reciben la lista al conectarse y utilizan la dirección disponible.');});
$('detectServiceUrls').onclick=safely(async()=>{const data=await api('admin/network-addresses');$('serviceUrl').value=data.urls.join('\n');message('Direcciones detectadas en el servidor. Revisa la lista y pulsa Guardar direcciones LAN / VPN.');});

$('sendInventory').onclick=safely(async()=>{const data=await api('admin/ti/audits');let sent=0,failed=[];for(const d of data.devices.filter(d=>d.enabled)){try{await api('admin/inventory/request',{device:d.id});sent++;}catch(e){failed.push(d.name+': '+e.message);}}message('Inventario solicitado a '+sent+' equipos. Mantén sus agentes abiertos. Revisa y aprueba los periféricos en Inventario de TI → Auditorías y respaldo.'+(failed.length?' Errores: '+failed.join('; '):''));});
