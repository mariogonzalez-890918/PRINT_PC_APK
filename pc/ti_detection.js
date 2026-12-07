/* Only Administrador can lift automatic-inventory exclusions; API checks independently. */
async function initDetectionAuthorization(){
 if(!currentUser.can_delete)return;
 let busy=false;
 async function reload(){
  const data=await request('excluded?'+new URLSearchParams({q:$('excludedSearch').value}));$('excludedRows').replaceChildren();
  $('excludedStatus').textContent=data.has_more?'Se muestran 500 resultados. Refina la búsqueda por PC, nombre o SKU.':data.items.length+' detección(es) bloqueada(s).';
  for(const item of data.items){
   const row=node('tr');for(const value of [item.asset_name,item.pc_name,item.sku||'No disponible (edición anterior)',item.deleted_at,item.actor])row.append(node('td',value));
   const cell=node('td'),button=node('button','Autorizar nueva detección','secondary');
   button.onclick=run(async()=>{
    if(busy)return;
    if(!confirm('¿Autorizar nueva detección de '+item.asset_name+' en '+item.pc_name+'?\nSe podrá agregar nuevamente al inventario usando el último reporte disponible o una próxima auditoría. Se creará una ficha nueva; el historial y QR eliminados no se restauran.'))return;
    busy=true;button.disabled=true;
    try{const result=await request('authorize-detection',{device:item.device,confirm:true});await refresh();await reload();notify(result.asset_id?'Detección autorizada y activo agregado nuevamente al inventario.':result.copy_error||'Detección autorizada. Se agregará cuando llegue un reporte válido.');}
    finally{busy=false;button.disabled=false;}
   });cell.append(button);row.append(cell);$('excludedRows').append(row);
  }
 }
 $('searchExcluded').onclick=run(reload);$('excludedAssets').addEventListener('toggle',()=>{if($('excludedAssets').open)run(reload)();});
}
