'use strict';
function maintenanceURL(params={}){const url=new URL(location.href);url.pathname='/servicios/';url.hash='';url.search=new URLSearchParams(params).toString();return url.href;}
function maintenanceLink(label,params){const a=node('a',label,'button secondary');a.href=maintenanceURL(params);a.target='_blank';a.rel='noopener';return a;}
async function renderServiceHistory(a,container){
 container.replaceChildren(node('p','Consultando hojas de servicio…'));
 try{
  const data=await request('service-history?id='+encodeURIComponent(a.id));container.replaceChildren();
  container.append(maintenanceLink('Crear hoja de mantenimiento',{printerAsset:a.id,printerServer:data.serverId||window.printerBridgeServerId||''}));
  if(!data.linked)container.append(node('p','Este activo necesita vincularse primero en Mantenimientos → Printer Tab. No se creará otra ficha automáticamente.'));
  for(const s of data.items||[]){const item=node('div',undefined,'history');item.append(node('strong',s.folio+' · '+s.date+' · '+s.status),node('p',s.type+' · '+s.technician),maintenanceLink('Ver hoja, PDF, evidencias y firmas',{service:s.id}));container.append(item);}
  if(data.linked&&!data.items.length)container.append(node('p','Activo vinculado; aún no tiene hojas de servicio.'));
 }catch(e){container.replaceChildren(node('p',e.message));}
}
function serviceBridgeDetail(a,container){const {d,body}=fold('Hojas de servicio · Mantenimientos');const b=node('button','Consultar hojas y crear mantenimiento','secondary');b.type='button';b.onclick=()=>void renderServiceHistory(a,body);body.append(b);container.append(d);}
async function initServiceBridge(){
 const bridge=await request('service-bridge');window.printerBridgeServerId=bridge.serverId;
 async function updateStatus(){const state=await request('services-status');$('serviceBridgeStatus').textContent=state.running?'Servicios iniciado dentro de PRINTER-TAB. Puerto 8090 sin uso por este módulo.':state.configured?state.error:'Pendiente: migra los datos anteriores desde la carpeta del servidor. No se crea una base vacía.';}
 await updateStatus();
 $('startServices').onclick=run(async()=>{await request('services-start',{});await updateStatus();notify('Servicios iniciando. Abre el módulo en unos segundos.');});
 let preview=null;
 $('servicesSource').oninput=()=>{preview=null;$('servicesMigrate').disabled=true;};
 $('servicesPreview').onclick=run(async()=>{preview=null;$('servicesMigrate').disabled=true;let data;try{data=await request('services-preview',{path:$('servicesSource').value});}catch(e){if(/clave/i.test(e.message))$('servicesKeyRecovery').open=true;throw e;}preview=data;$('servicesPreviewResult').textContent=JSON.stringify({carpeta:data.path,registros:data.counts,bytes:data.bytes},null,2);$('servicesMigrate').disabled=false;});
 $('servicesKeyMode').onchange=()=>{const backup=$('servicesKeyMode').value==='backup';$('servicesKeyBackupRow').hidden=!backup;$('servicesKeyPasswordRow').hidden=!backup;if(!backup)$('servicesKeyPassword').value='';};
 $('servicesRecoverKey').onclick=run(async()=>{const backup=$('servicesKeyMode').value==='backup';const payload={path:$('servicesSource').value,confirmation:$('servicesKeyConfirm').value,backup:backup?$('servicesKeyBackup').value:'',password:backup?$('servicesKeyPassword').value:''};try{const result=await request('services-recover-key',payload);$('servicesKeyPassword').value='';$('servicesKeyConfirm').value='';preview=null;$('servicesMigrate').disabled=true;notify(result.message+' Pulsa Validar y mostrar vista previa para continuar.');}finally{payload.password='';}});
 $('servicesMigrate').onclick=run(async()=>{if(!preview)throw Error('Valida primero los datos.');await request('services-migrate',{path:preview.path,fingerprint:preview.fingerprint,confirmation:$('servicesConfirm').value});preview=null;$('servicesMigrate').disabled=true;await updateStatus();notify('Copia verificada. Conserva el origen y deja cerrado el EXE anterior; ahora abre Servicios dentro de PRINTER-TAB.');});
 $('openServices').href=maintenanceURL({printerTabConfig:'1'});
 $('findServiceAsset').onclick=run(async()=>{const data=await request('assets?q='+encodeURIComponent($('serviceAssetQuery').value));const result=$('serviceAssets');result.replaceChildren();for(const a of data.items){const row=node('div',undefined,'history');row.append(node('strong',a.sku+' · '+(a.description||'Sin nombre')),node('p',(a.branch||'Sin sucursal')+' · '+(a.equipment_type||'')));const b=node('button','Ver mantenimientos','secondary'),history=node('div');b.onclick=()=>void renderServiceHistory(a,history);row.append(b,history);result.append(row);}if(!data.items.length)result.append(node('p','No hay equipos con esos datos.'));});
}
