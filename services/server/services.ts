import {catalogEquipment} from './equipment-catalog.js';
import {saveServiceReview,serviceReviews} from './service-review.js';
import {reportPdf} from './report.js';
import {renderServicePdf} from './service-pdf.js';
import {technicianSignature} from './profile.js';
import {evidenceSnapshot} from './evidence-snapshot.js';
import {Router} from 'express';
import multer from 'multer';
import sharp from 'sharp';
import fs from 'node:fs/promises';
import path from 'node:path';
import {z} from 'zod';
import {db,serviceSchema,fullService,fail,audit,token,sha,snapshot,setting,acceptance,appUrl,dataDir,assertSignable,logo} from './core.js';
import {roles} from './auth.js';
export const serviceRouter=Router();
async function validateCatalogs(body:any,previousBranch?:string,previousAsset?:string|null){const branch=await db.branch.findUnique({where:{id:body.branchId}});if(!branch||(!branch.active&&previousBranch!==branch.id))fail('Sucursal inactiva');if(!await db.serviceType.findUnique({where:{id:body.typeId}}))fail('Tipo de servicio inválido');if(body.assetId){const a=await db.asset.findUnique({where:{id:body.assetId}});if(!a||((!a.active||a.branchId!==body.branchId)&&(a.id!==previousAsset||previousBranch!==body.branchId)))fail('Equipo inactivo o de otra sucursal');}const pattern=await setting('ticketPattern','');if(pattern&&body.ticket&&!new RegExp(pattern).test(body.ticket))fail('El ticket no cumple el formato configurado');}

export async function accessible(id:string,user:any){const s=await db.serviceOrder.findUnique({where:{id},include:fullService});if(!s)fail('Servicio no encontrado',404);if(user.roleId==='TECH'&&s.technicianId!==user.id)fail('No tienes acceso a este servicio',403);return s;}
function filters(q:any,user:any){return {...(user.roleId==='TECH'?{technicianId:user.id}:q.technician?{technicianId:String(q.technician)}:{}),...(q.branch?{branchId:String(q.branch)}:{}),...(q.status?{status:String(q.status)}:{}),...(q.type?{typeId:String(q.type)}:{}),...(q.from||q.to?{serviceDate:{...(q.from?{gte:String(q.from)}:{}),...(q.to?{lte:String(q.to)}:{})}}:{}),...(q.q?{OR:['folio','ticket','requester','requesterEmail'].map(k=>({[k]:{contains:String(q.q),...(process.env.DATABASE_PROVIDER==='sqlite'?{}:{mode:'insensitive'})}}))}:{})} as any;}
serviceRouter.get('/',async(req,res)=>{const page=Math.max(1,Number(req.query.page)||1),where=filters(req.query,req.user);const [items,total]=await db.$transaction([db.serviceOrder.findMany({where,include:fullService,skip:(page-1)*20,take:20,orderBy:{createdAt:'desc'}}),db.serviceOrder.count({where})]);res.json({items,total,page});});
serviceRouter.get('/report.csv',async(req,res)=>{const rows=await db.serviceOrder.findMany({where:filters(req.query,req.user),include:fullService,orderBy:{createdAt:'desc'},take:50000});const cell=(v:any)=>`"${String(v??'').replace(/^[=+@\-\t\r]/,"'$&").replaceAll('"','""')}"`;res.type('text/csv').attachment('servicios.csv').send('\uFEFF'+[['Folio','Fecha','Sucursal','Técnico','Solicitante','Servicio','Estado','Ticket','Resultado'],...rows.map(s=>[s.folio,s.serviceDate,s.branch.name,s.technician.name,s.requester,s.type.name,s.status,s.ticket,(s.details as any).result])].map(r=>r.map(cell).join(',')).join('\r\n'));});
serviceRouter.post('/',roles('ADMIN','TECH'),async(req,res)=>{const body=serviceSchema.parse(req.body);await validateCatalogs(body);const {actions,materials,revision,...fields}=body;const branch=await db.branch.findUnique({where:{id:body.branchId}});if(!branch?.active)fail('Sucursal inactiva');const pattern=await setting('ticketPattern','');if(pattern&&body.ticket&&!new RegExp(pattern).test(body.ticket))fail('El ticket no cumple el formato configurado');const year=Number(new Intl.DateTimeFormat('en',{timeZone:'America/Mexico_City',year:'numeric'}).format(new Date()));const s=await db.$transaction(async tx=>{const counter=await tx.folioCounter.upsert({where:{year},create:{year,value:1},update:{value:{increment:1}}});const assetId=fields.assetId??(fields.status!=='CANCELADO'?await catalogEquipment(tx,body.branchId,{...fields.details,area:fields.area},req.user!.id):null);const s=await tx.serviceOrder.create({data:{...fields,assetId,folio:`SIS-${year}-${String(counter.value).padStart(6,'0')}`,technicianId:req.user!.id,actions:{create:actions},materials:{create:materials}}});await tx.auditLog.create({data:{actor:req.user!.id,action:'SERVICE_CREATED',entity:s.id,details:{folio:s.folio}}});return s;});res.status(201).json(s);});
serviceRouter.get('/report.pdf',async(req,res)=>{const rows=await db.serviceOrder.findMany({where:filters(req.query,req.user),include:{...fullService,versions:{orderBy:{revision:'desc'},take:1,include:{signature:true}}},orderBy:{createdAt:'desc'},take:1000});for(const s of rows){if(!s.versions.some(v=>v.revision===s.revision))(s as any).evidence=await evidenceSnapshot(s.evidence);}reportPdf(rows,res,await logo());});
serviceRouter.get('/:id',async(req,res)=>{const s=await accessible(String(req.params.id),req.user);const versions=await db.documentVersion.findMany({where:{serviceId:s.id},select:{id:true,revision:true,state:true,error:true,pdfHash:true,createdAt:true,signature:{select:{signer:true,signedAt:true}},requests:{select:{id:true,expiresAt:true,revokedAt:true,usedAt:true}}},orderBy:{revision:'desc'}});const suggestedAssetId=!s.assetId&&req.user!.roleId!=='AUDITOR'&&!['CONCLUIDO','CANCELADO'].includes(s.status)?await catalogEquipment(db,s.branchId,s.details,req.user!.id,false):null;res.json({...s,suggestedAssetId,versions,reviews:await serviceReviews(s.id)});});
serviceRouter.post('/:id/reviews',roles('AUDITOR'),async(req,res)=>{
 const review=await saveServiceReview(String(req.params.id),req.user!,req.body);
 res.status(201).json({id:review.id});
});
serviceRouter.post('/:id/asset-link',roles('ADMIN'),async(req,res)=>{
 const s=await accessible(String(req.params.id),req.user);
 const b=z.object({assetId:z.uuid(),revision:z.number().int().nonnegative(),confirm:z.literal(true)}).parse(req.body);
 const asset=await db.asset.findUnique({where:{id:b.assetId}});if(!asset?.active)fail('Selecciona un equipo activo existente.',409);
 if(s.revision!==b.revision)fail('La hoja cambió; actualiza antes de asociar.',409);
 await db.$transaction(async tx=>{
  const changed=await tx.serviceOrder.updateMany({where:{id:s.id,revision:b.revision},data:{assetId:b.assetId,revision:{increment:1}}});
  if(!changed.count)fail('La hoja cambió; no se modificó su asociación.',409);
  await tx.auditLog.create({data:{actor:req.user!.id,action:'SERVICE_ASSET_LINKED',entity:s.id,details:{previousAsset:s.assetId,assetId:b.assetId,preservedSignedDocuments:true}}});
 });res.json({ok:true});
});
serviceRouter.put('/:id',roles('ADMIN','TECH'),async(req,res)=>{const s=await accessible(String(req.params.id),req.user);if(['CONCLUIDO','CANCELADO'].includes(s.status))fail('El servicio está cerrado; crea una corrección identificada',409);const b=serviceSchema.parse(req.body);await validateCatalogs(b,s.branchId,s.assetId);if(b.revision!==s.revision)fail('Otro usuario actualizó el servicio. Recarga antes de editar.',409);const {actions,materials,revision,...fields}=b;await db.$transaction(async tx=>{const changed=await tx.serviceOrder.updateMany({where:{id:s.id,revision,status:{notIn:['CONCLUIDO','CANCELADO']}},data:{...fields,revision:{increment:1}}});if(!changed.count)fail('El servicio cambió; recarga la página',409);if(!fields.assetId&&fields.status!=='CANCELADO'){const assetId=await catalogEquipment(tx,b.branchId,{...fields.details,area:fields.area},req.user!.id);if(assetId)await tx.serviceOrder.update({where:{id:s.id},data:{assetId}});}await tx.signatureRequest.updateMany({where:{serviceId:s.id,usedAt:null,revokedAt:null},data:{revokedAt:new Date()}});await tx.serviceAction.deleteMany({where:{serviceId:s.id}});await tx.serviceMaterial.deleteMany({where:{serviceId:s.id}});await tx.serviceAction.createMany({data:actions.map(a=>({...a,serviceId:s.id}))});await tx.serviceMaterial.createMany({data:materials.map(m=>({...m,serviceId:s.id}))});await tx.auditLog.create({data:{actor:req.user!.id,action:b.status==='CANCELADO'?'SERVICE_CANCELLED':'SERVICE_UPDATED',entity:s.id,details:{revision:revision!+1,status:b.status}}});});res.json({ok:true});});
serviceRouter.post('/:id/correction',roles('ADMIN'),async(req,res)=>{const reason=z.object({reason:z.string().min(10).max(1000)}).parse(req.body).reason;const s=await accessible(String(req.params.id),req.user);if(s.status!=='CONCLUIDO')fail('Solo los concluidos requieren corrección');await db.$transaction(async tx=>{await tx.serviceOrder.update({where:{id:s.id},data:{status:'EN_ATENCION',revision:{increment:1}}});await tx.auditLog.create({data:{actor:req.user!.id,action:'CORRECTION_OPENED',entity:s.id,details:{reason}}});});res.json({ok:true});});
serviceRouter.post('/:id/signature-request',roles('ADMIN','TECH'),async(req,res)=>{
 const s=await accessible(String(req.params.id),req.user);assertSignable(s);
 if(s.technicianId!==req.user!.id)fail('Solo el técnico responsable puede autorizar su firma en esta hoja',403);
 z.object({applyTechnicianSignature:z.literal(true)}).parse(req.body);
 const technician=await technicianSignature(req.user!.id);
 if(!technician)fail('Primero carga tu firma en «Mi firma de técnico»',409);
 const previous=await db.documentVersion.findUnique({where:{serviceId_revision:{serviceId:s.id,revision:s.revision}}});
 // Immutable unsigned snapshots from earlier releases remain intact. A changed
 // or missing technician signature gets a new audited revision, never an update.
 const needsRevision=!!previous&&(previous.snapshot as any).technicianSignature?.sha256!==technician.sha256;
 const revision=s.revision+(needsRevision?1:0),raw=token(),verificationToken=token();
 const content={...snapshot({...s,revision},await setting('acceptance',acceptance),await logo()),evidence:await evidenceSnapshot(s.evidence),technicianSignature:{...technician,authorizedAt:new Date().toISOString()},verification:`${appUrl}/?verifyDocument=${verificationToken}`};
 const hash=sha(JSON.stringify(content));
 const request=await db.$transaction(async tx=>{
  const lock=await tx.serviceOrder.updateMany({where:{id:s.id,revision:s.revision,status:'PENDIENTE_FIRMA'},data:{revision,updatedAt:new Date()}});if(!lock.count)fail('El servicio cambió',409);
  await tx.signatureRequest.updateMany({where:{serviceId:s.id,usedAt:null,revokedAt:null},data:{revokedAt:new Date()}});
  let v=await tx.documentVersion.findUnique({where:{serviceId_revision:{serviceId:s.id,revision}}});if(v?.pdfPath)fail('Versión firmada',409);
  if(!v)v=await tx.documentVersion.create({data:{serviceId:s.id,revision,snapshot:content,snapshotHash:hash,verificationHash:sha(verificationToken)}});
  const r=await tx.signatureRequest.create({data:{tokenHash:sha(raw),serviceId:s.id,versionId:v.id,expiresAt:new Date(Date.now()+48*3600000)}});
  await tx.auditLog.create({data:{actor:req.user!.id,action:'SIGNATURE_REQUESTED',entity:s.id,details:{requestId:r.id,revision,technicianSignatureHash:technician.sha256,previousRevision:needsRevision?s.revision:null}}});return r;
 });res.json({id:request.id,url:`${appUrl}/?sign=${raw}`,expiresAt:request.expiresAt});
});
serviceRouter.get('/:id/sheet.pdf',async(req,res)=>{
 const s=await accessible(String(req.params.id),req.user);
 const v=await db.documentVersion.findUnique({where:{serviceId_revision:{serviceId:s.id,revision:s.revision}},include:{signature:true}});
 const content=v?.snapshot||{...snapshot(s,await setting('acceptance',acceptance),await logo()),evidence:await evidenceSnapshot(s.evidence)};
 const bytes=await renderServicePdf(content,v?.signature,{revision:s.revision,snapshotHash:v?.snapshotHash});
 res.type('pdf').attachment(`${s.folio}-hoja-detallada.pdf`).send(bytes);
});
serviceRouter.post('/:id/revoke/:requestId',roles('ADMIN','TECH'),async(req,res)=>{await accessible(String(req.params.id),req.user);await db.signatureRequest.updateMany({where:{id:String(req.params.requestId),serviceId:String(req.params.id),usedAt:null},data:{revokedAt:new Date()}});await audit(req.user!.id,'SIGNATURE_REVOKED',String(req.params.requestId));res.json({ok:true});});
const upload=multer({storage:multer.memoryStorage(),limits:{fileSize:10*1024*1024,files:1}});
serviceRouter.post('/:id/evidence',roles('ADMIN','TECH'),upload.single('file'),async(req,res)=>{const s=await accessible(String(req.params.id),req.user);if(['CONCLUIDO','CANCELADO'].includes(s.status))fail('Servicio cerrado',409);if(!req.file)fail('Selecciona un archivo');let bytes=req.file.buffer,mime='';if(bytes.subarray(0,5).toString()==='%PDF-'){mime='application/pdf';const text=bytes.toString('latin1');if(/\/JavaScript|\/JS\b|\/Launch|\/EmbeddedFile|\/OpenAction|\/AA\b/i.test(text))fail('El PDF contiene funciones activas no permitidas');}else{try{bytes=await sharp(bytes,{limitInputPixels:40000000}).rotate().png().toBuffer();mime='image/png';}catch{fail('Solo se admiten fotografías PNG/JPEG y PDF sin contenido activo');}}const relative=`evidence/${token()}.${mime==='image/png'?'png':'pdf'}`;await fs.mkdir(path.join(dataDir,'evidence'),{recursive:true});await fs.writeFile(path.join(dataDir,relative),bytes,{flag:'wx'});await db.$transaction(async tx=>{const changed=await tx.serviceOrder.updateMany({where:{id:s.id,revision:s.revision,status:{notIn:['CONCLUIDO','CANCELADO']}},data:{revision:{increment:1}}});if(!changed.count)fail('El servicio cambió',409);await tx.signatureRequest.updateMany({where:{serviceId:s.id,usedAt:null,revokedAt:null},data:{revokedAt:new Date()}});await tx.serviceEvidence.create({data:{serviceId:s.id,path:relative,name:path.basename(req.file!.originalname).slice(0,200),mime,sha256:sha(bytes)}});await tx.auditLog.create({data:{actor:req.user!.id,action:'EVIDENCE_ADDED',entity:s.id,details:{sha256:sha(bytes)}}});});res.json({ok:true});});
serviceRouter.get('/:id/evidence/:evidenceId',async(req,res)=>{const s=await accessible(String(req.params.id),req.user);const e=await db.serviceEvidence.findFirst({where:{id:String(req.params.evidenceId),serviceId:s.id}});if(!e)fail('Archivo no encontrado',404);const bytes=await fs.readFile(path.join(dataDir,e.path));if(sha(bytes)!==e.sha256)fail('Integridad de evidencia inválida',409);res.type(e.mime);if(req.query.view==='1'&&e.mime.startsWith('image/'))res.set('Content-Disposition','inline');else res.attachment(e.name);res.send(bytes);});
serviceRouter.get('/:id/documents/:versionId',async(req,res)=>{await accessible(String(req.params.id),req.user);const v=await db.documentVersion.findFirst({where:{id:String(req.params.versionId),serviceId:String(req.params.id),state:'LISTO'}});if(!v?.pdfPath)fail('PDF en generación',409);const bytes=await fs.readFile(path.join(dataDir,v.pdfPath));if(sha(bytes)!==v.pdfHash)fail('Integridad del documento inválida',409);res.type('pdf').attachment(`${(v.snapshot as any).folio}-v${v.revision}.pdf`).send(bytes);});
