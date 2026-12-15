import {equipmentConditions,inventoryColumns} from '../shared/inventory-layout.js';
import {exampleCsv,normalizeCell,parseAssetCsv,parseAssetRows} from './asset-layout.js';
import {db,fail,sha} from './core.js';
import type {Prisma} from '@prisma/client';
export {exampleCsv};
const same=(a:unknown,b:unknown)=>normalizeCell(a)===normalizeCell(b);
async function plan(tx:Prisma.TransactionClient,records:ReturnType<typeof parseAssetCsv>,roleId:string){
 const [branches,assets]=await Promise.all([
  tx.branch.findMany({where:{active:true},select:{id:true,name:true}}),
  tx.asset.findMany({select:{id:true,branchId:true,name:true,details:true,active:true}})
 ]);
 const inserts:Prisma.AssetCreateManyInput[]=[];
 const enrichments:{id:string;details:Prisma.InputJsonObject}[]=[];
 const modifications:{id:string; action:'ACTUALIZADO'|'BAJA'; data:Prisma.AssetUpdateManyMutationInput & {branchId?:string}}[]=[];
 const seen=new Set<string>(),extended=records.some(row=>row.cells.length===inventoryColumns.length);
 const rows=records.map(({line,cells,details:tiDetails,autoMatch})=>{
  let [sucursal='',area='',name='',equipmentType='',brand='',model='',serial='',responsible='',location='',rawCondition='',rawAction='',id='',reason='']=cells;
  const base={line,sucursal,area,name,serial};
  const error=(message:string)=>({...base,status:'ERROR',message});
  if(autoMatch){
   const matches=assets.filter(a=>{const d=(a.details||{}) as Record<string,string>;return !!(tiDetails?.sku&&same(d.sku,tiDetails.sku)||tiDetails?.patrimonialId&&same(d.patrimonialId,tiDetails.patrimonialId)||serial&&same(d.serial,serial)&&branches.some(b=>b.id===a.branchId&&same(b.name,sucursal)));});
   if(!matches.length)matches.push(...assets.filter(a=>{
    const d=(a.details||{}) as Record<string,string>;
    return !(serial&&d.serial)&&same(a.name,name)&&branches.some(b=>b.id===a.branchId&&same(b.name,sucursal))&&(!d.area||same(d.area,area))&&same(d.location,location)&&(!d.brand||!brand||same(d.brand,brand))&&(!d.model||!model||same(d.model,model));
   }));
   if(matches.length>1)return error('SKU, ID patrimonial o serie coinciden con varios equipos. Revisa las identidades.');
   if(matches.length){id=matches[0].id;rawAction='Actualizar';}
  }
  const action=normalizeCell(rawAction);
  const condition=equipmentConditions.find(c=>same(c,rawCondition))||'';
  if(cells.length!==(extended?inventoryColumns.length:9))return error('Conserva todas las columnas del layout, aunque algunas estén vacías.');
  if(extended&&!action)return {...base,status:'OMITIDO',message:'Sin acción; no se modificará.'};
  if(extended&&!['agregar','actualizar','baja'].includes(action))return error('Acción inválida. Usa Agregar, Actualizar o Baja.');
  if(['actualizar','baja'].includes(action)&&roleId!=='ADMIN')return error('Solo el administrador puede actualizar o dar de baja desde el inventario.');
  const target=id?assets.find(a=>a.id===id):undefined;
  if(['actualizar','baja'].includes(action)){
   if(!target)return error('No se encontró el ID del equipo. Descarga de nuevo el inventario y conserva su ID.');
   if(seen.has(id))return error('El mismo ID tiene más de una acción en el archivo.');
   seen.add(id);
  }
  if(rawCondition&&!condition)return error('Condición inválida. Usa Nuevo, Posible upgrade u Obsoleto.');
  if(action==='baja'&&target){
   if(!target.active)return {...base,status:'EXISTENTE',message:'El equipo ya está dado de baja.'};
   if(reason.length<3||reason.length>500)return error('Indica un motivo de baja de 3 a 500 caracteres.');
   const details={...((target.details||{}) as Record<string,string>),retiredReason:reason,retiredAt:new Date().toISOString(),...(condition?{condition}:{})};
   modifications.push({id,action:'BAJA',data:{active:false,details}});target.active=false;
   return {...base,status:'BAJA',message:'Se dará de baja, conservando su historial.'};
  }
  if(action==='agregar'&&id)return error('Un equipo nuevo no debe traer ID. Deja esa celda vacía.');
  if(tiDetails&&Object.values(tiDetails).some(v=>v.length>1000))return error('Cada dato técnico admite hasta 1,000 caracteres.');
  if(tiDetails&&assets.some(a=>a.id!==id&&['sku','patrimonialId'].some(k=>tiDetails[k]&&same((a.details as Record<string,string>)?.[k],tiDetails[k]))))return error('El SKU o ID patrimonial ya pertenece a otro equipo.');
  if(tiDetails&&/^(baja|retirado|inactivo)$/i.test(tiDetails.operatingState)&&action!=='baja'&&(!target||target.active))return error('Para dar de baja usa el inventario descargado, Acción Baja y un motivo.');
  if(!sucursal||!area||name.length<2)return error('Indica sucursal, área y nombre del equipo (mínimo dos caracteres).');
  if(name.length>100||cells.slice(0,9).some(c=>c.length>200))return error('Máximo 100 caracteres para el nombre y 200 para cada otro campo.');
  if(/^EJEMPLO-00[123]$/i.test(serial))return error('Esta fila es de ejemplo. Sustitúyela por tus datos o elimínala.');
  const matches=branches.filter(b=>same(b.name,sucursal));
  if(matches.length!==1)return error('Sucursal desconocida o inactiva. Usa el nombre que aparece en Equipos.');
  const branchId=matches[0].id;
  const {branch:unusedBranch,equipmentName:unusedName,retiredAt:unusedRetired,...technical}=tiDetails||{};
  const values={...technical,area,equipmentType,brand,model,serial,responsible,location,...(condition?{condition}:{})};
  if(action==='actualizar'&&target){
   if(serial&&assets.some(a=>a.id!==id&&a.branchId===branchId&&same((a.details as Record<string,string>||{}).serial,serial)))return error('La serie ya pertenece a otro equipo en esa sucursal.');
   const details={...((target.details||{}) as Record<string,string>),...values,condition:autoMatch?((target.details as Record<string,string>)?.condition||''):condition};
   modifications.push({id,action:'ACTUALIZADO',data:{branchId,name,details}});Object.assign(target,{branchId,name,details});
   return {...base,status:'ACTUALIZADO',message:'Se actualizará la ficha; sus hojas anteriores se conservan.'};
  }
  const conflict=assets.filter(a=>{
   if(a.branchId!==branchId)return false;
   const d=(a.details||{}) as Record<string,string>;
   if(serial&&d.serial)return same(d.serial,serial);
   return same(a.name,name)&&(!d.area||same(d.area,area))&&same(d.location,location)&&
    (!d.brand||!brand||same(d.brand,brand))&&(!d.model||!model||same(d.model,model));
  });
  if(conflict.length>1)return error('Coincide con varios equipos. Revísalos en el catálogo o completa la serie.');
  if(conflict.length){
   const asset=conflict[0],prior=(asset.details||{}) as Record<string,string>;
   if(asset.active&&!normalizeCell(prior.area)){
    const details={...prior,area};enrichments.push({id:asset.id,details});asset.details=details;
    return {...base,status:'AREA',message:'Ya existe; se agregará el área que falta.'};
   }
   return {...base,status:'EXISTENTE',message:asset.active?'Ya existe; se conserva su ficha.':'Ya existe y está dado de baja; no se reactiva.'};
  }
  const details=values;
  const identity=serial?['serie',serial]:['equipo',area,name,location,brand,model];
  const inventory='IMP-'+sha(JSON.stringify([branchId,...identity.map(normalizeCell)])).slice(0,48);
  inserts.push({branchId,name,inventory,details});assets.push({id:'',branchId,name,details,active:true});
  return {...base,status:'NUEVO',message:'Se registrará.'};
 });
 return {rows,inserts,enrichments,modifications,summary:{...(extended?{updated:modifications.filter(m=>m.action==='ACTUALIZADO').length,retired:modifications.filter(m=>m.action==='BAJA').length,ignored:rows.filter(r=>r.status==='OMITIDO').length}:{}),new:inserts.length,areas:enrichments.length,existing:rows.filter(r=>r.status==='EXISTENTE').length,errors:rows.filter(r=>r.status==='ERROR').length}};
}
export async function runAssetImport(source:string|string[][],commit:boolean,user:{id:string;roleId:string}){
 let records:ReturnType<typeof parseAssetCsv>;
 try{records=typeof source==='string'?parseAssetCsv(source):parseAssetRows(source);}catch(e){fail((e as Error).message);}
 const execute=async(tx:Prisma.TransactionClient)=>{
  const {rows,inserts,enrichments,modifications,summary}=await plan(tx,records,user.roleId);
  if(commit&&summary.errors)fail('No se guardó ningún equipo. Corrige las filas marcadas y vuelve a revisar.',400);
  if(commit&&(inserts.length||enrichments.length||modifications.length)){
   if(inserts.length)await tx.asset.createMany({data:inserts});
   for(const entry of enrichments)await tx.asset.update({where:{id:entry.id},data:{details:entry.details}});
   for(const entry of modifications){
    const applied=await tx.asset.updateMany({where:{id:entry.id,...(entry.action==='BAJA'?{active:true}:{})},data:entry.data});
    if(!applied.count)fail('El equipo cambió. Vuelve a revisar el inventario antes de aplicar.',409);
    await tx.auditLog.create({data:{actor:user.id,action:entry.action==='BAJA'?'ASSET_RETIRED':'ASSET_UPDATED',entity:entry.id,details:{source:'inventario-excel',...(entry.action==='BAJA'?{reason:(entry.data.details as Record<string,string>).retiredReason}:{})}}});
   }
   await tx.auditLog.create({data:{actor:user.id,action:'ASSETS_IMPORTED',entity:'assets',details:summary}});
  }
  return {rows,summary,saved:commit?inserts.length:0};
 };
 return commit?db.$transaction(execute,{timeout:20000}):execute(db);
}
