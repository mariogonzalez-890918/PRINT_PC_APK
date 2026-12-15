import {db,types,sha} from './core.js';
import bcrypt from 'bcryptjs';
import fs from 'node:fs/promises';
import path from 'node:path';
import {z} from 'zod';
export const initialProfiles=[
 {email:'sistemas@grupomipan.com',name:'Mario Edwin González Flores',roleId:'ADMIN',mustChangePassword:false,passwordKey:'ADMIN_SYSTEMS_PASSWORD'},
 {email:'soporte@grupomipan.com',name:'Antonio Ismael González Aparicio',roleId:'TECH',mustChangePassword:true,passwordKey:'TECH_SUPPORT_PASSWORD'},
] as const;
const provisioningSchema=z.object({version:z.literal(2),accounts:z.array(z.object({email:z.email(),passwordHash:z.string().regex(/^\$2[aby]\$12\$[./A-Za-z0-9]{53}$/)})).length(2)});
export async function initialize(forceProvisioning=false){
 // A normal launch must not change existing accounts, credentials, or catalogs.
 if(!forceProvisioning&&await db.user.count()>0)return;
 const rules={ADMIN:['read','write','admin','audit'],TECH:['read','write'],AUDITOR:['read','audit']};
 for(const [id,permissions] of Object.entries(rules)){for(const p of permissions)await db.permission.upsert({where:{id:p},create:{id:p},update:{}});const name=id==='ADMIN'?'Superadministrador':id==='TECH'?'Técnico de Sistemas':'Supervisor/Auditor';await db.role.upsert({where:{id},create:{id,name,permissions:{connect:permissions.map(id=>({id}))}},update:{name}});}
 for(const name of ['Ejidos','San Pablo','Cuautitlán','Eje 8'])await db.branch.upsert({where:{name},create:{name},update:{}});
 for(const [i,name] of types.entries())await db.serviceType.upsert({where:{id:String(i+1)},create:{id:String(i+1),name},update:{}});
 const file=path.resolve(process.env.INITIAL_ACCOUNTS_FILE||'cuentas-iniciales.json');
 const contents=await fs.readFile(file,'utf8').catch((e:any)=>{if(e.code==='ENOENT'&&!process.env.INITIAL_ACCOUNTS_FILE&&!forceProvisioning)return null;throw new Error('No se pudo leer el archivo protegido de cuentas iniciales');});
 const provision=contents?provisioningSchema.parse(JSON.parse(contents)):null;
 if(provision&&initialProfiles.some(p=>!provision.accounts.some(a=>a.email===p.email)))throw new Error('El archivo de cuentas no corresponde a los perfiles iniciales');
 if(forceProvisioning&&!provision)throw new Error('Para aplicar credenciales se requiere el archivo protegido de cuentas iniciales');
 const marker=contents?'initial-profiles-v2:'+sha(contents):null;
 await db.$transaction(async tx=>{
  const apply=!!provision&&forceProvisioning;
  for(const profile of initialProfiles){
   let existing=await tx.user.findUnique({where:{email:profile.email}});
   if(apply&&profile.roleId==='TECH'){
    const legacy=await tx.user.findUnique({where:{email:'soporte@grupomipan.co'}});
    if(legacy&&!existing){existing=await tx.user.update({where:{id:legacy.id},data:{email:profile.email}});await tx.auditLog.create({data:{actor:'initialization',action:'INITIAL_EMAIL_CORRECTED',entity:legacy.id,details:{from:legacy.email,to:profile.email}}});}
    else if(legacy){await tx.user.update({where:{id:legacy.id},data:{active:false,roleId:'TECH'}});await tx.session.deleteMany({where:{userId:legacy.id}});await tx.accountToken.deleteMany({where:{userId:legacy.id}});await tx.auditLog.create({data:{actor:'initialization',action:'LEGACY_SUPPORT_DISABLED',entity:legacy.id,details:{replacement:profile.email}}});}
   }
   if(existing&&!apply)continue;
   const supplied=provision?.accounts.find(a=>a.email===profile.email)?.passwordHash;
   const password=process.env[profile.passwordKey]||(profile.roleId==='TECH'?process.env.ADMIN_SUPPORT_PASSWORD:undefined);
   if(!supplied&&(!password||password.length<10))throw new Error(`${profile.passwordKey}: configura la contraseña inicial o importa el archivo protegido`);
   const data={email:profile.email,name:profile.name,roleId:profile.roleId,mustChangePassword:profile.mustChangePassword,passwordHash:supplied||await bcrypt.hash(password!,12),active:true,failures:0,lockedUntil:null};
   const user=existing?await tx.user.update({where:{id:existing.id},data}):await tx.user.create({data});
   if(existing){await tx.session.deleteMany({where:{userId:user.id}});await tx.accountToken.deleteMany({where:{userId:user.id}});}
   await tx.auditLog.create({data:{actor:'initialization',action:existing?'INITIAL_PROFILE_APPLIED':'USER_CREATED',entity:user.id,details:{email:profile.email,name:profile.name,roleId:profile.roleId,mustChangePassword:profile.mustChangePassword}}});
  }
  if(apply)await tx.appSetting.upsert({where:{key:marker!},create:{key:marker!,value:{appliedAt:new Date().toISOString()}},update:{value:{appliedAt:new Date().toISOString()}}});
 },{timeout:30000});
}
if(/[/\\]init\.(ts|js)$/.test(process.argv[1]||''))initialize(process.argv.includes('--apply-provisioning')).then(()=>console.log('Perfiles iniciales configurados: superadministrador y técnico.')).catch(()=>{console.error('No se pudieron inicializar los perfiles. Revisa conexión y configuración protegida.');process.exitCode=1;}).finally(()=>db.$disconnect());
