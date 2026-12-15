export const matchKey=(v:unknown)=>String(v??'').trim().normalize('NFKD').replace(/\p{M}/gu,'').toLocaleLowerCase('es-MX').replace(/\s+/g,' ');
export function validSerial(v:unknown){const s=matchKey(v).replace(/[\s._/-]/g,'');return !!s&&!/^0+$/.test(s)&&!['na','none','unknown','nodisponible','noaplica','defaultstring','systemserialnumber','tobefilledbyoem'].includes(s);}
export type RemoteAsset={id:string;sku:string;patrimonial_id:string;serial_number?:string;branch?:string;description?:string;aliases?:string[];[key:string]:unknown};
export type LocalAsset={id:string;name:string;branchId:string;active:boolean;details:unknown;branch:{name:string}};
export function matchPrinterAssets(remote:RemoteAsset[],local:LocalAsset[],links:{remoteId:string;localId:string}[],overrides:Record<string,string>={}){
 const byId=new Map(local.map(a=>[a.id,a])),mapped=new Map(links.map(l=>[l.remoteId,l.localId])),bound=new Map(links.map(l=>[l.localId,l.remoteId]));
 const used=new Set<string>(),sourceKeys=new Map<string,string[]>();
 for(const a of remote)for(const k of ['sku','patrimonial_id','serial_number']){const value=k==='serial_number'?(validSerial(a[k])?matchKey(a[k])+':'+matchKey(a.branch):''):matchKey(a[k]);if(value){const key=k+':'+value;sourceKeys.set(key,[...(sourceKeys.get(key)||[]),a.id]);}}
 return remote.map(a=>{
  const base={remoteId:a.id,name:a.description||a.sku,sku:a.sku,branch:a.branch||'',localId:''};
  const conflict=(message:string)=>({...base,status:'CONFLICTO' as const,message});
  if(!matchKey(a.branch))return conflict('Falta sucursal en Printer Tab. Complétala en el activo original.');
  if(['sku','patrimonial_id','serial_number'].some(k=>{const value=k==='serial_number'?(validSerial(a[k])?matchKey(a[k])+':'+matchKey(a.branch):''):matchKey(a[k]);return !!value&&(sourceKeys.get(k+':'+value)||[]).length>1;}))return conflict('SKU, ID patrimonial o serie repetidos en el origen.');
  const stable=mapped.get(a.id),manual=overrides[a.id];
  if(stable&&manual&&stable!==manual)return conflict('Este activo ya tiene una vinculación estable; se conserva.');
  let candidate=stable||manual;
  if(!candidate){
   const skus=[a.sku,...(a.aliases||[])].map(matchKey).filter(Boolean);
   const matches=local.filter(l=>{const d=(l.details||{}) as Record<string,unknown>;return !!(matchKey(d.sku)&&skus.includes(matchKey(d.sku))||matchKey(a.patrimonial_id)&&matchKey(d.patrimonialId)===matchKey(a.patrimonial_id)||validSerial(a.serial_number)&&validSerial(d.serial)&&matchKey(d.serial)===matchKey(a.serial_number)&&matchKey(l.branch.name)===matchKey(a.branch));});
   if(matches.length>1)return conflict('Los identificadores apuntan a varios equipos. Selecciona el correcto para revisión.');
   candidate=matches[0]?.id;
   if(candidate){const d=(byId.get(candidate)!.details||{}) as Record<string,unknown>;if(matchKey(d.sku)&&!skus.includes(matchKey(d.sku))||matchKey(d.patrimonialId)&&matchKey(a.patrimonial_id)&&matchKey(d.patrimonialId)!==matchKey(a.patrimonial_id))return conflict('Los identificadores se contradicen. Revisa y selecciona explícitamente el equipo.');}
   else if(local.some(l=>matchKey(l.name)===matchKey(a.description)&&matchKey(l.branch.name)===matchKey(a.branch)))return conflict('Hay una ficha del mismo nombre sin coincidencia segura. Selecciónala explícitamente si es el mismo activo.');
  }
  if(candidate){
   if(!byId.has(candidate))return conflict('La ficha vinculada ya no existe. No se crea otra automáticamente.');
   if(bound.has(candidate)&&bound.get(candidate)!==a.id||used.has(candidate))return conflict('Otra unidad ya utiliza esta ficha. No se duplicará ni fusionará.');
   used.add(candidate);
   return {...base,localId:candidate,status:stable?'VINCULADO' as const:'COINCIDE' as const,message:stable?'Se conserva la vinculación y el historial.':'Se vinculará a la ficha existente; solo se completarán campos vacíos.'};
  }
  if(!matchKey(a.sku)&&!matchKey(a.patrimonial_id)&&!validSerial(a.serial_number))return conflict('El activo necesita SKU, ID patrimonial o serie válida.');
  return {...base,status:'NUEVO' as const,message:'Se creará una ficha vinculada al ID original de Printer Tab.'};
 });
}
