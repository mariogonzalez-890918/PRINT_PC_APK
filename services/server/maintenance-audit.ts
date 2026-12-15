import {Router} from 'express';
import {randomUUID} from 'node:crypto';
import fs from 'node:fs/promises';
import path from 'node:path';
import multer from 'multer';
import sharp from 'sharp';
import {z} from 'zod';
import {roles} from './auth.js';
import {db,dataDir,fail,sha} from './core.js';
import {checklistFor,checklistResult,type Checklist} from '../shared/maintenance-checklist.js';

const action='PREVENTIVE_MAINTENANCE_AUDITED';
type Photo={id:string;name:string;path:string;sha256:string};
type Audit={auditId:string;asset:{id:string;name:string;branchId:string;branch:string;type:string;area:string};auditor:{id:string;name:string};checklist:Checklist;answers:Record<string,string>;observations:string;photos:Photo[];result:string;counts:unknown;service:null|{id:string;folio:string;revision:number};previousRecordId:string|null};
const select={id:true,name:true,active:true,branchId:true,details:true,branch:{select:{name:true,active:true}}} as const;
const auditPointer=(id:string)=>'maintenanceAudit:'+id;
async function logRecord(id:string){
 const row=await db.auditLog.findUnique({where:{id}});
 if(!row||row.action!==action)fail('Auditoría no encontrada',404);
 return {row,data:row.details as unknown as Audit};
}
const publicRecord=(row:{id:string;at:Date},data:Audit,current=true)=>({id:row.id,at:row.at,current,...data,photos:data.photos.map(({path:_,sha256,...photo})=>({...photo,sha256,url:`/api/maintenance-audits/${row.id}/photos/${photo.id}`}))});
export const maintenanceRouter=Router();
maintenanceRouter.use(roles('ADMIN','AUDITOR'));
maintenanceRouter.get('/assets',async(_req,res)=>{
 const rows=await db.asset.findMany({where:{active:true,branch:{active:true}},select,orderBy:[{branch:{name:'asc'}},{name:'asc'},{id:'asc'}]});
 res.json(rows.map(a=>({id:a.id,name:a.name,branchId:a.branchId,branch:a.branch.name,type:String((a.details as any)?.equipmentType||''),area:String((a.details as any)?.area||'')})));
});
maintenanceRouter.get('/assets/:id/checklist',async(req,res)=>{
 const asset=await db.asset.findUnique({where:{id:z.uuid().parse(req.params.id)},select});
 if(!asset?.active||!asset.branch.active)fail('Selecciona un equipo activo de una sucursal activa',409);
 const type=String((asset.details as any)?.equipmentType||'');
 const services=await db.serviceOrder.findMany({where:{assetId:asset.id,typeId:'1'},select:{id:true,folio:true,serviceDate:true,status:true,revision:true},orderBy:[{createdAt:'desc'},{id:'desc'}],take:50});
 res.json({asset:{id:asset.id,name:asset.name,branchId:asset.branchId,branch:asset.branch.name,type,area:String((asset.details as any)?.area||'')},checklist:checklistFor(type,asset.name),services});
});
maintenanceRouter.get('/',async(req,res)=>{
 const filter=z.object({branch:z.uuid().optional(),type:z.string().max(200).optional(),result:z.enum(['APROBADO','NO_APROBADO','PENDIENTE']).optional(),from:z.iso.date().optional(),to:z.iso.date().optional()}).parse(req.query);
 if(filter.from&&filter.to&&filter.from>filter.to)fail('La fecha inicial debe ser anterior a la final');
 const {branch,type,result,from,to}=filter;
 const revisions=await db.auditLog.findMany({where:{action,...(from||to?{at:{...(from?{gte:new Date(from+'T00:00:00-06:00')} :{}),...(to?{lt:new Date(new Date(to+'T00:00:00-06:00').getTime()+86400000)}:{})}}:{})},orderBy:[{at:'desc'},{id:'desc'}]});
 const superseded=new Set(revisions.map(row=>(row.details as unknown as Audit).previousRecordId).filter(Boolean));
 const seen=new Set<string>(),latest=[];
 for(const row of revisions){const data=row.details as unknown as Audit;if(superseded.has(row.id)||seen.has(data.auditId))continue;seen.add(data.auditId);if(branch&&data.asset.branchId!==branch||type&&data.checklist.key!==type)continue;latest.push(publicRecord(row,data));}
 const equipment=new Map<string,typeof latest[number]>();
 for(const row of latest)if(!equipment.has(row.asset.id))equipment.set(row.asset.id,row);
 const outcomes={APROBADO:0,NO_APROBADO:0,PENDIENTE:0};
 const byBranch=new Map<string,any>(),byType=new Map<string,any>();
 for(const row of equipment.values()){
  outcomes[row.result as keyof typeof outcomes]++;
  for(const [map,key,name] of [[byBranch,row.asset.branchId,row.asset.branch],[byType,row.checklist.key,row.checklist.name]] as const){
   const bucket=map.get(key)||{id:key,name,total:0,approved:0,rejected:0,pending:0};bucket.total++;bucket[row.result==='APROBADO'?'approved':row.result==='NO_APROBADO'?'rejected':'pending']++;map.set(key,bucket);
  }
 }
 res.json({summary:{audited:equipment.size,approved:outcomes.APROBADO,rejected:outcomes.NO_APROBADO,pending:outcomes.PENDIENTE,compliance:equipment.size?Math.round(outcomes.APROBADO/equipment.size*1000)/10:null},byBranch:[...byBranch.values()],byType:[...byType.values()],items:latest.filter(row=>!result||row.result===result)});
});
maintenanceRouter.get('/:id',async(req,res)=>{const {row,data}=await logRecord(z.uuid().parse(req.params.id));const pointer=await db.appSetting.findUnique({where:{key:auditPointer(data.auditId)}});res.json(publicRecord(row,data,pointer?.value===row.id));});
maintenanceRouter.get('/:id/photos/:photoId',async(req,res)=>{
 const {data}=await logRecord(z.uuid().parse(req.params.id));const photo=data.photos.find(p=>p.id===req.params.photoId);
 if(!photo)fail('Fotografía no encontrada',404);
 const bytes=await fs.readFile(path.join(dataDir,photo.path));if(sha(bytes)!==photo.sha256)fail('La fotografía no coincide con su integridad registrada',409);
 res.type('image/jpeg').set('Content-Disposition','inline').send(bytes);
});
const upload=multer({storage:multer.memoryStorage(),limits:{files:5,fileSize:6*1024*1024,fields:1,fieldSize:50000,parts:7}});
const input=z.object({requestId:z.uuid(),assetId:z.uuid(),previousRecordId:z.uuid().nullable().default(null),serviceId:z.uuid().nullable().default(null),checklistKey:z.string().max(40),checklistVersion:z.number().int(),answers:z.record(z.string().max(40),z.enum(['OK','NO_OK','NA','UNVERIFIED'])),observations:z.string().trim().max(3000).default(''),retainedPhotos:z.array(z.uuid()).max(5).default([])});
maintenanceRouter.post('/',roles('AUDITOR'),upload.array('photos',5),async(req,res)=>{
 let raw:unknown;try{raw=JSON.parse(req.body.payload);}catch{fail('El formulario de auditoría no es válido');}
 const body=input.parse(raw),files=(req.files||[]) as Express.Multer.File[];
 const existing=await db.auditLog.findUnique({where:{id:body.requestId}});
 if(existing){if(existing.action!==action||existing.actor!==req.user!.id)fail('La solicitud ya fue utilizada',409);return res.json(publicRecord(existing,existing.details as unknown as Audit));}
 const previous=body.previousRecordId?await logRecord(body.previousRecordId):null;
 if(previous&&(previous.data.auditor.id!==req.user!.id||previous.data.asset.id!==body.assetId))fail('Solo puedes continuar tu propia revisión del mismo equipo',403);
 if(previous&&previous.data.result!=='PENDIENTE')fail('La revisión ya tiene resultado. Inicia una auditoría nueva.',409);
 const asset=await db.asset.findUnique({where:{id:body.assetId},select});
 if(!asset||(!previous&&(!asset.active||!asset.branch.active)))fail('Selecciona un equipo activo del inventario',409);
 const checklist=previous?.data.checklist||checklistFor(String((asset.details as any)?.equipmentType||''),asset.name);
 if(body.checklistKey!==checklist.key||body.checklistVersion!==checklist.version)fail('El tipo de equipo cambió. Selecciónalo de nuevo para cargar las preguntas correctas.',409);
 const ids=new Set(checklist.questions.map(q=>q.id));
 if(Object.keys(body.answers).some(id=>!ids.has(id)))fail('Las respuestas no corresponden al checklist de este equipo');
 const retained=previous?.data.photos.filter(p=>body.retainedPhotos.includes(p.id))||[];
 if(new Set(body.retainedPhotos).size!==body.retainedPhotos.length||retained.length!==body.retainedPhotos.length||retained.length+files.length>5)fail('Se permiten hasta cinco fotografías pertenecientes a esta revisión');
 const resolved=checklistResult(checklist,body.answers),auditId=previous?.data.auditId||randomUUID();
 const folder=path.join(dataDir,'maintenance-audits',auditId);const written:string[]=[];let committed=false;
 try{
  const photos=[...retained];
  for(const file of files){
   let bytes:Buffer;
   try{const image=sharp(file.buffer,{limitInputPixels:16000000});const info=await image.metadata();if(!['png','jpeg','webp','heif'].includes(info.format||''))throw new Error();bytes=await image.rotate().resize({width:1600,height:1200,fit:'inside',withoutEnlargement:true}).flatten({background:'white'}).jpeg({quality:85}).toBuffer();}
   catch{fail('Una fotografía no es válida. Usa JPG, PNG o WebP de hasta 6 MB y 16 megapíxeles.');}
   const id=randomUUID(),relative=path.posix.join('maintenance-audits',auditId,id+'.jpg');await fs.mkdir(folder,{recursive:true});const target=path.join(dataDir,relative);await fs.writeFile(target,bytes,{flag:'wx'});written.push(target);
   photos.push({id,name:path.basename(file.originalname).slice(0,200),path:relative,sha256:sha(bytes)});
  }
  const row=await db.$transaction(async tx=>{
   const current=await tx.asset.findUnique({where:{id:body.assetId},select});
   if(!current)fail('El equipo ya no existe',409);
   if(!previous&&(!current.active||!current.branch.active||JSON.stringify(checklistFor(String((current.details as any)?.equipmentType||''),current.name))!==JSON.stringify(checklist)))fail('El equipo cambió. Actualiza la pantalla antes de guardar.',409);
   let service:Audit['service']=null;
   if(body.serviceId){const s=await tx.serviceOrder.findUnique({where:{id:body.serviceId},select:{id:true,assetId:true,typeId:true,folio:true,revision:true,technicianId:true}});if(!s||s.assetId!==body.assetId||s.typeId!=='1')fail('La hoja seleccionada no corresponde a un mantenimiento preventivo de este equipo',409);if(s.technicianId===req.user!.id)fail('No puedes auditar un mantenimiento que tú realizaste',403);service={id:s.id,folio:s.folio,revision:s.revision};}
   if(previous){const pointer=await tx.appSetting.updateMany({where:{key:auditPointer(auditId),value:{equals:body.previousRecordId!}},data:{value:body.requestId}});if(!pointer.count)fail('Esta revisión se actualizó en otra pantalla. Ábrela de nuevo.',409);}
   else await tx.appSetting.create({data:{key:auditPointer(auditId),value:body.requestId}});
   const details:Audit={auditId,previousRecordId:body.previousRecordId,asset:previous?.data.asset||{id:current.id,name:current.name,branchId:current.branchId,branch:current.branch.name,type:String((current.details as any)?.equipmentType||''),area:String((current.details as any)?.area||'')},auditor:{id:req.user!.id,name:req.user!.name},checklist,answers:body.answers,observations:body.observations,photos,...resolved,service};
   return tx.auditLog.create({data:{id:body.requestId,action,entity:body.assetId,actor:req.user!.id,details:details as any}});
  });
  committed=true;res.status(201).json(publicRecord(row,row.details as unknown as Audit));
 }catch(e:any){
  if(!committed)await Promise.all(written.map(target=>fs.unlink(target).catch(()=>{})));
  if(['P2002','P2034'].includes(e?.code)){const prior=await db.auditLog.findUnique({where:{id:body.requestId}});if(prior?.action===action&&prior.actor===req.user!.id)return res.json(publicRecord(prior,prior.details as unknown as Audit));fail('La revisión cambió mientras se guardaba. Ábrela de nuevo.',409);}throw e;
 }
});
