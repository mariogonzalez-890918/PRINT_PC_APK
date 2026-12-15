import writeXlsxFile from 'write-excel-file/node';
import {tiExportColumns,tiFields} from '../shared/inventory-layout.js';

type Item={id:string;name:string;active:boolean;details:unknown;branch:{name:string}};
const cell=(value:unknown)=>typeof value==='string'?value:'';
export async function inventoryWorkbook(items:Item[]){
 const rows=items.map(a=>{
  const d=(a.details||{}) as Record<string,unknown>;
  return [...tiFields.map(([key])=>key==='branch'?a.branch.name:key==='equipmentName'?a.name:key==='operatingState'&&!a.active?'Baja':d[key]),d.condition,'',a.id,d.retiredReason].map(cell);
 });
 const widths=tiExportColumns.map(label=>label==='ID del equipo'?39:label.includes('Notas')?45:24);
 const sheets=[
  {sheet:'Inventario TI',stickyRowsCount:1,showGridLines:false,columns:widths.map(width=>({width})),
   data:[
    tiExportColumns.map(value=>({type:String,value,fontWeight:'bold' as const,color:'#FFFFFF',backgroundColor:'#173454',height:26})),
    ...rows.map((row,i)=>row.map((value,j)=>({type:String,value,format:'@',backgroundColor:j===31?'#FFF1D2':i%2?'#F1F5F9':'#FFFFFF'})))
   ]},
  {sheet:'Instrucciones',columns:[{width:21},{width:92}],data:[
   ['Acción','Qué hacer'],
   ['Agregar','Escribe Agregar en Acción y deja vacío el ID del equipo en la fila nueva.'],
   ['Actualizar','Edita los datos de la ficha y escribe Actualizar. Conserva el ID del equipo.'],
   ['Baja','Escribe Baja en Acción y completa Motivo de baja. Conserva el ID del equipo.'],
   ['Sin cambios','Deja Acción en blanco. La ficha no se modificará.'],
   ['Condición','Nuevo, Posible upgrade u Obsoleto. Esta columna no cambia el estado Activo o Baja.'],
   ['Estado','Es una referencia del sistema. Para retirar un equipo, usa la acción Baja.'],
   ['Importar','Sube este mismo archivo .xlsx y revisa el resultado antes de aplicar.'],
   ['Serie','Conserva las series como texto cuando tengan ceros iniciales.']
  ]}
 ];
 return writeXlsxFile(sheets).toBuffer();
}
