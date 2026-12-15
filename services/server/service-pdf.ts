import PDFDocument from 'pdfkit';

const navy='#173454',ink='#23364a',muted='#65788c',line='#dce4ec';
const date=(v:any)=>v?new Date(v).toLocaleString('es-MX',{timeZone:'America/Mexico_City'}):'Sin registrar';
const text=(v:any)=>v===undefined||v===null||String(v).trim()===''?'No registrado':String(v);
const dateOnly=(v:string)=>v?.split('-').reverse().join('/')||'No registrada';
export function createServicePdf(title='Hoja de servicio de Sistemas'){
 return new PDFDocument({size:'LETTER',margin:40,bufferPages:true,autoFirstPage:false,info:{Title:title,Author:'Grupo Mi Pan · Departamento de Sistemas'}});
}
export function writeServiceSheet(doc:PDFKit.PDFDocument,s:any,signature:any,version:any,{report=false}:{report?:boolean}={}){
 const d=s.details||{},left=40,width=532,bottom=720;let y=0,part=0,sectionNumber=0;
 const header=()=>{
  doc.addPage();part++;
  doc.rect(0,0,612,9).fill(navy);
  if(s.logo)doc.image(Buffer.from(s.logo.split(',')[1],'base64'),40,25,{fit:[74,74],align:'center',valign:'center'});
  doc.fillColor(navy).font('Helvetica-Bold').fontSize(20).text('Grupo Mi Pan',129,29,{lineBreak:false});
  doc.font('Helvetica').fontSize(9).fillColor(muted).text('PANADERÍA Y PASTELERÍA · DEPARTAMENTO DE SISTEMAS',129,55,{lineBreak:false});
  doc.font('Helvetica-Bold').fontSize(13).fillColor(ink).text('HOJA DE SERVICIO TÉCNICO',129,76,{lineBreak:false});
  doc.font('Helvetica').fontSize(9).fillColor(muted).text(`${s.folio}  |  Versión ${version.revision}  |  ${part>1?'Continuación':signature?'Servicio firmado':'Pendiente de firma'}`,40,108,{lineBreak:false});
  doc.moveTo(40,124).lineTo(572,124).strokeColor(line).lineWidth(1).stroke();y=138;
 };
 const room=(height:number)=>{if(y+height>bottom)header();};
 const lines=(value:any,size=10,w=width)=>{
  doc.font('Helvetica').fontSize(size);const result:string[]=[];
  for(const p of text(value).replaceAll('\r','').split('\n')){
   let row='';for(const word of p.split(/\s+/)){
    if(doc.widthOfString(row?row+' '+word:word)<=w){row=row?row+' '+word:word;continue;}
    if(row){result.push(row);row='';}
    let fragment='';for(const ch of word){if(doc.widthOfString(fragment+ch)>w){result.push(fragment);fragment='';}fragment+=ch;}row=fragment;
   }result.push(row);
  }return result;
 };
 const section=(n:string,title:string)=>{
  room(60);doc.roundedRect(left,y,width,25,3).fill('#eaf0f6');
  doc.font('Helvetica-Bold').fontSize(10).fillColor(navy).text(`${String(++sectionNumber).padStart(2,'0')}   ${title.toUpperCase()}`,left+10,y+8,{lineBreak:false});y+=35;
 };
 const paragraph=(label:string,value:any)=>{
  room(38);doc.font('Helvetica-Bold').fontSize(9).fillColor(navy).text(label,left,y,{lineBreak:false});y+=15;
  for(const row of lines(value)){room(15);doc.font('Helvetica').fontSize(10).fillColor(ink).text(row,left,y,{lineBreak:false});y+=14;}y+=10;
 };
 const fields=(pairs:any[],cols=3)=>{
  const cell=(width-16*(cols-1))/cols;
  for(let i=0;i<pairs.length;i+=cols){
   const row=pairs.slice(i,i+cols),wrapped=row.map(([,v]:any)=>lines(v,9.5,cell));
   const height=20+Math.max(...wrapped.map(v=>v.length))*12;
   if(height>bottom-150){for(const [label,value]of row)paragraph(label,value);continue;}
   room(height+8);
   row.forEach(([label]:any,j:number)=>{
    const x=left+j*(cell+16);doc.font('Helvetica-Bold').fontSize(8).fillColor(muted).text(label.toUpperCase(),x,y,{lineBreak:false});
    wrapped[j].forEach((value,k)=>doc.font('Helvetica').fontSize(9.5).fillColor(ink).text(value,x,y+15+k*12,{lineBreak:false}));
   });y+=height+8;
  }
 };
 header();
 if(report){doc.font('Helvetica-Bold').fontSize(8).fillColor(muted).text('COPIA DE CONSULTA · EL PDF FIRMADO ORIGINAL SE DESCARGA EN LA HOJA',left,y,{lineBreak:false});y+=21;}
 section('01','Identificación y atención');
 fields([['Fecha del servicio',dateOnly(s.serviceDate)],['Sucursal',s.branch?.name],['Folio / ticket Zoho',s.ticket||'Sin ticket'],['Hora de inicio',s.startTime],['Hora de término',s.endTime],['Tipo de servicio',s.type?.name],['Técnico responsable',s.technician?.name],['Usuario solicitante',s.requester],['Área / departamento',s.area],['Correo del solicitante',s.requesterEmail],['Estado',signature?'Firmado y concluido':s.status?.replaceAll('_',' ')]]);
 section('02','Identificación del equipo');
 fields([['Equipo / nombre',d.equipmentName],['Tipo de equipo',d.equipmentType],['Marca',d.brand],['Modelo',d.model],['Número de serie',d.serial],['Usuario responsable',d.responsible],['Ubicación',d.location]]);
 if(s.typeId==='3'){
  section('03','Traslado y validaciones');fields([['Ubicación anterior',d.oldLocation],['Nueva ubicación',d.newLocation],['Entrega',d.handover],['Recibe',d.receiver]],2);
  fields([['Energía',d.power?'Validada':'No validada'],['Red',d.network?'Validada':'No validada'],['Periféricos',d.peripherals?'Validados':'No validados'],['Funcionamiento',d.functional?'Validado':'No validado']],2);paragraph('Observaciones del traslado',d.moveNotes);
 }
 section(s.typeId==='3'?'04':'03','Reporte y diagnóstico');
 paragraph('Motivo de atención',d.reason);paragraph('Falla o solicitud reportada por el usuario',d.userReport);paragraph('Diagnóstico técnico',d.diagnosis);
 section('05','Actividades realizadas y materiales');
 (s.actions||[]).forEach((a:any,i:number)=>paragraph(`${String(i+1).padStart(2,'0')} · Actividad${a.minutes!=null?` · ${a.minutes} min`:''}`,a.description));
 if(!s.actions?.length)paragraph('Actividades','Sin actividades registradas');
 (s.materials||[]).forEach((m:any,i:number)=>paragraph(`Material o refacción ${i+1} · Cantidad ${m.quantity}`,m.description));
 if(!s.materials?.length)paragraph('Materiales / refacciones','No se registraron materiales ni refacciones');
 section('06','Pruebas, resultado y seguimiento');
 paragraph('Pruebas efectuadas y validaciones',d.tests);paragraph('Resultado del servicio',d.result);paragraph('Pendientes informados al receptor',d.pending||'Sin pendientes registrados');paragraph('Observaciones',d.observations||'Sin observaciones adicionales');paragraph('Recomendaciones',d.recommendations||'Sin recomendaciones adicionales');
 if(s.evidence?.length){
  room(s.evidence[0]?.image?435:120);section('07','Evidencias del servicio');
  for(const [i,e]of s.evidence.entries()){
   room(e.image?400:120);paragraph(`Evidencia ${i+1}`,e.name);
   if(e.image){doc.roundedRect(left,y,width,245,4).strokeColor(line).stroke();doc.image(Buffer.from(e.image.split(',')[1],'base64'),left+8,y+8,{fit:[width-16,229],align:'center',valign:'center'});y+=257;}
   if(e.attachment){doc.file(Buffer.from(e.attachment,'base64'),{name:`${s.folio}-${i+1}-${e.name}`,description:'Evidencia PDF del servicio'});paragraph('Archivo anexo','PDF incluido como archivo adjunto dentro de este documento.');}
   paragraph('SHA-256 del original',e.sha256);
  }
 }
 const acceptanceText=signature?.acceptance||s.acceptance;
 room(Math.min(582,35+25+lines(acceptanceText).length*14+235+60));
 section('08','Conformidad y firmas');paragraph('Confirmación de recepción',acceptanceText);
 // Keep both names and both images together; each image is fit inside its own
 // fixed box, with explicit coordinates and no dependence on PDFKit's cursor.
 room(235);const top=y,w=258,h=203;
 const signatureBox=(x:number,title:string,name:string,image:any,when:any,missing:string)=>{
  doc.roundedRect(x,top,w,h,5).lineWidth(.8).strokeColor(line).stroke();
  doc.font('Helvetica-Bold').fontSize(9).fillColor(navy).text(title,x+12,top+13,{lineBreak:false});
  if(image){const bytes=typeof image==='string'?Buffer.from(image.split(',')[1],'base64'):Buffer.from(image);doc.image(bytes,x+14,top+39,{fit:[230,90],align:'center',valign:'center'});}
  else doc.font('Helvetica').fontSize(10).fillColor(muted).text(missing,x+16,top+69,{width:226,align:'center'});
  doc.moveTo(x+13,top+138).lineTo(x+w-13,top+138).strokeColor(line).stroke();
  doc.font('Helvetica-Bold').fontSize(9).fillColor(ink).text(name||'Sin registrar',x+12,top+148,{width:234,height:28});
  doc.font('Helvetica').fontSize(8).fillColor(muted).text(when?date(when):'Fecha pendiente',x+12,top+181,{width:234,height:16});
 };
 signatureBox(left,'TÉCNICO QUE REALIZA EL SERVICIO',s.technician?.name,s.technicianSignature?.image,s.technicianSignature?.authorizedAt,'Firma del técnico no registrada en esta versión');
 signatureBox(left+274,'RECEPTOR QUE CONFIRMA EL SERVICIO',signature?.signer,signature?.image,signature?.signedAt,'Pendiente de firma del receptor');
 y=top+h+18;
 room(60);doc.font('Helvetica').fontSize(7.5).fillColor(muted).text('Fecha y hora de firma registradas por el servidor · America/Mexico_City',left,y,{lineBreak:false});y+=14;
 if(version.snapshotHash){for(const row of lines('SHA-256 del contenido: '+version.snapshotHash,7.5)){room(11);doc.fontSize(7.5).text(row,left,y,{lineBreak:false});y+=10;}}
 if(s.verification){room(20);doc.fontSize(9).fillColor(navy).text('Verificar integridad del documento original',left,y+4,{link:s.verification,underline:true,width:width,height:16});}
}
export function finishServicePdf(doc:PDFKit.PDFDocument){
 const pages=doc.bufferedPageRange();
 for(let i=0;i<pages.count;i++){
  doc.switchToPage(i);doc.moveTo(40,744).lineTo(572,744).strokeColor(line).lineWidth(.6).stroke();
  doc.font('Helvetica').fontSize(8).fillColor(muted).text('Grupo Mi Pan · Sistemas | Hoja de servicio',40,755,{lineBreak:false});
  doc.text(`Página ${i+1} de ${pages.count}`,480,755,{lineBreak:false});
 }doc.end();
}
export async function renderServicePdf(s:any,signature:any,version:any):Promise<Buffer>{
 const doc=createServicePdf(`Hoja de servicio ${s.folio}`),chunks:Buffer[]=[];
 const output=new Promise<Buffer>((resolve,reject)=>{doc.on('data',chunk=>chunks.push(chunk));doc.on('end',()=>resolve(Buffer.concat(chunks)));doc.on('error',reject);});
 writeServiceSheet(doc,s,signature,version);finishServicePdf(doc);return output;
}
