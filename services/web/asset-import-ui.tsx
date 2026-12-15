import {readEquipmentWorkbook} from './asset-xlsx';
import React,{useState} from 'react';

export function AssetImport({api,act,notice,reload,branches,inventoryFilter}:any){
 const [busy,setBusy]=useState(false),[file,setFile]=useState<File|null>(null);
 const [preview,setPreview]=useState<any>(null),[source,setSource]=useState<{csv:string}|{rows:string[][]}|null>(null);
 const run=(commit:boolean)=>{
  setBusy(true);
  void act(async()=>{
   let payload=source;
   if(!commit){
    if(!file)throw new Error('Selecciona el archivo de equipos.');
    if(/\.xlsx$/i.test(file.name))payload={rows:await readEquipmentWorkbook(file)};
    else if(/\.csv$/i.test(file.name)&&file.size<=300000)payload={csv:await file.text()};
    else throw new Error('Selecciona un Excel .xlsx o un CSV de hasta 300 KB.');
   }
   if(!payload)throw new Error('Revisa el archivo antes de importar.');
   if(JSON.stringify(payload).length>1_000_000)throw new Error('El archivo contiene demasiado texto. Divide los equipos en dos archivos.');
   const result=await api('/assets/import','POST',{...payload,commit});
   if(commit){
    setPreview(null);setSource(null);await reload();notice(`${result.saved} equipos registrados, ${result.summary.areas} áreas completadas, ${result.summary.updated||0} actualizados y ${result.summary.retired||0} bajas. ${result.summary.existing} filas ya existían y se omitieron.`);
   }else{setSource(payload);setPreview(result);}
  }).finally(()=>setBusy(false));
 };
 const downloadInventory=()=>{
  const query=new URLSearchParams(Object.entries(inventoryFilter||{}).filter(([,v])=>!!v) as [string,string][]);
  setBusy(true);void act(async()=>{
   const response=await fetch('/servicios/api/assets/inventory.xlsx?'+query);
   if(!response.ok)throw new Error((await response.json()).error||'No se pudo descargar el inventario.');
   const url=URL.createObjectURL(await response.blob());
   const link=document.createElement('a');link.href=url;link.download='Inventario-Equipos-Mi-Pan.xlsx';link.click();setTimeout(()=>URL.revokeObjectURL(url),10000);
  }).finally(()=>setBusy(false));
 };
 return <section className="card">
  <h2>Carga masiva de equipos</h2>
  <p>Una fila por equipo. Sustituye las filas de ejemplo, conserva los encabezados y sube el Excel .xlsx directamente. También se admite CSV. Sucursal, área y equipo son obligatorios.</p>
  <div className="toolbar"><a className="button" href="/servicios/api/assets/layout.xlsx" download>Descargar plantilla de Excel (.xlsx)</a><button type="button" disabled={busy} onClick={downloadInventory}>Descargar inventario actual</button></div><p>Se admite el Excel Inventario TI de 30 columnas: se revisan SKU, ID patrimonial y serie para agregar o actualizar. Solo se importa su primera hoja de inventario. En la plantilla y en el inventario descargado, marca Agregar, Actualizar o Baja en Acción; sin acción no hay cambios. La descarga aplica los filtros de sucursal y área.</p>
  <details><summary>Sucursales que puedes usar en el archivo</summary><p>{branches.filter((b:any)=>b.active).map((b:any)=>b.name).join(' · ')}</p></details>
  <label className="field"><span>Archivo de equipos (hasta 1,000 filas)</span><input type="file" accept=".xlsx,.csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv" disabled={busy} onChange={e=>{setFile(e.target.files?.[0]||null);setPreview(null);setSource(null);}}/></label>
  <button type="button" disabled={busy||!file} onClick={()=>{setPreview(null);run(false);}}>Revisar archivo</button>
  {preview&&<>
   <p aria-live="polite"><strong>{preview.summary.new}</strong> nuevos · <strong>{preview.summary.areas}</strong> áreas por completar · <strong>{preview.summary.existing}</strong> existentes · <strong>{preview.summary.errors}</strong> con errores{preview.summary.updated!==undefined&&<> · {preview.summary.updated} actualizaciones · {preview.summary.retired} bajas · {preview.summary.ignored} sin acción</>}</p>
   <div className="table-wrap" style={{maxHeight:340,overflow:'auto'}}><table><thead><tr><th>Fila</th><th>Sucursal</th><th>Área</th><th>Equipo</th><th>Resultado</th></tr></thead><tbody>
   {preview.rows.map((r:any)=><tr key={r.line}><td>{r.line}</td><td>{r.sucursal}</td><td>{r.area}</td><td>{r.name}</td><td>{r.message}</td></tr>)}
   </tbody></table></div>
   <button type="button" className="primary" disabled={busy||preview.summary.errors>0||!(preview.summary.new+preview.summary.areas+(preview.summary.updated||0)+(preview.summary.retired||0))} onClick={()=>run(true)}>Aplicar importación</button>
  </>}
 </section>;
}

export function RetireAsset({asset,list,api,act,notice,done}:any){
 const [reason,setReason]=useState(''),[replacementId,setReplacementId]=useState(''),[busy,setBusy]=useState(false);
 return <section className="card"><h3>Dar de baja: {asset.name}</h3><p>La ficha y las hojas anteriores se conservan. El equipo dejará de estar disponible en nuevas hojas.</p>
  <form onSubmit={e=>{e.preventDefault();setBusy(true);void act(async()=>{
   await api(`/assets/${asset.id}/retire`,'POST',{reason,replacementId:replacementId||null});await done();notice('Baja registrada.');
  }).finally(()=>setBusy(false));}}>
   <label className="field"><span>Motivo de la baja</span><input required minLength={3} maxLength={500} value={reason} onChange={e=>setReason(e.target.value)}/></label>
   <label className="field"><span>Equipo sustituto (opcional)</span><select value={replacementId} onChange={e=>setReplacementId(e.target.value)}><option value="">Sin sustituto</option>{list.filter((a:any)=>a.active&&a.id!==asset.id&&a.branchId===asset.branchId).map((a:any)=><option value={a.id} key={a.id}>{[a.name,a.details?.serial,a.details?.area].filter(Boolean).join(' · ')}</option>)}</select></label>
   <button className="primary" disabled={busy}>Confirmar baja</button>
  </form>
 </section>;
}
