import {equipmentColumns,inventoryColumns,tiColumns,tiExportColumns} from '../shared/inventory-layout';
import {readSheet} from 'read-excel-file/universal';

self.onmessage=async(event:MessageEvent<ArrayBuffer>)=>{
 try{
  const data=await readSheet(new Blob([event.data]),1,{parseNumber:String});
  if(data.length>1001)throw new Error('El archivo admite hasta 1,000 equipos, más la fila de encabezados.');
  const header=data.find(row=>row.some(value=>value!==null&&String(value).trim()));
  const width=header?.[tiExportColumns.length-1]?tiExportColumns.length:header?.[tiColumns.length-1]?tiColumns.length:header?.[inventoryColumns.length-1]?inventoryColumns.length:equipmentColumns.length;
  const rows=data.map((row,i)=>{
   const cells=row.map((value,j)=>{
    if(value===null||value===undefined)return '';
    if(value instanceof Date)return value.toISOString().slice(0,10);
    if(typeof value!=='string'&&typeof value!=='number')throw new Error(`Fila ${i+1}, columna ${j+1}: usa texto para los datos del equipo.`);
    const string=String(value);
    if(string.length>1000)throw new Error(`Fila ${i+1}, columna ${j+1}: el contenido es demasiado largo.`);
    return string;
   });
   if(cells.slice(width).some(value=>value.trim()))throw new Error(`Fila ${i+1}: hay datos fuera de las columnas del layout.`);
   return Array.from({length:width},(_,j)=>cells[j]||'');
  });
  self.postMessage({rows});
 }catch(e){
  const message=e instanceof Error?e.message:'';
  self.postMessage({error:/^(El archivo admite|Fila )/.test(message)?message:'No se pudo leer el Excel. Abre el archivo, verifica que sea .xlsx y vuelve a guardarlo sin contraseña.'});
 }
};
