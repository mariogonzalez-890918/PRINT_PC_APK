import type {Response} from 'express';
import {createServicePdf,writeServiceSheet,finishServicePdf} from './service-pdf.js';
export function reportPdf(rows:any[],res:Response,logo:string|null){
 const doc=createServicePdf('Hojas de servicio detalladas · Grupo Mi Pan');
 res.type('pdf').attachment('hojas-de-servicio-detalladas.pdf');doc.pipe(res);
 for(const s of rows){
  const v=s.versions?.find((v:any)=>v.revision===s.revision);
  const snapshot=v?.snapshot||s;
  writeServiceSheet(doc,{...snapshot,logo:snapshot.logo||logo},v?.signature,{revision:s.revision,snapshotHash:v?.snapshotHash},{report:true});
 }
 if(!rows.length){doc.addPage();if(logo)doc.image(Buffer.from(logo.split(',')[1],'base64'),40,30,{fit:[65,65]});doc.fontSize(20).text('Grupo Mi Pan',125,40);doc.fontSize(11).text('No hay servicios con los filtros seleccionados.',40,135);}
 finishServicePdf(doc);
}
