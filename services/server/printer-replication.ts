import {db,setting,saveSetting,decrypt,fail,sha} from './core.js';
import {configKey,prefix,linkKey,fields,source,printerRequest,type Config} from './printer-tab.js';
import {matchKey,validSerial,type RemoteAsset} from '../shared/printer-match.js';
import {reconcilePrinterFields} from '../shared/printer-reconcile.js';
const str=(v:unknown)=>v==null?'':String(v);
function normalizedFields(values:Record<string,string>){for(const k of ['ramGB','storageGB'])if(values[k]!==''&&Number.isFinite(Number(values[k])))values[k]=String(Number(values[k]));return values;}
export function remoteFields(a:RemoteAsset){return normalizedFields({...Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,str(a[v])])),name:str(a.description||a.sku),branch:str(a.branch),active:['baja','inactivo'].includes(matchKey(a.state))?'0':'1'});}
export function localFields(a:any){return normalizedFields({...Object.fromEntries(Object.keys(fields).map(k=>[k,str(a.details?.[k])])),name:a.name,branch:a.branch.name,active:a.active?'1':'0'});}
export async function registerLinks(){const c=await setting<Config|null>(configKey,null);if(!c)return;const links=await db.appSetting.findMany({where:{key:{startsWith:prefix+c.serverId+'.'}}});if(links.length)await printerRequest(decrypt(c.cipher),'links',{links:links.map(l=>({assetId:l.key.slice((prefix+c.serverId+'.').length),localId:(l.value as any).localId}))});}
let running=false;
type Resolution={remoteId:string;direction:'printer'|'services';conflictHash:string};
export async function replicate(resolution?:Resolution){
 if(running)fail('Ya hay una sincronización en curso. Intenta nuevamente.',409);running=true;
 try{
  const c=await setting<Config|null>(configKey,null);if(!c)return {configured:false};
  const secret=decrypt(c.cipher),snapshot=await source(secret);if(snapshot.serverId!==c.serverId)fail('La identidad de Printer Tab cambió. Se detuvo la sincronización.',409);
  await registerLinks();
  const links=await db.appSetting.findMany({where:{key:{startsWith:prefix+c.serverId+'.'}}});let changed=0,conflicts=0;
  if(resolution&&!links.some(l=>l.key===linkKey(c.serverId,resolution.remoteId)))fail('El activo no está vinculado.',404);
  for(const row of links){
   const id=row.key.slice((prefix+c.serverId+'.').length);if(resolution&&id!==resolution.remoteId)continue;
   const link=row.value as any,local=await db.asset.findUnique({where:{id:link.localId},include:{branch:true}}),remote=snapshot.assets.find(a=>a.id===id),deleted=snapshot.deletedAssets.some(a=>a.id===id);
   if(!local)continue; // Missing local records never create or delete a remote asset.
   if(deleted){await db.$transaction(async tx=>{await tx.asset.update({where:{id:local.id},data:{active:false,details:{...(local.details as Record<string,string>),operatingState:'Baja'}}});await tx.appSetting.update({where:{key:row.key},data:{value:{...link,state:'Baja',deleted:true,conflicts:[],baselineLocal:{...localFields(local),active:'0',operatingState:'Baja'}}}});if(!link.deleted)await tx.auditLog.create({data:{actor:'PRINTER-TAB',action:'PRINTER_TAB_ARCHIVED',entity:local.id,details:{remoteId:id}}});});changed+=local.active?1:0;continue;}
   if(!remote)continue; // An incomplete snapshot is not a deletion command.
   const rf=remoteFields(remote),lf=localFields(local),conflictHash=sha(JSON.stringify({rf,lf}));
   let reconciliation=reconcilePrinterFields(link.baselineRemote||rf,link.baselineLocal||lf,rf,lf);
   try{
    if(resolution){
     if(resolution.conflictHash!==link.conflictHash||resolution.conflictHash!==conflictHash)fail('El equipo cambió. Actualiza los conflictos antes de resolver.',409);
     const keys=new Set(reconciliation.conflicts.map(f=>f.field));
     if(link.conflicts?.some((f:any)=>f.field==='sync')&&resolution.direction==='printer')for(const k of Object.keys(reconciliation.toRemote))keys.add(k);
     for(const k of keys){
      if(resolution.direction==='printer'){reconciliation.toLocal[k]=rf[k];delete reconciliation.toRemote[k];}
      else{if(['sku','nextReview'].includes(k))fail('Ese campo se gestiona en Printer Tab; conserva su valor de origen.',409);reconciliation.toRemote[k]=lf[k];delete reconciliation.toLocal[k];}
     }
     reconciliation.conflicts=[];
    }
    if(reconciliation.conflicts.length){conflicts++;await saveSetting(row.key,{...link,conflicts:reconciliation.conflicts,conflictHash});continue;}
    let after=rf;
    if(Object.keys(reconciliation.toRemote).length){
     const updates=Object.fromEntries(Object.entries(reconciliation.toRemote).map(([k,v])=>[k==='name'?'description':k==='branch'?'branch':k==='active'?'active':fields[k],v]));
     const result=await printerRequest(secret,'update',{id,version:Number(remote.version),fields:updates});after=remoteFields(result.asset);
     for(const k of Object.keys(reconciliation.toRemote))reconciliation.toLocal[k]=after[k];
     for(const k of Object.keys(after))if(after[k]!==rf[k])reconciliation.toLocal[k]=after[k];
    }
    const updates=reconciliation.toLocal,desired={...lf,...updates};
    await db.$transaction(async tx=>{
     const current=await tx.asset.findUniqueOrThrow({where:{id:local.id},include:{branch:true}});
     if(JSON.stringify(localFields(current))!==JSON.stringify(lf))fail('El equipo cambió durante la sincronización. Se volverá a revisar.',409);
     let branchId=current.branchId;
     if(desired.branch!==lf.branch){
      const branches=await tx.branch.findMany(),matches=branches.filter(b=>matchKey(b.name)===matchKey(desired.branch));
      if(matches.length>1||!desired.branch.trim()||matches[0]&&!matches[0].active)fail('Revisa la sucursal antes de sincronizar.',409);
      branchId=matches[0]?.id||(await tx.branch.create({data:{name:desired.branch}})).id;
     }
     const details={...(current.details as Record<string,unknown>)};for(const k of Object.keys(fields))if(k in updates)details[k]=updates[k];
     const changes=Object.keys(updates).filter(k=>desired[k]!==lf[k]);
     if(changes.length){
      if(changes.some(k=>['sku','patrimonialId','serial','branch'].includes(k))){
       const others=await tx.asset.findMany({where:{id:{not:local.id}},select:{branchId:true,details:true}});
       if(others.some(a=>{const d=(a.details||{}) as Record<string,string>;return !!(matchKey(desired.sku)&&matchKey(d.sku)===matchKey(desired.sku)||matchKey(desired.patrimonialId)&&matchKey(d.patrimonialId)===matchKey(desired.patrimonialId)||a.branchId===branchId&&validSerial(desired.serial)&&validSerial(d.serial)&&matchKey(d.serial)===matchKey(desired.serial));}))fail('El identificador coincide con otra ficha. Revisa la coincidencia antes de sincronizar.',409);
      }
      await tx.asset.update({where:{id:local.id},data:{name:desired.name,branchId,active:desired.active==='1',details:details as any}});
     }
     if(changes.length||Object.keys(reconciliation.toRemote).length)await tx.auditLog.create({data:{actor:'PRINTER-TAB',action:'PRINTER_TAB_REPLICATED',entity:local.id,details:{fields:[...new Set([...changes,...Object.keys(reconciliation.toRemote)])]}}});
     await tx.appSetting.update({where:{key:row.key},data:{value:{...link,sku:after.sku,state:after.operatingState,baselineRemote:after,baselineLocal:desired,conflicts:[],conflictHash:''}}});
     if(changes.length||Object.keys(reconciliation.toRemote).length)changed++;
    },{timeout:15000});
   }catch(e:any){
    if(resolution)throw e;
    conflicts++;await saveSetting(row.key,{...link,conflicts:[{field:'sync',printer:'',services:String(e.message||'No se pudo sincronizar.').slice(0,400)}],conflictHash});
   }
  }
  const status={at:new Date().toISOString(),changed,conflicts,ok:true};await saveSetting('printer-tab.status',status);return status;
 }finally{running=false;}
}
export async function printerTabTick(){if(!await setting(configKey,null))return;try{await replicate();}catch{await saveSetting('printer-tab.status',{at:new Date().toISOString(),ok:false,message:'No fue posible sincronizar. Revisa que Printer Tab esté abierto en 8765 y la clave de integración.'});}}
