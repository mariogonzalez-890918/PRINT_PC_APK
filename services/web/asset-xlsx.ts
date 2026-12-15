export async function readEquipmentWorkbook(file:File):Promise<string[][]>{
 if(!file.size||file.size>2_000_000)throw new Error('Selecciona un archivo Excel de hasta 2 MB.');
 const bytes=await file.arrayBuffer();
 return new Promise((resolve,reject)=>{
  const worker=new Worker(new URL('./asset-xlsx.worker.ts',import.meta.url),{type:'module'});
  const timer=setTimeout(()=>finish(()=>reject(new Error('El Excel tardó demasiado en abrir. Copia solo los datos a una plantilla nueva e intenta otra vez.'))),15000);
  function finish(done:()=>void){clearTimeout(timer);worker.terminate();done();}
  worker.onerror=()=>finish(()=>reject(new Error('No se pudo abrir el archivo Excel.')));
  worker.onmessage=({data})=>finish(()=>{
   if(data.error)reject(new Error(data.error));
   else resolve(data.rows);
  });
  worker.postMessage(bytes,[bytes]);
 });
}
