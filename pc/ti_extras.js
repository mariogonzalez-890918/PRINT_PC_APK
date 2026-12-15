let labelsReady=false;
/* Audit sources stay read-only; the copied asset and QR resolve to current edits. */
let labelsBusy=false,selectionBusy=false;
function updateSelection(){
 const boxes=[...$('rows').querySelectorAll('input[data-asset-id]')],count=boxes.filter(c=>selected.has(c.dataset.assetId)).length;
 for(const box of boxes){box.checked=selected.has(box.dataset.assetId);box.disabled=labelsBusy||selectionBusy||!currentUser.can_edit_inventory;}
 $('selectPage').checked=boxes.length>0&&count===boxes.length;$('selectPage').indeterminate=count>0&&count<boxes.length;$('selectPage').disabled=!boxes.length||labelsBusy||selectionBusy;
 $('selectionCount').textContent=selected.size+' seleccionada(s)'+(selected.size&&selectedScope?' · '+selectedScope:'');
 $('clearSelection').disabled=!selected.size||labelsBusy||selectionBusy;$('selectFiltered').disabled=!total||labelsBusy||selectionBusy;$('selectInventory').disabled=labelsBusy||selectionBusy;$('labels').disabled=!selected.size||labelsBusy||selectionBusy;
 $('blankQr').disabled=labelsBusy||selectionBusy;$('printLabelBatch').disabled=labelsBusy||selectionBusy;$('reprintLabels').disabled=!labelsReady||labelsBusy||selectionBusy;
 $('deleteAssets').disabled=!currentUser.can_delete||!selected.size||labelsBusy||selectionBusy;
}
async function deleteSelectedAssets(){
 if(!currentUser.can_delete||!selected.size||labelsBusy||selectionBusy)return;
 const ids=[...selected.keys()],sample=[...selected.values()].slice(0,5).map(a=>a.sku).join('\n');
 if(!confirm('¿Eliminar '+ids.length+' activo(s) seleccionado(s)?\n'+sample+(ids.length>5?'\n…':'')+'\n\nLos equipos vinculados a Mantenimientos quedarán de baja y conservarán su historial. Los demás se eliminan con su historial y mantenimientos, como en la edición anterior. Sus QR quedarán suspendidos.'))return;
 selectionBusy=true;updateSelection();
 try{const result=await request('delete',{ids,confirm:true});page=1;await loadCatalogs();await refresh();notify(result.deleted+' activo(s) eliminado(s); '+(result.archived||0)+' equipo(s) vinculado(s) archivado(s) como baja, conservando su historial.');}
 finally{selectionBusy=false;updateSelection();}
}
function clearSelected(){selectionEpoch++;selected.clear();selectedScope='';updateSelection();}
async function selectAllAssets(allInventory){
 if(labelsBusy||selectionBusy)return;selectionBusy=true;updateSelection();
 try{
  if(!allInventory){const draft=Object.fromEntries([...new FormData($('filters'))].filter(([,v])=>v));if(JSON.stringify(draft)!==JSON.stringify(filters)){filters=draft;page=1;await refresh();}}
  const epoch=++selectionEpoch;notify('Buscando todas las unidades para la selección…');
  const data=await request('selection?'+new URLSearchParams(allInventory?{}:filters));if(epoch!==selectionEpoch)return;
  selected.clear();for(const item of data.items)selected.set(item.id,item);selectedScope=allInventory?'Todo el inventario':'Todas las del filtro';notify(data.total+' unidad(es) seleccionadas, incluidas las de otras páginas.');
 }finally{selectionBusy=false;updateSelection();}
}

function initQuickCatalog(){
 const dialog=$('quickCatalog'),form=$('quickForm');let kind='',brand='',busy=false;
 const normalized=s=>s.normalize('NFKC').trim().toLocaleLowerCase();
 function open(catalog){
  brand=field($('assetForm'),'brand_id').value;
  if(catalog==='models'&&!brand){notify('Primero selecciona o agrega una marca para asociar el modelo.',true);field($('assetForm'),'brand_id').focus();return;}
  kind=catalog;form.reset();$('quickNotice').hidden=true;$('quickNotice').textContent='';$('quickTitle').textContent=kind==='brands'?'Agregar marca':'Agregar modelo';$('quickSpecs').hidden=kind!=='models';field(form,'specifications').disabled=kind!=='models';$('quickContext').textContent=kind==='models'?'Marca seleccionada: '+field($('assetForm'),'brand_id').selectedOptions[0].textContent:'La marca quedará disponible en este mismo formulario.';dialog.showModal();field(form,'name').focus();
 }
 $('quickBrand').onclick=()=>open('brands');$('quickModel').onclick=()=>open('models');$('quickCancel').onclick=()=>dialog.close();dialog.addEventListener('cancel',e=>{if(busy)e.preventDefault();});
 form.onsubmit=run(async()=>{
  busy=true;$('quickCancel').disabled=true;
  try{
   const body=Object.fromEntries(new FormData(form));body.catalog=kind;if(kind==='models')body.brand_id=brand;
   const existing=catalogs[kind].find(item=>normalized(item.name)===normalized(body.name)&&(kind==='brands'||String(item.brand_id)===brand));
   const result=existing?existing:await request('catalog',body);
   await loadCatalogs();const asset=$('assetForm');
   if(kind==='brands'){field(asset,'brand_id').value=String(result.id);models();}
   else{field(asset,'brand_id').value=brand;models();field(asset,'model_id').value=String(result.id);const model=catalogs.models.find(m=>m.id===result.id);if(model?.specifications&&!field(asset,'specifications').value)field(asset,'specifications').value=model.specifications;}
   dialog.close();notify(existing?'El registro ya existía y quedó seleccionado.':'Registro agregado y seleccionado. Tu captura se conserva.');field(asset,kind==='brands'?'brand_id':'model_id').focus();
  }finally{busy=false;$('quickCancel').disabled=false;}
 });
}
async function legacy(path,body){const r=await fetch('/api/admin/'+path,{method:body===undefined?'GET':'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});const data=await r.json();if(!r.ok){if(r.status===403&&!data.authenticated){$('auth').hidden=false;$('workspace').hidden=true;}throw Error(data.error||'No se pudo consultar el servidor.');}return data;}
async function legacyDownload(path,name){const r=await fetch('/api/admin/'+path,{headers:{Authorization:'Bearer '+token}});if(!r.ok)throw Error('No se pudo descargar el archivo.');const url=URL.createObjectURL(await r.blob()),a=node('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);}
async function refreshAudits(){const data=await request('audits');$('inventoryRows').replaceChildren();for(const d of data.devices){const r=node('tr'),s=d.inventory?.summary||{},v=k=>s[k]||'No disponible';for(const value of [d.name,d.branch||'Sin sucursal',d.area||'—',d.responsible||'Sin asignar',d.inventory?.platform||d.role,[s.os,s.manufacturer,s.model].filter(Boolean).join(' · '),[s.cpu,s.ram_bytes?((Number(s.ram_bytes)/1073741824).toFixed(1)+' GB RAM'):''].filter(Boolean).join(' · '),'Serie: '+v('serial_number')+' · Service Tag: '+v('service_tag'),'Disco: '+v('disk_types')+' · RAM: '+v('ram_types'),'Antivirus: '+v('antivirus')+' · Office: '+v('office_type')+' '+v('office_version'),d.pending?'Auditoría solicitada':d.received?new Date(d.received*1000).toLocaleString('es-MX'):'Sin auditoría'])r.append(node('td',String(value)));const actions=node('td');if(d.asset_id){const edit=node('button',currentUser.can_edit_inventory?'Ver / editar en inventario':'Ver inventario','secondary');edit.onclick=run(()=>openDetail(d.asset_id));actions.append(edit);}if(d.copy_error)actions.append(node('p',d.copy_error));const audit=node('button','Solicitar auditoría','secondary');audit.disabled=!d.enabled;audit.hidden=!currentUser.can_edit_inventory;audit.onclick=run(async()=>{await legacy('inventory/request',{device:d.id});await refreshAudits();notify('Auditoría solicitada. Su reporte se copiará al inventario cuando llegue.');});actions.append(audit);if(d.inventory){const details=node('details'),pre=node('pre',JSON.stringify(d.inventory,null,2));pre.style.whiteSpace='pre-wrap';details.append(node('summary','Reporte original'),pre);actions.append(details);}r.append(actions);$('inventoryRows').append(r);}if(!data.devices.length){const r=node('tr'),cell=node('td','No hay equipos registrados. Las auditorías recibidas crearán copias editables aquí.');cell.colSpan=12;r.append(cell);$('inventoryRows').append(r);}}
function qrSvg(matrix){const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg'),background=document.createElementNS(ns,'rect'),path=document.createElementNS(ns,'path');svg.setAttribute('viewBox','0 0 '+matrix.length+' '+matrix.length);svg.setAttribute('role','img');svg.setAttribute('aria-label','QR de ficha informativa');svg.setAttribute('shape-rendering','crispEdges');background.setAttribute('width','100%');background.setAttribute('height','100%');background.setAttribute('fill','white');let points='';for(let y=0;y<matrix.length;y++)for(let x=0;x<matrix.length;x++)if(matrix[y][x])points+='M'+x+' '+y+'h1v1h-1z';path.setAttribute('d',points);path.setAttribute('fill','black');svg.append(background,path);return svg;}
function prepareLabelSheet(forceSquare=false){
 const preset=forceSquare?'qr35':$('labelSize').value,qrOnly=preset==='qr35',compact=preset!=='standard',roll=$('labelLayout').value==='roll';
 const width=qrOnly?35:preset==='compact'?25:compact?30:50,height=qrOnly?35:preset==='compact'?15:compact?20:25,qrSize=qrOnly?29:preset==='compact'?13:compact?18:21,dpi=Number($('labelDpi').value);
 let style=$('labelPrintStyle');if(!style){style=node('style');style.id='labelPrintStyle';document.head.append(style);}
 style.textContent='@media print{@page{size:'+(roll?width+'mm '+height+'mm':'A4')+';margin:'+(roll?'0':'8mm')+'}#labelSheet{display:'+(roll?'block':'grid')+'!important;grid-template-columns:repeat('+(qrOnly?5:compact?6:3)+','+width+'mm);gap:'+(roll?'0':'4mm')+';padding:0!important}.asset-label{box-sizing:border-box;width:'+width+'mm;height:'+height+'mm;min-height:0;margin:0;padding:'+(qrOnly?'.8mm':'.75mm')+';border:0;display:flex;gap:'+(qrOnly?'0':'1mm')+';overflow:hidden;align-items:center;'+(qrOnly?'justify-content:center;flex-direction:column;':'')+(roll?'break-after:page;page-break-after:always;':'')+'}.asset-label:last-child{break-after:auto;page-break-after:auto}.asset-label .qr-frame{border:.2mm solid #000;display:inline-flex;flex:none;line-height:0;background:#fff}.asset-label svg{width:'+qrSize+'mm;height:'+qrSize+'mm;flex:none}.asset-label .label-text{font-size:'+(compact?'4.5':'6.5')+'pt;line-height:1.15;min-width:0;overflow-wrap:anywhere}.asset-label .patrimonial{font:700 8pt Arial,sans-serif;line-height:3.4mm;height:3.4mm;max-width:33mm;white-space:nowrap;overflow:hidden;color:#000}.asset-label strong{font-size:inherit}.asset-label small{font-size:inherit;margin:.5mm 0}.asset-label p{margin:.5mm 0}}';
 $('labelSheet').replaceChildren();return {qrOnly,compact,qrSize,dpi};
}
function appendLabels(items,options){
 const {qrOnly,compact,qrSize,dpi}=options;
 if(items.some(a=>qrSize*dpi/25.4/a.matrix.length<3))throw Error('Esta dirección produce un QR demasiado denso. Usa 300 dpi o una dirección más corta.');
 for(const a of items){const label=node('article',undefined,'asset-label');const frame=node('div',undefined,'qr-frame');frame.append(qrSvg(a.matrix));label.append(frame);if(qrOnly&&a.patrimonial_id)label.append(node('div',a.patrimonial_id,'patrimonial'));if(!qrOnly){const text=node('div',undefined,'label-text'),description=Array.from(a.description||'Sin descripción'),limit=compact?28:60;text.append(node('strong',description.slice(0,limit).join('')+(description.length>limit?'…':'')),node('small',a.branch||'Sin sucursal'));if(!compact)text.append(node('small',a.equipment_type),node('small',a.patrimonial_id||'Sin ID patrimonial'),node('small',new Date(a.updated_at).toLocaleDateString('es-MX')));label.append(text);}$('labelSheet').append(label);}
}
async function printQrLabels(){
 if(!selected.size)throw Error('Selecciona al menos una unidad para generar sus etiquetas QR.');if(labelsBusy)return;
 const ids=[...selected.keys()],epoch=selectionEpoch;labelsReady=false;labelsBusy=true;updateSelection();
 try{const options=prepareLabelSheet();for(let offset=0;offset<ids.length;offset+=50){const data=await request('labels',{ids:ids.slice(offset,offset+50),base_url:$('qrBase').value});if(epoch!==selectionEpoch)throw Error('La selección cambió durante la preparación. Vuelve a generar las etiquetas.');appendLabels(data.labels,options);notify('Preparando etiquetas QR: '+Math.min(offset+50,ids.length)+' de '+ids.length+'…');}notify('');labelsReady=true;window.print();}
 finally{labelsBusy=false;updateSelection();}
}
async function printBlankQrLabels(){
 if(labelsBusy||selectionBusy)return;labelsReady=false;labelsBusy=true;updateSelection();
 try{const data=await request('qr-blank',{count:$('blankQrCount').value,base_url:$('qrBase').value});appendLabels(data.labels,prepareLabelSheet(true));labelsReady=true;window.print();}
 finally{labelsBusy=false;updateSelection();}
}

async function initExtras(){initQuickCatalog();initBackupRestore();if(currentUser.can_edit_inventory){$('sendInventory').onclick=run(sendInventoryRequests);$('reviewPeripherals').onclick=run(reviewPeripherals);}$('deleteAssets').onclick=run(deleteSelectedAssets);if(!currentUser.can_edit_inventory){$('refreshInventory').onclick=run(refresh);$('exportInventory').onclick=run(()=>legacyDownload('inventory.xlsx','PRINTER-TAB-Auditorias.xlsx'));return;}const settings=await request('qr-settings');$('qrBase').value=settings.base_url||(!/^(localhost|127\.)/.test(location.hostname)?location.origin:'');$('qrLegacyBase').value=settings.base_url||$('qrLan').value;$('qrLegacyBase').parentElement.hidden=!settings.legacy_count;$('qrNetworkEnabled').checked=Boolean(settings.network?.enabled);$('qrNetworkExisting').checked=settings.network?.include_existing!==false;$('qrNetworkExisting').disabled=!currentUser.can_delete;for(const [i,id] of ['qrLan','qrRadmin','qrZero'].entries())if(settings.network?.routes?.[i])$(id).value=settings.network.routes[i];for(const id of ['qrLegacyBase','qrLan','qrRadmin','qrZero'])$(id).readOnly=!currentUser.can_delete;$('qrNetworkEnabled').disabled=!currentUser.can_delete;for(const url of settings.addresses){const option=node('option');option.value=url;$('qrAddresses').append(option);}$('saveQrBase').hidden=!currentUser.can_delete;$('qrBase').readOnly=!currentUser.can_delete;$('saveQrBase').onclick=run(async()=>{await request('qr-settings',{base_url:$('qrBase').value,legacy_base_url:$('qrLegacyBase').value,network:{enabled:$('qrNetworkEnabled').checked,include_existing:$('qrNetworkExisting').checked,routes:[$('qrLan').value,$('qrRadmin').value,$('qrZero').value]}});notify('Rutas guardadas. Se conservan los enlaces impresos, asignaciones y estados. Si aplicaste a existentes, también usarán las rutas al cargar su ficha. La redirección requiere que la ficha inicial pueda abrirse.');});$('labels').onclick=run(printQrLabels);$('blankQr').onclick=run(printBlankQrLabels);$('printLabelBatch').onclick=run(printLabelBatch);$('reprintLabels').onclick=()=>{if(labelsReady&&!labelsBusy)window.print();};$('selectFiltered').onclick=run(()=>selectAllAssets(false));$('selectInventory').onclick=run(()=>selectAllAssets(true));$('clearSelection').onclick=()=>clearSelected();$('selectPage').onchange=()=>{selectionEpoch++;selectedScope='Selección manual';for(const item of visibleItems){if($('selectPage').checked)selected.set(item.id,item);else selected.delete(item.id);}updateSelection();};$('refreshInventory').onclick=run(async()=>{await request('sync-audits',{});await loadCatalogs();await refresh();notify('Copias y auditorías actualizadas.');});$('exportInventory').onclick=run(()=>legacyDownload('inventory.xlsx','PRINTER-TAB-Auditorias.xlsx'));$('exportBackup').onclick=run(()=>legacyDownload('backup.zip','PRINTER-TAB-Respaldo-'+new Date().toISOString().slice(0,10)+'.zip'));}

function initImport(){
 if(!currentUser.can_edit_inventory)return;$('openImport').onclick=()=>tab('import');let bytes=null,hash='',busy=false;
 $('downloadTemplate').onclick=run(()=>legacyDownload('ti/import-template.xlsx','PRINTER-TAB-Plantilla-Inventario.xlsx'));
 $('importFile').onchange=()=>{bytes=null;hash='';$('commitImport').disabled=true;$('importResult').replaceChildren();};
 async function send(commit){
  if(busy)return;if(!commit){const file=$('importFile').files[0];if(!file)throw Error('Selecciona un archivo Excel.');if(file.size>5*1024*1024)throw Error('Usa un archivo de hasta 5 MB.');bytes=await file.arrayBuffer();}
  if(!bytes)throw Error('Primero valida el archivo.');busy=true;$('previewImport').disabled=true;$('commitImport').disabled=true;$('importFile').disabled=true;
  try{const response=await fetch('/api/admin/ti/'+(commit?'import-commit':'import-preview'),{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','X-Import-SHA256':hash},body:bytes});const data=await response.json();if(!response.ok)throw Error(data.error||'No se pudo validar.');$('importResult').replaceChildren(node('p',data.imported?data.imported+(data.mode==='update'?' equipos actualizados.':' unidades importadas.'):data.count+' filas revisadas. '+(data.mode==='update'?data.updated+' por actualizar; '+data.unchanged+' sin cambios. ':'')+(data.valid?'Archivo válido; puedes confirmar.':'Corrige los errores antes de importar.')));for(const error of data.errors||[])$('importResult').append(node('p','Fila '+error.row+': '+error.error));if(data.new_catalogs?.length){const d=fold('Catálogos nuevos · '+data.new_catalogs.length);for(const item of data.new_catalogs)d.body.append(node('p',item));$('importResult').append(d.d);}hash=data.sha256;if(data.imported){bytes=null;hash='';$('importFile').value='';await loadCatalogs();await refresh();}else $('commitImport').disabled=!data.valid;
  }finally{busy=false;$('previewImport').disabled=false;$('importFile').disabled=false;}
 }
 $('previewImport').onclick=run(()=>send(false));$('commitImport').onclick=run(()=>send(true));
}

async function sendInventoryRequests(){
 const data=await request('audits'),devices=data.devices.filter(d=>d.enabled);
 if(!devices.length)throw Error('No hay equipos activos registrados.');
 let sent=0,failed=[];for(const d of devices){try{await legacy('inventory/request',{device:d.id});sent++;}catch(e){failed.push(d.name+': '+e.message);}}
 await refreshAudits();notify('Inventario solicitado a '+sent+' equipos. Deben estar conectados con su agente o APK abierto. Los periféricos nuevos quedan pendientes de aprobación.'+(failed.length?' Errores: '+failed.join('; '):''));
}
async function reviewPeripherals(){
 const data=await request('peripheral-preview'),box=$('peripheralReview');box.replaceChildren(node('h3','Vista previa de periféricos'));
 box.append(node('p','Aprueba únicamente lo que deseas incorporar. Registrados, ignorados y bloqueados no se agregan de nuevo. Los datos sin serie requieren revisión física.'));
 const selected=new Map(),all=node('button','Seleccionar pendientes','secondary'),approve=node('button','Aprobar seleccionados'),ignore=node('button','No incorporar seleccionados','secondary');box.append(all,approve,ignore);
 const checks=[];for(const r of data.items){const row=node('label'),check=node('input');check.type='checkbox';check.disabled=r.decision!=='pending';check.onchange=()=>check.checked?selected.set(r.source,{source:r.source,fingerprint:r.fingerprint}):selected.delete(r.source);checks.push(check);row.append(check,node('span',r.pc+' · '+r.item.kind+' · '+r.item.name+' · '+(r.item.serial_number||'Sin serie')+' · '+({pending:'Por aprobar',registered:'Ya registrado: '+r.sku,approved:'Aprobado',ignored:'No incorporar',blocked:'Bloqueado por eliminación'}[r.decision]||r.decision)));box.append(row);}
 all.onclick=()=>{for(const c of checks)if(!c.disabled){c.checked=true;c.onchange();}};
 async function decide(decision){if(!selected.size)throw Error('Selecciona periféricos pendientes.');await request('peripheral-approve',{decision,items:[...selected.values()]});await reviewPeripherals();await refresh();notify(decision==='approved'?'Periféricos aprobados e incorporados al inventario.':'Periféricos omitidos; no se incorporarán en los siguientes reportes.');}
 approve.onclick=run(()=>decide('approved'));ignore.onclick=run(()=>decide('ignored'));if(!data.items.length)box.append(node('p','Sin periféricos recibidos. Envía una solicitud de inventario y espera el reporte del agente.'));
}

function assetStatusControls(a,body){
 if(!currentUser.can_edit_inventory)return;const box=node('div',undefined,'actions');
 if(a.state!=='Baja')for(const value of ['Activo','Inactivo']){const b=node('button','Marcar '+value,'secondary');b.disabled=a.state===value||(value==='Activo'&&!currentUser.can_activate);b.onclick=run(async()=>{await request('asset-status',{id:a.id,version:a.version,state:value});await openDetail(a.id);await refresh();notify('Estado del equipo actualizado.');});box.append(b);}
 if(currentUser.can_activate){const free=node('button','Liberar QR para otra asignación','secondary');free.onclick=run(async()=>{if(!confirm('¿Desvincular los QR de este equipo? Quedarán suspendidos y libres para otra asignación autorizada. El equipo se conserva.'))return;const r=await request('qr-release',{id:a.id,version:a.version});await openDetail(a.id);notify(r.released+' QR liberado(s). Reimprime el ID patrimonial cuando los asignes a otro activo.');});box.append(free);}
 if(currentUser.can_delete){const del=node('button','Eliminar equipo y liberar QR','danger');del.onclick=run(async()=>{if(!confirm('¿Quitar este equipo? Si está vinculado a Mantenimientos se archivará como baja sin borrar su historial. Sus QR quedarán suspendidos.'))return;await request('delete',{ids:[a.id],confirm:true});$('detail').close();await refresh();notify('Operación registrada. Los equipos vinculados se conservan como baja, con su historial.');});box.append(del);}body.append(box);
}

async function printLabelBatch(){
 if(labelsBusy||selectionBusy)return;
 const total=Number($('labelBatchTotal').value);
 if(!Number.isInteger(total)||total<1||total>500)throw Error('El lote debe tener de 1 a 500 etiquetas.');
 if(selected.size>total)throw Error('Hay más equipos seleccionados que etiquetas solicitadas.');
 const epoch=selectionEpoch;labelsReady=false;labelsBusy=true;updateSelection();
 try{notify('Preparando lote de '+total+' etiquetas…');const data=await request('label-batch',{ids:[...selected.keys()],total,base_url:$('qrBase').value});if(epoch!==selectionEpoch)throw Error('La selección cambió. Vuelve a preparar el lote.');appendLabels(data.labels,prepareLabelSheet(true));labelsReady=true;notify('Lote: '+data.assigned_count+' equipos seleccionados + '+data.pending_count+' QR por activar. Reimprimir conserva estos mismos códigos mientras esta página esté abierta.');window.print();}
 finally{labelsBusy=false;updateSelection();}
}

function initBackupRestore(){
 if(!currentUser.can_backup)return;let bytes=null,hash='';
 $('restoreBackupFile').onchange=()=>{bytes=null;hash='';$('restoreBackup').disabled=true;$('backupPreview').replaceChildren();};
 $('backupBeforeRestore').onclick=run(()=>legacyDownload('backup-before-restore.zip','PRINTER-TAB-Antes-De-Restaurar.zip'));
 async function send(commit){
  if(!commit){const file=$('restoreBackupFile').files[0];if(!file||file.size>128*1024*1024)throw Error('Selecciona un respaldo .zip de hasta 128 MB.');bytes=await file.arrayBuffer();}
  if(!bytes||commit&&(!hash||$('restoreConfirmation').value!=='RESTAURAR'))throw Error('Valida el respaldo y escribe RESTAURAR para confirmar.');
  if(commit&&!confirm('¿Restaurar este respaldo? Se reemplazará el inventario y se cerrarán las sesiones. Se guardará una copia previa.'))return;
  $('previewBackup').disabled=true;$('restoreBackup').disabled=true;$('restoreBackupFile').disabled=true;
  try{const r=await fetch('/api/admin/backup-'+(commit?'restore':'preview'),{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/zip','X-Backup-SHA256':hash,'X-Backup-Confirmation':$('restoreConfirmation').value},body:bytes});const data=await r.json();if(!r.ok)throw Error(data.error||'No se pudo restaurar.');$('backupPreview').replaceChildren(node('p',data.message));if(commit){sessionStorage.removeItem('jadPrintAdmin');$('workspace').hidden=true;$('auth').hidden=false;notify(data.message);return;}hash=data.sha256;$('backupPreview').append(node('p','Cuenta: '+data.account+' · Activos: '+data.counts.assets+' · Equipos: '+data.counts.devices+' · Auditorías: '+data.counts.inventories));}
  finally{$('previewBackup').disabled=false;$('restoreBackupFile').disabled=false;$('restoreBackup').disabled=!hash;}
 }
 $('previewBackup').onclick=run(()=>send(false));$('restoreBackup').onclick=run(()=>send(true));
}
