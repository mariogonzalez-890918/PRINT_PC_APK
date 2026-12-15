import type {Prisma} from '@prisma/client';
import {db,sha} from './core.js';

export const equipmentKeys=['equipmentType','brand','model','serial','responsible','location','area'] as const;
const value=(v:unknown)=>typeof v==='string'?v.trim():'';
const normalized=(v:unknown)=>value(v).normalize('NFKC').replace(/\s+/g,' ').toLocaleLowerCase('es-MX');
const metadata=(details:Record<string,unknown>)=>Object.fromEntries(equipmentKeys.map(k=>[k,value(details[k]).slice(0,200)]));
const findEquipment=(items:{id:string;name:string;details:unknown;active:boolean}[],name:string,d:Record<string,string>)=>{
 const serial=normalized(d.serial),matches=items.filter(a=>serial&&normalized((a.details as any)?.serial)===serial);
 if(matches.length) return matches.length===1?matches[0]:null;
 const candidates=items.filter(a=>{
  const x=(a.details||{}) as Record<string,unknown>;
  return normalized(a.name)===normalized(name)&&normalized(x.location)===normalized(d.location)
   && ['serial','brand','model','area'].every(k=>!normalized(x[k])||!normalized(d[k])||normalized(x[k])===normalized(d[k]));
 });
 return candidates.length===1?candidates[0]:candidates.length>1?null:undefined;
};

export async function catalogEquipment(tx:Prisma.TransactionClient,branchId:string,input:unknown,actor:string,create=true){
 const details=(input||{}) as Record<string,unknown>,name=value(details.equipmentName).slice(0,100);
 if(name.length<2||['no aplica','sin equipo','n/a','ninguno','no registrado','captura manual','no especificado'].includes(normalized(name)))return null;
 const d=metadata(details);
 const items=await tx.asset.findMany({where:{branchId},select:{id:true,name:true,details:true,active:true}});
 const match=findEquipment(items,name,d);
 if(match!==undefined)return match?.active?match.id:null;
 if(!create||!(await tx.branch.findUnique({where:{id:branchId},select:{active:true}}))?.active)return null;
 const idKey=d.serial?['serie',normalized(d.serial)]:['equipo',normalized(name),normalized(d.location),normalized(d.brand),normalized(d.model),...(d.area?[normalized(d.area)]:[])];
 const inventory='AUTO-'+sha(JSON.stringify([branchId,...idKey])).slice(0,48);
 const asset=await tx.asset.upsert({where:{inventory},create:{inventory,branchId,name,details:d},update:{},select:{id:true,active:true}});
 await tx.auditLog.create({data:{action:'ASSET_RECOVERED_FROM_SERVICE',actor,entity:asset.id,details:{branchId}}});
 return asset.active?asset.id:null;
}

// Catalog entries only: historic rows, signatures and document hashes stay intact.
export async function recoverHistoricalEquipment(){
 const key='historicalEquipmentRecovered.v1';
 if(await db.appSetting.findUnique({where:{key}}))return;
 let cursor:string|undefined;
 for(;;){
  const rows=await db.serviceOrder.findMany({where:{assetId:null,status:{not:'CANCELADO'}},
   select:{id:true,branchId:true,area:true,details:true},orderBy:[{createdAt:'desc'},{id:'desc'}],take:100,
   ...(cursor?{cursor:{id:cursor},skip:1}:{})});
  if(!rows.length)break;
  for(const row of rows)await db.$transaction(tx=>catalogEquipment(tx,row.branchId,{...(row.details as Record<string,unknown>),area:row.area},'system'));
  cursor=rows.at(-1)!.id;
 }
 await db.appSetting.upsert({where:{key},create:{key,value:true},update:{}});
}
