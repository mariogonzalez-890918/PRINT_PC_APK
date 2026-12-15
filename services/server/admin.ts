import {MIN_ACCOUNT_PASSWORD} from '../shared/account-policy.js';
import {newAccountPassword} from './account-password.js';
import {Router} from 'express';
import bcrypt from 'bcryptjs';
import {z} from 'zod';
import {db,audit,setting,saveSetting,acceptance,encrypt,fail} from './core.js';
import {roles} from './auth.js';
import {transport,smtpConfig,sendAccountMail} from './mail.js';
import {validateSmtpEndpoint,smtpFailure} from './smtp-policy.js';
export const adminRouter=Router();
adminRouter.use(roles('ADMIN'));
adminRouter.get('/users',async(_req,res)=>res.json(await db.user.findMany({select:{id:true,email:true,name:true,roleId:true,active:true,mustChangePassword:true,verifiedAt:true,lastLogin:true},orderBy:{email:'asc'}})));
const userSchema=z.object({email:z.email().transform(s=>s.toLowerCase()),name:z.string().min(2).max(200),roleId:z.enum(['ADMIN','TECH','AUDITOR']),active:z.boolean().default(true),password:newAccountPassword.optional()});
adminRouter.post('/users',async(req,res)=>{const {password,...b}=userSchema.parse(req.body);if(!password)fail(`Define una contraseña inicial de al menos ${MIN_ACCOUNT_PASSWORD} caracteres`);const u=await db.user.create({data:{...b,passwordHash:await bcrypt.hash(password,12)}});await audit(req.user!.id,'USER_CREATED',u.id);res.status(201).json({id:u.id});});
adminRouter.put('/users/:id',async(req,res)=>{const {password,...b}=userSchema.parse(req.body);if(req.params.id===req.user!.id&&(!b.active||b.roleId!=='ADMIN'))fail('No puedes desactivar tu propia administración');await db.$transaction(async tx=>{await tx.user.update({where:{id:String(req.params.id)},data:{...b,...(password?{passwordHash:await bcrypt.hash(password,12),mustChangePassword:true}:{})}});await tx.session.deleteMany({where:{userId:String(req.params.id)}});});await audit(req.user!.id,'USER_UPDATED',String(req.params.id));res.json({ok:true});});
adminRouter.post('/branches',async(req,res)=>{const b=z.object({name:z.string().min(2).max(100)}).parse(req.body);res.json(await db.branch.create({data:b}));await audit(req.user!.id,'BRANCH_CREATED',b.name);});
adminRouter.put('/branches/:id',async(req,res)=>{const b=z.object({name:z.string().min(2).max(100),active:z.boolean()}).parse(req.body);res.json(await db.branch.update({where:{id:String(req.params.id)},data:b}));await audit(req.user!.id,'BRANCH_UPDATED',String(req.params.id));});
adminRouter.get('/settings',async(_req,res)=>{const smtp=await smtpConfig();res.json({acceptance:await setting('acceptance',acceptance),recipients:await setting('recipients',['sistemas@grupomipan.com','soporte@grupomipan.com']),logo:await setting('logo',null),ticketPattern:await setting('ticketPattern',''),smtp:{...smtp,password:'',passwordConfigured:!!smtp.password},warnings:await setting('cryptoRecovery',null)?['Se recuperó la clave interna. Revisa y configura de nuevo las credenciales SMTP y OAuth de Zoho si estaban guardadas.']:[],zoho:{enabled:false,message:'Captura manual disponible. Configura OAuth 2.0 para asociar explícitamente el PDF al ticket.'}});});
adminRouter.put('/settings',async(req,res)=>{const b=z.object({acceptance:z.string().min(30).max(5000),recipients:z.array(z.email()).min(2).max(10),ticketPattern:z.string().max(150).default('')}).parse(req.body);if(b.ticketPattern){try{new RegExp(b.ticketPattern);}catch{fail('Expresión de ticket inválida');}if(/[+*].*[+*]|\([^)]*[+*][^)]*\)[+*{]/.test(b.ticketPattern))fail('Usa un patrón simple, sin repeticiones anidadas');}for(const [k,v] of Object.entries(b))await saveSetting(k,v);await audit(req.user!.id,'SETTINGS_CHANGED','app');res.json({ok:true});});
adminRouter.put('/smtp',async(req,res)=>{const b=z.object({host:z.string().min(1).max(250),port:z.number().int().min(1).max(65535),secure:z.boolean(),user:z.string().min(1).max(250),password:z.string().max(1000),from:z.email()}).parse(req.body);b.host=b.host.trim();validateSmtpEndpoint(b);if(!b.password)b.password=(await smtpConfig()).password;if(!b.password)fail('Falta contraseña SMTP');await saveSetting('smtp',{...b,password:encrypt(b.password)});await audit(req.user!.id,'SMTP_CHANGED','smtp');res.json({ok:true});});
adminRouter.post('/smtp/test',async(req,res)=>{
 let endpoint;try{
  const body=z.object({send:z.boolean().default(false)}).parse(req.body);endpoint=await smtpConfig();validateSmtpEndpoint(endpoint);
  const {client}=await transport();try{await client.verify();}finally{client.close();}
  if(body.send)await sendAccountMail(req.user!.email,'Prueba SMTP','Conexión SMTP de Gestión de Servicios de Sistemas comprobada. La aceptación SMTP no confirma entrega al buzón.');
  await audit(req.user!.id,'SMTP_TEST','smtp');res.json({message:body.send?'Correo de prueba aceptado por SMTP. Revisa el buzón y la carpeta de spam.':'Conexión y autenticación SMTP correctas. No se envió ningún correo.'});
 }catch(e:any){if(e?.status===400)throw e;throw smtpFailure(e,endpoint);}
});
adminRouter.get('/emails',async(_req,res)=>res.json(await db.emailNotification.findMany({include:{version:{select:{revision:true,service:{select:{folio:true}}}}},orderBy:{nextAttempt:'desc'},take:200})));
adminRouter.post('/emails/:id/retry',async(req,res)=>{const e=await db.emailNotification.findUniqueOrThrow({where:{id:String(req.params.id)}});if(!['ERROR','REINTENTO'].includes(e.status))fail('Solo puedes reintentar envíos fallidos');await db.emailNotification.update({where:{id:e.id},data:{status:'PENDIENTE',nextAttempt:new Date()}});await audit(req.user!.id,'EMAIL_RETRY',e.id);res.json({ok:true});});
adminRouter.put('/logo',async(req,res)=>{const value=z.string().max(600000).startsWith('data:image/png;base64,').parse(req.body.logo);const sharp=(await import('sharp')).default;const b=await sharp(Buffer.from(value.split(',')[1],'base64'),{limitInputPixels:4000000}).resize({width:500,height:200,fit:'inside',withoutEnlargement:true}).png().toBuffer();await saveSetting('logo',`data:image/png;base64,${b.toString('base64')}`);await audit(req.user!.id,'LOGO_UPDATED','app');res.json({ok:true});});
adminRouter.get('/assets',async(_req,res)=>res.json(await db.asset.findMany({include:{branch:true},orderBy:{inventory:'asc'}})));
const assetSchema=z.object({inventory:z.string().min(1).max(100),name:z.string().min(1).max(2000),branchId:z.string().uuid(),active:z.boolean().default(true),details:z.record(z.string(),z.string().max(12000))});
adminRouter.post('/assets',async(req,res)=>{const a=await db.asset.create({data:assetSchema.parse(req.body)});await audit(req.user!.id,'ASSET_CREATED',a.id);res.json(a);});
adminRouter.put('/assets/:id',async(req,res)=>{const a=await db.asset.update({where:{id:String(req.params.id)},data:assetSchema.parse(req.body)});await audit(req.user!.id,'ASSET_UPDATED',a.id);res.json(a);});
