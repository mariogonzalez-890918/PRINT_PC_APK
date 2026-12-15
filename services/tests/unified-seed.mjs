// Entirely synthetic fixture. The random test password arrives through stdin, never a command line.
import fs from 'node:fs/promises';
import path from 'node:path';
import {randomBytes,randomUUID,createHash,createCipheriv} from 'node:crypto';
import {DatabaseSync} from 'node:sqlite';
import bcrypt from 'bcryptjs';
let input='';for await(const chunk of process.stdin)input+=chunk;
const {home,password}=JSON.parse(input),data=path.join(home,'data'),encryptionKey=randomBytes(32);await fs.mkdir(data,{recursive:true});await fs.writeFile(path.join(data,'.clave-servidor'),encryptionKey);
const db=new DatabaseSync(path.join(data,'servicios.sqlite'));db.exec(await fs.readFile('portable/schema.sql','utf8'));db.exec('PRAGMA user_version=1; PRAGMA foreign_keys=ON;');
const id=()=>randomUUID(),ids={user:id(),branch:id(),asset:id(),second:id(),service:id(),version:id(),request:id(),signature:id(),evidence:id()};
function insert(table,row){const keys=Object.keys(row);db.prepare('INSERT INTO "'+table+'" ('+keys.map(k=>'"'+k+'"').join(',')+') VALUES ('+keys.map(()=>'?').join(',')+')').run(...Object.values(row));}
const hash=b=>createHash('sha256').update(b).digest('hex'),now=Date.now();
insert('Role',{id:'ADMIN',name:'Administrador'});insert('Role',{id:'TECH',name:'Técnico'});insert('Role',{id:'AUDITOR',name:'Auditor'});
insert('User',{id:ids.user,email:'migration@example.test',name:'Técnico de prueba',passwordHash:await bcrypt.hash(password,12),roleId:'ADMIN',mustChangePassword:0});
insert('Branch',{id:ids.branch,name:'EJIDOS'});insert('ServiceType',{id:'1',name:'Mantenimiento preventivo'});
for(const [key,name,serial] of [['asset','PC histórica','ORIGINAL-1'],['second','PC destino','DESTINO-2']])insert('Asset',{id:ids[key],inventory:'PAT-'+key,name,details:JSON.stringify({serial,area:'TI'}),branchId:ids.branch});
insert('ServiceOrder',{id:ids.service,folio:'SIS-2026-000051',updatedAt:now,serviceDate:'2026-12-01',startTime:'09:00',endTime:'10:00',branchId:ids.branch,technicianId:ids.user,typeId:'1',assetId:ids.asset,requester:'Solicitante de prueba',requesterEmail:'test@example.test',area:'TI',ticket:'T-51',ticketId:'',ticketUrl:'',status:'CONCLUIDO',details:JSON.stringify({equipmentName:'PC histórica',diagnosis:'Diagnóstico histórico',result:'Operativo'})});
const pdf=Buffer.from('%PDF-1.4\nDocumento histórico de prueba, bytes inmutables\n%%EOF');await fs.mkdir(path.join(data,'documents'));await fs.writeFile(path.join(data,'documents','original.pdf'),pdf);
const snapshot=JSON.stringify({historic:true,equipment:'PC histórica'});insert('DocumentVersion',{id:ids.version,serviceId:ids.service,revision:1,snapshot,snapshotHash:hash(snapshot),verificationHash:hash('verification'),pdfPath:'documents/original.pdf',pdfHash:hash(pdf),state:'LISTO'});
insert('SignatureRequest',{id:ids.request,tokenHash:hash('request'),serviceId:ids.service,versionId:ids.version,expiresAt:now+86400000,usedAt:now});
insert('Signature',{id:ids.signature,requestId:ids.request,versionId:ids.version,signer:'Receptor de prueba',acceptance:'Aceptación histórica',image:Buffer.from('firma histórica cifrada'),vectors:'[]'});
await fs.mkdir(path.join(data,'evidence'));const evidence=Buffer.from('evidencia histórica');await fs.writeFile(path.join(data,'evidence','historical.bin'),evidence);
insert('ServiceEvidence',{id:ids.evidence,serviceId:ids.service,name:'Evidencia histórica',mime:'application/octet-stream',path:'evidence/historical.bin',sha256:hash(evidence)});
insert('FolioCounter',{year:2026,value:51});insert('AuditLog',{id:id(),actor:ids.user,action:'HISTORICAL',entity:ids.service,details:'{}'});
const iv=randomBytes(12),cipher=createCipheriv('aes-256-gcm',encryptionKey,iv),encrypted=Buffer.concat([iv,cipher.update(Buffer.from('dato cifrado de prueba')),cipher.final(),cipher.getAuthTag()]).toString('base64');
insert('AppSetting',{key:'key-check-fixture',value:JSON.stringify({cipher:encrypted})});db.close();
console.log(JSON.stringify(ids));
