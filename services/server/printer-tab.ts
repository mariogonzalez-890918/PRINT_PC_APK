import {Router} from 'express';
import {timingSafeEqual,createHash,randomUUID} from 'node:crypto';
import {z} from 'zod';
import {db,fail,setting,saveSetting,encrypt,decrypt,audit,sha} from './core.js';
import {roles} from './auth.js';
import {accessStatus,recoverAccess,accessRecoverySchema} from './service-access.js';
import {matchPrinterAssets,matchKey,type RemoteAsset} from '../shared/printer-match.js';

export const configKey='printer-tab.config',prefix='printer-tab.link.';
export type Config={cipher:string;serverId:string};
const scalar=z.union([z.string().max(12000),z.number(),z.null()]).optional();
const remoteSchema=z.object({protocol:z.literal(1),serverId:z.uuid(),deletedAssets:z.array(z.object({id:z.uuid(),sku:z.string()})).max(50000).default([]),assets:z.array(z.object({id:z.uuid(),sku:z.string().max(200),patrimonial_id:z.string().max(200),description:scalar,branch:scalar,serial_number:scalar,aliases:z.array(z.string().max(200)).max(100).optional()}).catchall(scalar)).max(5000)});
export async function printerRequest(secret:string,endpoint:string,body?:unknown){
 let response:Response;
 try{response=await fetch((process.env.PRINTER_TAB_URL||'http://127.0.0.1:8765')+'/api/service-bridge/'+endpoint,{method:body===undefined?'GET':'POST',body:body===undefined?undefined:JSON.stringify(body),headers:{Authorization:'Bearer '+secret,'Content-Type':'application/json'},redirect:'error',signal:AbortSignal.timeout(15000)});}catch{fail('Printer Tab no responde en este servidor, puerto 8765. Abre su versión integrada.',502);}
 if(!response.ok){const result=await response.json().catch(()=>({}));fail('Printer Tab: '+String(result.error||'revisa la clave de integración.').slice(0,300),409);}
 const reader=response.body!.getReader();let size=0;const chunks:Uint8Array[]=[];
 try{while(true){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>32*1024**2)fail('El inventario de Printer Tab supera el tamaño permitido.',413);chunks.push(value);}}finally{await reader.cancel().catch(()=>{});}
 try{return JSON.parse(Buffer.concat(chunks).toString('utf8'));}catch{fail('Printer Tab devolvió una respuesta incompatible.',502);}
}
export async function source(secret:string){
 let value:ReturnType<typeof remoteSchema.parse>;
 try{value=remoteSchema.parse(await printerRequest(secret,'assets'));}catch(e:any){if(e.status)throw e;fail('Printer Tab devolvió un inventario incompatible. No se guardó ningún cambio.',502);}
 if(new Set(value.assets.map(a=>a.id)).size!==value.assets.length)fail('Printer Tab devolvió identificadores repetidos.',409);
 return {serverId:value.serverId,deletedAssets:value.deletedAssets,assets:value.assets.map(a=>Object.fromEntries(Object.entries(a).map(([k,v])=>[k,k==='aliases'?v:v==null?'':typeof v==='number'?String(v):v])) as RemoteAsset)};
}
async function config(){const c=await setting<Config|null>(configKey,null);if(!c)fail('Primero vincula Printer Tab en su apartado de configuración.',409);return c;}
export const linkKey=(serverId:string,id:string)=>prefix+serverId+'.'+id;
export const printerTabRouter=Router();
printerTabRouter.use(roles('ADMIN','TECH'));
printerTabRouter.get('/config',roles('ADMIN'),async(_req,res)=>{const c=await setting<Config|null>(configKey,null);res.json({configured:!!c,serverId:c?.serverId||'',host:'127.0.0.1',port:8765});});
printerTabRouter.put('/config',roles('ADMIN'),async(req,res)=>{
 const {key}=z.object({key:z.string().regex(/^[A-Za-z0-9_-]{43}$/,'Copia la clave de vinculación de Printer Tab.')}).parse(req.body);
 const snapshot=await source(key),old=await setting<Config|null>(configKey,null);
 if(old&&old.serverId!==snapshot.serverId)fail('Este sistema está vinculado a otro inventario de Printer Tab. No se sustituyen sus vinculaciones.',409);
 await saveSetting(configKey,{cipher:encrypt(key),serverId:snapshot.serverId});await audit(req.user!.id,'PRINTER_TAB_CONNECTED',snapshot.serverId);
 res.json({ok:true,serverId:snapshot.serverId,count:snapshot.assets.length});
});
export const fields:Record<string,string>={sku:'sku',patrimonialId:'patrimonial_id',category:'category',classification:'kind',equipmentType:'equipment_type',brand:'brand',model:'model',serial:'serial_number',technicalNotes:'specifications',cpu:'cpu',ramType:'ram_type',diskType:'disk_type',diskConnection:'disk_connection',system:'os_name',osVersion:'os_version',antivirus:'antivirus',office:'office_type',officeVersion:'office_version',ramGB:'ram_gb',storageGB:'storage_gb',connection:'connection',purchaseDate:'purchase_date',area:'area',location:'location',responsible:'responsible',operatingState:'state',nextReview:'next_review'};
printerTabRouter.post('/sync',roles('ADMIN'),async(req,res)=>{
 const body=z.object({commit:z.boolean().default(false),preview:z.string().optional(),overrides:z.record(z.uuid(),z.uuid()).default({})}).parse(req.body);
 const c=await config(),snapshot=await source(decrypt(c.cipher));if(snapshot.serverId!==c.serverId)fail('Cambió la identidad de Printer Tab. No se vinculará otro servidor.',409);
 const result=await db.$transaction(async tx=>{
  const local=await tx.asset.findMany({include:{branch:true},orderBy:{id:'asc'}}),stored=await tx.appSetting.findMany({where:{key:{startsWith:prefix+c.serverId+'.'}},orderBy:{key:'asc'}});
  const links=stored.map(s=>({remoteId:s.key.slice((prefix+c.serverId+'.').length),localId:(s.value as any).localId as string}));
  const rows=matchPrinterAssets(snapshot.assets,local,links,body.overrides);
  const preview=sha(JSON.stringify({snapshot,local,stored:stored.map(s=>({key:s.key,localId:(s.value as any).localId})),overrides:body.overrides}));
  const summary={new:rows.filter(r=>r.status==='NUEVO').length,matched:rows.filter(r=>r.status==='COINCIDE').length,linked:rows.filter(r=>r.status==='VINCULADO').length,conflicts:rows.filter(r=>r.status==='CONFLICTO').length};
  if(body.commit){
   if(body.preview!==preview)fail('El inventario cambió desde la revisión. Vuelve a revisar antes de vincular.',409);
   if(summary.conflicts)fail('Resuelve los conflictos antes de vincular. No se guardó ningún cambio.',409);
   const branches=await tx.branch.findMany();
   for(let i=0;i<rows.length;i++){
    const row=rows[i],remote=snapshot.assets[i],previous=local.find(a=>a.id===row.localId);
    let localId=row.localId;
    const values=Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,String(remote[v]??'')]));
    if(previous){
     const old=(previous.details||{}) as Record<string,unknown>,details={...old};let changed=false;
     for(const [k,v] of Object.entries(values))if(!String(old[k]??'').trim()&&v){details[k]=v;changed=true;}
     if(changed)await tx.asset.update({where:{id:localId},data:{details:details as any}});
    }else{
     let branch=branches.find(b=>matchKey(b.name)===matchKey(remote.branch));
     if(branch&&!branch.active)fail('La sucursal '+branch.name+' está inactiva. No se modificaron datos.',409);
     if(!branch){branch=await tx.branch.create({data:{name:String(remote.branch).trim().slice(0,200)}});branches.push(branch);}
     localId=randomUUID();await tx.asset.create({data:{id:localId,name:String(remote.description||remote.sku),inventory:'PT-'+sha(c.serverId+':'+remote.id).slice(0,48),branchId:branch.id,active:!['baja','inactivo'].includes(matchKey(remote.state)),details:values}});
    }
    const linked=await tx.asset.findUniqueOrThrow({where:{id:localId},include:{branch:true}});
    const {remoteFields,localFields}=await import('./printer-replication.js');
    const prior=stored.find(s=>s.key===linkKey(c.serverId,remote.id))?.value as any;
    const value={...prior,localId,sku:remote.sku,state:String(remote.state||''),baselineRemote:prior?.baselineRemote||remoteFields(remote),baselineLocal:prior?.baselineLocal||localFields(linked)};
    await tx.appSetting.upsert({where:{key:linkKey(c.serverId,remote.id)},create:{key:linkKey(c.serverId,remote.id),value},update:{value}});
   }
   await tx.auditLog.create({data:{actor:req.user!.id,action:'PRINTER_TAB_LINKED',entity:c.serverId,details:summary}});
  }
  return {preview,rows,summary,committed:body.commit};
 },{timeout:60000});
 let warning='';if(body.commit)try{await (await import('./printer-replication.js')).registerLinks();}catch{warning='Las vinculaciones se guardaron. Printer Tab no confirmó la recepción; se reintentará al sincronizar, sin crear duplicados.';}
 res.json({...result,...(warning?{warning}:{})});
});
printerTabRouter.get('/status',roles('ADMIN'),async(_req,res)=>{const c=await setting<Config|null>(configKey,null),links=c?await db.appSetting.findMany({where:{key:{startsWith:prefix+c.serverId+'.'}}}):[];res.json({status:await setting('printer-tab.status',null),conflicts:links.filter(s=>(s.value as any).conflicts?.length).map(s=>({remoteId:s.key.slice((prefix+c!.serverId+'.').length),...(s.value as any)}))});});
printerTabRouter.post('/replicate',roles('ADMIN'),async(_req,res)=>res.json(await (await import('./printer-replication.js')).replicate()));
printerTabRouter.post('/resolve-conflict',roles('ADMIN'),async(req,res)=>{const b=z.object({remoteId:z.uuid(),direction:z.enum(['printer','services']),conflictHash:z.string().length(64)}).parse(req.body);res.json(await (await import('./printer-replication.js')).replicate(b));});
printerTabRouter.get('/resolve',async(req,res)=>{
 const {serverId,assetId}=z.object({serverId:z.uuid(),assetId:z.uuid()}).parse(req.query),c=await config();if(serverId!==c.serverId)fail('El equipo pertenece a otro servidor de Printer Tab.',409);
 const link=await setting<any>(linkKey(serverId,assetId),null);if(!link)fail('Este activo aún no está vinculado. Sistemas debe revisar y aplicar las coincidencias en «Printer Tab».',409);
 if(['baja','inactivo'].includes(matchKey(link.state)))fail('El activo está dado de baja o inactivo en Printer Tab.',409);
 const asset=await db.asset.findUnique({where:{id:link.localId}});if(!asset?.active)fail('La ficha está inactiva o no existe. No se crea otra automáticamente.',409);res.json({asset});
});
export const printerTabBridge=Router();
async function accessBridge(req:any){
 const c=await setting<Config|null>(configKey,null),incoming=req.headers.authorization||'';
 if(req.headers.origin||!c||!['127.0.0.1','::ffff:127.0.0.1','::1'].includes(req.socket.remoteAddress||''))fail('Integración no autorizada.',403);
 const digest=(v:string)=>createHash('sha256').update(v).digest();
 if(!timingSafeEqual(digest(incoming),digest('Bearer '+decrypt(c.cipher))))fail('Integración no autorizada.',403);
 return c;
}
printerTabBridge.get('/access',async(req,res)=>{const c=await accessBridge(req);if(req.query.serverId!==c.serverId)fail('Servidor de origen incorrecto.',403);res.json(await accessStatus());});
printerTabBridge.post('/access',async(req,res)=>{const c=await accessBridge(req),b=accessRecoverySchema.parse(req.body);if(b.serverId!==c.serverId)fail('Servidor de origen incorrecto.',403);res.json(await recoverAccess(b));});
printerTabBridge.get('/history',async(req,res)=>{
 const c=await setting<Config|null>(configKey,null),incoming=req.headers.authorization||'';
 if(req.headers.origin||!c)fail('Integración no autorizada.',403);
 const expected='Bearer '+decrypt(c.cipher),digest=(s:string)=>createHash('sha256').update(s).digest();
 if(!timingSafeEqual(digest(incoming),digest(expected)))fail('Integración no autorizada.',403);
 const {serverId,assetId}=z.object({serverId:z.uuid(),assetId:z.uuid()}).parse(req.query);if(serverId!==c.serverId)fail('Servidor de origen incorrecto.',403);
 const link=await setting<any>(linkKey(serverId,assetId),null);if(!link)return res.json({serverId,linked:false,items:[]});
 const services=await db.serviceOrder.findMany({where:{assetId:link.localId},orderBy:[{serviceDate:'desc'},{id:'desc'}],take:500,select:{id:true,folio:true,serviceDate:true,status:true,technician:{select:{name:true}},type:{select:{name:true}},versions:{where:{state:'LISTO'},select:{id:true}}}});
 res.json({serverId,linked:true,items:services.map(s=>({id:s.id,folio:s.folio,date:s.serviceDate,status:s.status,technician:s.technician.name,type:s.type.name,hasPdf:!!s.versions.length}))});
});
