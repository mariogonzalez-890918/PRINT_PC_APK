import React,{useState} from 'react';
const outcomes:Record<string,string>={CONFIRMADO:'Servicio confirmado',OBSERVADO:'Con observaciones'};
export function ServiceReview({service,user,api,act,reload,notice}:any){
 const [result,setResult]=useState(''),[note,setNote]=useState(''),[busy,setBusy]=useState(false);
 const reviews=service.reviews||[];
 const version=service.versions.find((v:any)=>v.revision===service.revision&&v.state==='LISTO'&&v.signature);
 const current=service.status==='CONCLUIDO'&&version;
 const latest=current&&reviews.find((r:any)=>r.versionId===version.id);
 return <section className="card"><h2>Validación de auditoría</h2>
  <p>{latest?`Versión ${version.revision}: ${outcomes[latest.result]}`:current?'La versión firmada vigente está pendiente de validación.':'La validación está disponible cuando la hoja vigente esté concluida y tenga un PDF firmado.'}</p>
  {current&&user.roleId==='AUDITOR'&&<form onSubmit={e=>{e.preventDefault();setBusy(true);void act(async()=>{
   await api(`/services/${service.id}/reviews`,'POST',{versionId:version.id,result,note});setResult('');setNote('');notice('Revisión de auditoría registrada.');await reload();
  }).finally(()=>setBusy(false));}}>
   <p>Revisa el PDF firmado, las evidencias y la confirmación del receptor antes de registrar tu conclusión.</p>
   <label className="field"><span>Resultado de la revisión</span><select required value={result} onChange={e=>setResult(e.target.value)}><option value="">Selecciona un resultado</option>{Object.entries(outcomes).map(([key,label])=><option key={key} value={key}>{label}</option>)}</select></label>
   <label className="field"><span>Cómo lo verificaste / observaciones</span><textarea required minLength={5} maxLength={1000} rows={3} value={note} onChange={e=>setNote(e.target.value)}/></label>
   <button className="primary" disabled={busy}>Registrar revisión</button>
  </form>}
  {reviews.length>0&&<><h3>Historial de revisiones</h3>{reviews.map((r:any)=><div key={r.id} className="version"><strong>Versión {r.revision} · {outcomes[r.result]}</strong><span>{r.auditor} · {new Date(r.at).toLocaleString('es-MX',{timeZone:'America/Mexico_City'})}</span><span style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere',flexBasis:'100%'}}>{r.note}</span></div>)}</>}
 </section>;
}
