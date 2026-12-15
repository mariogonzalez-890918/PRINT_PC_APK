import {inventoryWorkbook} from './inventory-export.js';
import {equipmentColumns,inventoryColumns,equipmentConditions,tiColumns,tiExportColumns,tiDetailKeys} from '../shared/inventory-layout.js';
import {exampleCsv,runAssetImport} from './asset-import.js';
import {Router} from 'express';
import {randomUUID} from 'node:crypto';
import {z} from 'zod';
import {roles} from './auth.js';
import {catalogEquipment,equipmentKeys} from './equipment-catalog.js';
import {db,fail} from './core.js';

export const assetRouter=Router();
assetRouter.use(roles('ADMIN','TECH'));
assetRouter.get('/',async(req,res)=>res.json(await db.asset.findMany({
 where:req.user!.roleId==='ADMIN'?{}:{active:true,branch:{active:true}},
 include:{branch:true},orderBy:[{name:'asc'},{id:'asc'}]
})));
assetRouter.get('/inventory.xlsx',async(req,res)=>{
 const filter=z.object({branch:z.uuid().optional(),area:z.string().max(200).optional()}).parse(req.query);
 const assets=await db.asset.findMany({where:{
  ...(req.user!.roleId==='ADMIN'?{}:{active:true,branch:{active:true}}),
  ...(filter.branch?{branchId:filter.branch}:{})
 },include:{branch:true},orderBy:[{branch:{name:'asc'}},{name:'asc'},{id:'asc'}]});
 const items=assets.filter(a=>!filter.area||(a.details as Record<string,string>)?.area===filter.area);
 if(items.length>1000)fail('El inventario supera 1,000 equipos para un archivo. Filtra por sucursal o área y descarga por partes.',400);
 res.type('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet').attachment('Inventario-Equipos-Mi-Pan.xlsx').send(await inventoryWorkbook(items));
});
assetRouter.get('/layout.csv',(_req,res)=>res.type('text/csv').attachment('Layout-Equipos-Mi-Pan.csv').send(exampleCsv));
assetRouter.get('/layout.xlsx',async(_req,res)=>res.type('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet').attachment('Layout-Inventario-TI.xlsx').send(await inventoryWorkbook([])));
assetRouter.post('/import',async(req,res)=>{
 const {csv,rows,commit}=z.object({
  csv:z.string().min(1).max(300000).optional(),
  rows:z.array(z.array(z.string().max(1000)).refine(c=>[equipmentColumns.length,inventoryColumns.length,tiColumns.length,tiExportColumns.length].includes(c.length))).min(1).max(1001).optional(),
  commit:z.boolean().default(false)
 }).refine(b=>!!b.csv!==!!b.rows,'Adjunta un archivo Excel o CSV.').parse(req.body);
 try{res.json(await runAssetImport(rows??csv!,commit,req.user!));}
 catch(e:any){if(['P2002','P2034'].includes(e?.code))fail('El catálogo cambió durante la carga. Vuelve a revisar el archivo antes de importar.',409);throw e;}
});
assetRouter.post('/:id/retire',roles('ADMIN'),async(req,res)=>{
 const id=z.uuid().parse(req.params.id),body=z.object({reason:z.string().trim().min(3).max(500),replacementId:z.uuid().nullable().default(null)}).parse(req.body);
 await db.$transaction(async tx=>{
  const old=await tx.asset.findUnique({where:{id}});
  if(!old?.active)fail('Este equipo no está activo.',409);
  let replacementName='';
  if(body.replacementId){
   const replacement=await tx.asset.findUnique({where:{id:body.replacementId}});
   if(!replacement?.active||replacement.id===id||replacement.branchId!==old.branchId)fail('Elige otro equipo activo de la misma sucursal.',409);
   replacementName=replacement.name;
  }
  const changed=await tx.asset.updateMany({where:{id,active:true},data:{active:false,details:{...(old.details as Record<string,string>),retiredReason:body.reason,replacementId:body.replacementId||'',replacementName,retiredAt:new Date().toISOString()}}});
  if(!changed.count)fail('El equipo ya fue dado de baja.',409);
  await tx.auditLog.create({data:{actor:req.user!.id,entity:id,action:'ASSET_RETIRED',details:{...body,replacementName}}});
 });
 res.json({ok:true});
});
assetRouter.post('/',async(req,res)=>{
 const body=z.object({name:z.string().trim().min(2,'Escribe el nombre del equipo').max(2000),branchId:z.string().uuid(),
  reuse:z.boolean().default(false),details:z.object({...Object.fromEntries([...equipmentKeys,...tiDetailKeys].map(key=>[key,z.string().trim().max(12000).default('')])),condition:z.enum(equipmentConditions).or(z.literal('')).default('')})}).parse(req.body);
 const asset=await db.$transaction(async tx=>{
  if(!(await tx.branch.findUnique({where:{id:body.branchId}}))?.active)fail('Selecciona una sucursal activa');
  const {reuse,...fields}=body;
  if(reuse){const id=await catalogEquipment(tx,fields.branchId,{...fields.details,equipmentName:fields.name},req.user!.id);if(!id)fail('Hay equipos con datos similares o inactivos. Selecciona el correcto en Equipos o distingue el registro con su número de serie.',409);return tx.asset.findUniqueOrThrow({where:{id},include:{branch:true}});}
  const item=await tx.asset.create({data:{...fields,inventory:'EQ-'+randomUUID()}});
  await tx.auditLog.create({data:{actor:req.user!.id,entity:item.id,action:'ASSET_CREATED',details:{name:item.name,branchId:item.branchId}}});
  return item;
 });res.status(201).json(asset);
});
