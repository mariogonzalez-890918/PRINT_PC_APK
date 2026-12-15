import {equipmentColumns,inventoryColumns,tiColumns,tiExportColumns,tiFields} from '../shared/inventory-layout.js';
export const columns=equipmentColumns;
const examples=[
 ['Ejidos','Sistemas','Laptop de soporte','Laptop','Dell','Latitude 5450','EJEMPLO-001','Soporte TI','Mesa de soporte'],
 ['San Pablo','Administración','Impresora de oficina','Impresora','HP','LaserJet Pro','EJEMPLO-002','','Oficina administrativa'],
 ['Cuautitlán','Producción','Terminal de producción','Terminal','','','EJEMPLO-003','','Línea 1']
];
export const exampleCsv='\ufeff'+[columns,...examples].map(row=>row.join(';')).join('\r\n')+'\r\n';
export const normalizeCell=(s:unknown)=>String(s??'').trim().normalize('NFKD').replace(/\p{M}/gu,'').toLocaleLowerCase('es-MX').replace(/\s+/g,' ');
const headerKey=(s:string)=>normalizeCell(s).normalize('NFD').replace(/\p{M}/gu,'');

export function parseAssetCsv(input:string){
 const csv=input.replace(/^\ufeff/,'').replace(/\r\n?/g,'\n').replace(/^sep=[;,]\n/i,'');
 const delimiter=csv.split('\n',1)[0].includes(';')?';':',';
 const records:{line:number;cells:string[]}[]=[];
 let line=1,start=1,cells:string[]=[],field='',quoted=false,closed=false;
 const cell=()=>{cells.push(field.trim());field='';closed=false;};
 const row=()=>{cell();if(cells.some(Boolean))records.push({line:start,cells});cells=[];start=line+1;};
 for(let i=0;i<csv.length;i++){
  const c=csv[i];
  if(quoted){
   if(c==='"'){if(csv[i+1]==='"'){field+='"';i++;}else{quoted=false;closed=true;}}
   else{field+=c;if(c==='\n')line++;}
  }else if(c===delimiter)cell();
  else if(c==='\n'){row();line++;}
  else if(c==='"'&&!field&&!closed)quoted=true;
  else if(c==='"'||(closed&&c!==' '))throw new Error(`Fila ${line}: comillas inválidas en el CSV.`);
  else if(!closed)field+=c;
 }
 if(quoted)throw new Error(`Fila ${start}: falta cerrar las comillas.`);
 if(field||closed||cells.length)row();
 return validateRecords(records);
}
export function parseAssetRows(rows:string[][]){
 return validateRecords(rows.map((cells,i)=>({line:i+1,cells:cells.map(v=>v.trim())})).filter(row=>row.cells.some(Boolean)));
}
function validateRecords(records:{line:number;cells:string[]}[]){
 const header=records.shift()?.cells.map(headerKey)||[];
 const ti=[tiColumns,tiExportColumns].find(layout=>header.length===layout.length&&header.every((c,i)=>c===headerKey(layout[i])));
 if(ti){
  if(!records.length||records.length>1000)throw new Error('El archivo debe tener entre 1 y 1,000 equipos.');
  return records.map(row=>{
   if(row.cells.length!==ti.length)throw new Error(`Fila ${row.line}: conserva todas las columnas del inventario TI.`);
   const d=Object.fromEntries(tiFields.map(([key],i)=>[key,row.cells[i]||'']));
   return {line:row.line,autoMatch:ti===tiColumns,details:d,cells:[d.branch,d.area,d.equipmentName,d.equipmentType,d.brand,d.model,d.serial,d.responsible,d.location,row.cells[30]||'',ti===tiColumns?'Agregar':row.cells[31]||'',row.cells[32]||'',row.cells[33]||'',d.operatingState]};
  });
 }
 const layout=header.length===inventoryColumns.length?inventoryColumns:columns;
 if(header.length!==layout.length||header.some((c,i)=>c!==headerKey(layout[i])))throw new Error('Los encabezados no coinciden. Descarga el ejemplo y conserva el orden de sus columnas.');
 if(!records.length||records.length>1000)throw new Error('El archivo debe tener entre 1 y 1,000 equipos.');
 if(layout===inventoryColumns&&records.some(row=>row.cells.length!==inventoryColumns.length))throw new Error('Conserva todas las columnas del inventario.');
 return records.map(row=>({...row,details:undefined as Record<string,string>|undefined,autoMatch:false}));
}
