import {Router} from 'express';
import {z} from 'zod';
import {roles} from './auth.js';
import {db,setting,encrypt,decrypt,sha,fail} from './core.js';
import {normalizeSignature} from './signature-image.js';
export const profileRouter=Router();
profileRouter.use(roles('ADMIN','TECH'));
const key=(id:string)=>`technicianSignature:${id}`;
export async function technicianSignature(id:string){
 const stored=await setting<any>(key(id),null);
 if(!stored)return null;
 const image=decrypt(stored.encryptedImage);
 if(sha(Buffer.from(image.split(',')[1],'base64'))!==stored.sha256)fail('No se pudo verificar tu firma guardada. Cárgala de nuevo.',409);
 return {userId:id,name:stored.name,image,sha256:stored.sha256,savedAt:stored.savedAt};
}
profileRouter.get('/signature',async(req,res)=>res.json({signature:await technicianSignature(req.user!.id)}));
profileRouter.put('/signature',async(req,res)=>{
 const body=z.object({image:z.string().max(1500000),confirmed:z.literal(true)}).parse(req.body);
 let bytes:Buffer;try{bytes=await normalizeSignature(body.image);}catch(e){fail((e as Error).message);}
 const record={name:req.user!.name,encryptedImage:encrypt('data:image/png;base64,'+bytes.toString('base64')),sha256:sha(bytes),savedAt:new Date().toISOString()};
 await db.$transaction(async tx=>{
  await tx.appSetting.upsert({where:{key:key(req.user!.id)},create:{key:key(req.user!.id),value:record},update:{value:record}});
  await tx.auditLog.create({data:{actor:req.user!.id,action:'TECHNICIAN_SIGNATURE_SAVED',entity:req.user!.id,details:{sha256:record.sha256}}});
 });res.json({ok:true,signature:await technicianSignature(req.user!.id)});
});
