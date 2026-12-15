import {renderServicePdf} from './service-pdf.js';
import fs from 'node:fs/promises';
import path from 'node:path';
import {db,dataDir,sha,appUrl,audit,dateMX,setting} from './core.js';
export async function renderDocument(s:any,signature:any,version:any,verification:string):Promise<Buffer>{return renderServicePdf({...s,verification},signature,version);}
export async function documentTick(){
 const v=await db.documentVersion.findFirst({where:{state:{in:['PENDIENTE','ERROR']},signature:{isNot:null}},include:{signature:true},orderBy:{createdAt:'asc'}});if(!v)return;
 const claim=await db.documentVersion.updateMany({where:{id:v.id,state:{in:['PENDIENTE','ERROR']}},data:{state:'GENERANDO',lockedAt:new Date()}});if(!claim.count)return;
 try{const verification=(v.snapshot as any).verification;const pdf=await renderDocument(v.snapshot,v.signature,v,verification);const pdfHash=sha(pdf),relative=`documents/${v.id}.pdf`;await fs.mkdir(path.join(dataDir,'documents'),{recursive:true});try{await fs.writeFile(path.join(dataDir,relative),pdf,{flag:'wx'});}catch(e:any){if(e.code!=='EEXIST')throw e;const prior=await fs.readFile(path.join(dataDir,relative));if(!prior.subarray(0,5).equals(Buffer.from('%PDF-')))throw new Error('Archivo PDF existente inválido');}
 const finalHash=sha(await fs.readFile(path.join(dataDir,relative)));const recipients=await setting('recipients',[process.env.SYSTEMS_EMAIL||'sistemas@grupomipan.com',process.env.SUPPORT_EMAIL||'soporte@grupomipan.com']);await db.$transaction(async tx=>{await tx.documentVersion.update({where:{id:v.id},data:{pdfPath:relative,pdfHash:finalHash,state:'LISTO',error:null,lockedAt:null}});for(const recipient of new Set(recipients))await tx.emailNotification.upsert({where:{versionId_recipient:{versionId:v.id,recipient}},create:{versionId:v.id,recipient},update:{}});await tx.auditLog.create({data:{actor:'worker',action:'PDF_GENERATED',entity:v.id,details:{sha256:finalHash}}});});}
 catch(e){await db.documentVersion.update({where:{id:v.id},data:{state:'ERROR',error:(e instanceof Error?e.message:'Error al generar PDF').slice(0,500),lockedAt:null}});}
}
export async function documentLocks(){await db.documentVersion.updateMany({where:{state:'GENERANDO',lockedAt:{lt:new Date(Date.now()-10*60000)}},data:{state:'PENDIENTE',lockedAt:null}});}
