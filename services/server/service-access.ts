import bcrypt from 'bcryptjs';
import {z} from 'zod';
import {isIP} from 'node:net';
import {db,fail} from './core.js';
import {newAccountPassword} from './account-password.js';
import {clearServiceLoginLimit} from './auth.js';

export async function accessStatus(){
 const users=await db.user.findMany({orderBy:{email:'asc'},select:{email:true,name:true,roleId:true,active:true,lockedUntil:true,failures:true}});
 return {users:users.map(u=>({...u,blocked:!!u.lockedUntil&&u.lockedUntil>new Date()}))};
}
export const accessRecoverySchema=z.object({serverId:z.uuid(),email:z.email(),actor:z.email(),clientIp:z.string().refine(v=>isIP(v)!==0),action:z.enum(['unlock','reset']),password:z.string().max(256).optional(),confirm:z.literal(true)});
export async function recoverAccess(input:unknown){
 const b=accessRecoverySchema.parse(input),email=b.email.trim().toLowerCase();
 const user=await db.user.findUnique({where:{email}});if(!user)fail('Ese correo no existe en las cuentas migradas de Servicios. Selecciona una cuenta de la lista.',404);
 if(!user.active)fail('La cuenta está desactivada. No se reactiva desde la recuperación de acceso.',409);
 const hash=b.action==='reset'?await bcrypt.hash(newAccountPassword.parse(b.password),12):null;
 const forceChange=hash!==null&&b.actor.toLowerCase()!==email;
 await db.$transaction(async tx=>{
  const changed=await tx.user.updateMany({where:{id:user.id,passwordHash:user.passwordHash,active:true},data:{failures:0,lockedUntil:null,...(hash?{passwordHash:hash,mustChangePassword:forceChange}:{})}});
  if(!changed.count)fail('La cuenta cambió durante la recuperación. Actualiza el estado y vuelve a revisar.',409);
  if(hash){await tx.session.deleteMany({where:{userId:user.id}});await tx.accountToken.deleteMany({where:{userId:user.id}});}
  await tx.auditLog.create({data:{actor:'PRINTER-TAB:'+b.actor,action:hash?'SERVICE_PASSWORD_RECOVERED':'SERVICE_ACCOUNT_UNLOCKED',entity:user.id,details:{email,rolePreserved:user.roleId,passwordChanged:!!hash,sessionsRevoked:!!hash}}});
 });
 await clearServiceLoginLimit(b.clientIp);
 return {ok:true,email,passwordChanged:!!hash,mustChangePassword:forceChange,message:hash?'Contraseña de Servicios actualizada y cuenta desbloqueada. Entra con la nueva contraseña.':'Cuenta de Servicios desbloqueada. Entra con su contraseña anterior.'};
}
