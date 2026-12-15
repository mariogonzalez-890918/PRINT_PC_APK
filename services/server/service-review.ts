import {z} from 'zod';
import {db,fail} from './core.js';

const action='SERVICE_REVIEWED';
const reviewInput=z.object({
 versionId:z.string().uuid(),result:z.enum(['CONFIRMADO','OBSERVADO']),
 note:z.string().trim().min(5,'Escribe cómo verificaste el servicio o qué observaste').max(1000)
});
export async function saveServiceReview(serviceId:string,actor:{id:string;name:string},input:unknown){
 const body=reviewInput.parse(input);
 return db.$transaction(async tx=>{
  const service=await tx.serviceOrder.findUnique({where:{id:serviceId},select:{status:true,revision:true,folio:true,technicianId:true}});
  if(!service)fail('Servicio no encontrado',404);
  if(service.technicianId===actor.id)fail('El técnico responsable no puede auditar su propio servicio',403);
  const version=await tx.documentVersion.findUnique({where:{id:body.versionId},select:{serviceId:true,revision:true,state:true,pdfHash:true,signature:{select:{id:true}}}});
  if(service.status!=='CONCLUIDO'||!version||version.serviceId!==serviceId||version.revision!==service.revision||version.state!=='LISTO'||!version.signature||!version.pdfHash)fail('Solo puedes validar la versión vigente de un servicio concluido con PDF firmado. Actualiza la hoja.',409);
  return tx.auditLog.create({data:{actor:actor.id,action,entity:serviceId,details:{...body,auditor:actor.name,folio:service.folio,revision:version.revision,pdfHash:version.pdfHash}}});
 });
}
export async function serviceReviews(serviceId:string){
 return (await db.auditLog.findMany({where:{entity:serviceId,action},orderBy:[{at:'desc'},{id:'desc'}],take:100}))
  .map(row=>({id:row.id,at:row.at,...row.details as {versionId:string;revision:number;result:string;note:string;auditor:string}}));
}
