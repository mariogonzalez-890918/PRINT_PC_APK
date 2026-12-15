import React,{useEffect,useRef,useState} from 'react';
import {auditResponses,auditResultLabels,checklistResult,type Checklist,type AuditResult} from '../shared/maintenance-checklist';

const blank={summary:{audited:0,approved:0,rejected:0,pending:0,compliance:null},byBranch:[],byType:[],items:[]};
export function MaintenanceAudits({api,getCsrf,act,user}:any){
 const [assets,setAssets]=useState<any[]>([]),[report,setReport]=useState<any>(blank),[filters,setFilters]=useState({branch:'',type:'',result:'',from:'',to:''});
 const [selection,setSelection]=useState(''),[search,setSearch]=useState(''),[setup,setSetup]=useState<any>(null),[saved,setSaved]=useState<any>(null),[answers,setAnswers]=useState<Record<string,string>>({}),[observations,setObservations]=useState(''),[serviceId,setServiceId]=useState(''),[photos,setPhotos]=useState<File[]>([]),[retained,setRetained]=useState<any[]>([]),[busy,setBusy]=useState(false),[editorError,setEditorError]=useState(''),[message,setMessage]=useState('');
 const requestId=useRef(crypto.randomUUID()),generation=useRef(0);
 const query=new URLSearchParams(Object.fromEntries(Object.entries(filters).filter(([,v])=>v))).toString();
 const loadReport=async()=>setReport(await api('/maintenance-audits?'+query));
 useEffect(()=>{let live=true;void act(async()=>{const result=await api('/maintenance-audits/assets');if(live)setAssets(result);});return()=>{live=false;};},[]);
 useEffect(()=>{let live=true;void act(async()=>{const data=await api('/maintenance-audits?'+query);if(live)setReport(data);});return()=>{live=false;};},[query]);
 const begin=async(id:string)=>{
  if(busy)return;
  const seq=++generation.current;setSelection(id);setSetup(null);setSaved(null);setAnswers({});setObservations('');setPhotos([]);setRetained([]);setServiceId('');setMessage('');setEditorError('');requestId.current=crypto.randomUUID();
  if(id)try{const value=await api(`/maintenance-audits/assets/${id}/checklist`);if(seq!==generation.current)return;setSetup(value);setServiceId(value.services.find((s:any)=>s.status==='CONCLUIDO')?.id||value.services[0]?.id||'');}catch(e:any){if(seq===generation.current)setEditorError(e.message);}
 };
 const open=async(id:string)=>{
  if(busy)return;
  const seq=++generation.current;setMessage('');setEditorError('');
  try{const value=await api('/maintenance-audits/'+id);if(seq!==generation.current)return;setSaved(value);setSetup({asset:value.asset,checklist:value.checklist,services:value.service?[value.service]:[]});setSelection(value.asset.id);setAnswers(value.answers);setObservations(value.observations);setRetained(value.photos);setPhotos([]);setServiceId(value.service?.id||'');requestId.current=crypto.randomUUID();}
  catch(e:any){if(seq===generation.current)setEditorError(e.message);}
 };
 const editable=user.roleId==='AUDITOR'&&(!saved||saved.current!==false&&saved.result==='PENDIENTE'&&saved.auditor.id===user.id);
 const computed=setup?checklistResult(setup.checklist,answers):null;
 const addPhotos=(files:FileList|null)=>{
  if(!files)return;
  const entries=Array.from(files);
  if(retained.length+photos.length+entries.length>5){setEditorError('Máximo cinco fotografías por revisión.');return;}
  if(entries.some(file=>file.size>6*1024*1024)){setEditorError('Cada fotografía debe pesar hasta 6 MB.');return;}
  setPhotos(current=>[...current,...entries]);setEditorError('');
 };
 const save=async()=>{
  if(busy||!setup)return;
  setBusy(true);setEditorError('');setMessage('');
  try{
   const form=new FormData();form.append('payload',JSON.stringify({requestId:requestId.current,assetId:setup.asset.id,previousRecordId:saved?.id||null,serviceId:serviceId||null,checklistKey:setup.checklist.key,checklistVersion:setup.checklist.version,answers:Object.fromEntries(Object.entries(answers).filter(([,v])=>!!v)),observations,retainedPhotos:retained.map(p=>p.id)}));photos.forEach(file=>form.append('photos',file));
   const response=await fetch('/servicios/api/maintenance-audits',{method:'POST',headers:{'X-CSRF-Token':getCsrf()},body:form});const value=await response.json();
   if(!response.ok)throw new Error(value.error||'No se pudo guardar la auditoría');
   setSaved(value);setAnswers(value.answers);setObservations(value.observations);setRetained(value.photos);setPhotos([]);requestId.current=crypto.randomUUID();setMessage('Auditoría guardada: '+auditResultLabels[value.result as AuditResult]);
   await loadReport();
  }catch(e:any){setEditorError(e.message);}finally{setBusy(false);}
 };
 const groupTable=(title:string,items:any[])=> <section className="card"><h2>{title}</h2><div className="table-wrap"><table><thead><tr><th>Nombre</th><th>Auditados</th><th>Aprobados</th><th>No aprobados</th><th>Pendientes</th></tr></thead><tbody>{items.map(r=><tr key={r.id}><td>{r.name}</td><td>{r.total}</td><td>{r.approved}</td><td>{r.rejected}</td><td>{r.pending}</td></tr>)}</tbody></table></div>{!items.length&&<p>Sin resultados para estos filtros.</p>}</section>;
 const branches=[...new Map<string,string>([...assets.map(a=>[a.branchId,a.branch] as [string,string]),...report.byBranch.map((b:any)=>[b.id,b.name] as [string,string])]).entries()];
 useEffect(()=>{if(setup)document.getElementById('maintenance-editor')?.scrollIntoView({behavior:'smooth',block:'start'});},[setup?.asset.id,saved?.id]);
 return <>
  <section className="card"><h2>Auditoría de mantenimientos preventivos</h2><p>Selecciona un equipo del inventario y revisa solo lo que puedes observar o probar con su usuario. Si no puedes comprobar un punto, elige «No se pudo verificar». No abras equipos, retires protecciones ni realices diagnósticos técnicos.</p>
   <div className="form-grid"><label className="field"><span>Sucursal</span><select value={filters.branch} onChange={e=>setFilters({...filters,branch:e.target.value})}><option value="">Todas</option>{branches.map(([id,name])=><option key={id} value={id}>{name}</option>)}</select></label>
    <label className="field"><span>Tipo de checklist</span><select value={filters.type} onChange={e=>setFilters({...filters,type:e.target.value})}><option value="">Todos</option>{['pc','laptop','thermal','laser','tablet','server','dvr','pdv','production','pastry','general'].map((key,i)=><option value={key} key={key}>{['PC','Laptop','Impresora térmica','Impresora láser','Tablet','Servidor','DVR','PDV','Maquinaria de producción','Equipo de pastelería','Equipo por clasificar'][i]}</option>)}</select></label>
    <label className="field"><span>Desde</span><input type="date" value={filters.from} onChange={e=>setFilters({...filters,from:e.target.value})}/></label><label className="field"><span>Hasta</span><input type="date" value={filters.to} onChange={e=>setFilters({...filters,to:e.target.value})}/></label>
   </div>
  </section>
  <div className="stats audit-stats">{[['Equipos auditados',report.summary.audited],['Aprobados',report.summary.approved],['No aprobados',report.summary.rejected],['Pendientes',report.summary.pending],['Cumplimiento',report.summary.compliance===null?'—':report.summary.compliance+' %']].map(([label,value])=><div className="stat" key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>
  <p>El tablero cuenta la última revisión de cada equipo dentro del periodo y filtros seleccionados. Cumplimiento = equipos aprobados / equipos auditados. Las revisiones pendientes sí están en el total. Los equipos sin revisión guardada todavía no se cuentan.</p>
  {user.roleId==='AUDITOR'&&<section className="card"><h2>Revisar un equipo</h2><label className="field"><span>Buscar equipo, sucursal o área</span><input value={search} disabled={busy} onChange={e=>setSearch(e.target.value)}/></label>
   <label className="field"><span>Equipo del inventario</span><select disabled={busy} value={selection} onChange={e=>{void begin(e.target.value);}}><option value="">Selecciona un equipo</option>{assets.filter(a=>[a.name,a.branch,a.area,a.type].join(' ').toLocaleLowerCase('es-MX').includes(search.toLocaleLowerCase('es-MX'))).map(a=><option key={a.id} value={a.id}>{[a.branch,a.area,a.name,a.type].filter(Boolean).join(' · ')}</option>)}</select></label><p>{assets.length} equipos activos disponibles. Los datos se toman del inventario existente.</p>
  </section>}
  {editorError&&<p className="alert error" role="alert">{editorError}</p>}{message&&<p className="alert" role="status">{message}</p>}
  {selection&&!setup&&!editorError&&<p>Cargando las preguntas del equipo…</p>}
  {setup&&<section className="card" id="maintenance-editor"><div className="toolbar"><h2>Checklist · {setup.checklist.name}</h2><span className={'badge audit-'+computed!.result}>{auditResultLabels[computed!.result]}</span></div>
   {saved&&<div className="toolbar">{saved.previousRecordId&&<button disabled={busy} onClick={()=>{void open(saved.previousRecordId);}}>Ver revisión anterior</button>}{user.roleId==='AUDITOR'&&assets.some(a=>a.id===setup.asset.id)&&<button disabled={busy} onClick={()=>{void begin(setup.asset.id);}}>Iniciar una auditoría nueva de este equipo</button>}{saved.current===false&&<span>Registro histórico · Solo consulta</span>}</div>}
   <div className="summary-grid">{[['Sucursal',setup.asset.branch],['Equipo',setup.asset.name],['Tipo en inventario',setup.asset.type||'Sin clasificar'],['Área',setup.asset.area||'Sin área'],['Auditor',saved?.auditor.name||user.name],['Fecha',saved?new Date(saved.at).toLocaleString('es-MX',{timeZone:'America/Mexico_City'}):'Se registra al guardar']].map(([label,value])=><div key={label}><small>{label}</small><b>{value}</b></div>)}</div>
   {!setup.checklist.recognized&&<p className="alert">Sistemas debe clasificar el tipo del equipo en el inventario. Esta revisión permanecerá pendiente mientras el tipo no esté reconocido.</p>}
   <label className="field"><span>Mantenimiento preventivo relacionado</span><select disabled={busy||!editable||!!saved} value={serviceId} onChange={e=>setServiceId(e.target.value)}><option value="">Sin hoja preventiva vinculada</option>{setup.services.map((s:any)=><option key={s.id} value={s.id}>{s.folio}{s.serviceDate?' · '+s.serviceDate:''}</option>)}</select></label>
   {serviceId&&<p><a href={`/servicios/api/services/${serviceId}/sheet.pdf`} target="_blank" rel="noreferrer">Consultar hoja del mantenimiento y sus evidencias</a></p>}
   <fieldset disabled={busy||!editable}>
    {setup.checklist.questions.map((q:any,i:number)=><label className="field maintenance-question" key={q.id}><span>{i+1}. {q.text}</span><select value={answers[q.id]||''} onChange={e=>setAnswers({...answers,[q.id]:e.target.value})}><option value="">Sin responder</option>{Object.entries(auditResponses).map(([key,label])=><option value={key} key={key}>{label}</option>)}</select></label>)}
    <label className="field"><span>Observaciones de RH</span><textarea maxLength={3000} rows={4} value={observations} onChange={e=>setObservations(e.target.value)}/></label>
    <h3>Fotografías de la revisión</h3><p>Hasta cinco fotos. No incluyas contraseñas, pantallas con datos personales ni imágenes de personas. Para DVR no fotografíes las grabaciones.</p>
    {editable&&<div className="form-grid two"><label className="field"><span>Tomar foto</span><input type="file" accept="image/*" capture="environment" onChange={e=>{addPhotos(e.target.files);e.target.value='';}}/></label><label className="field"><span>Elegir fotografías</span><input type="file" accept="image/png,image/jpeg,image/webp" multiple onChange={e=>{addPhotos(e.target.files);e.target.value='';}}/></label></div>}
    <div className="evidence-gallery">{retained.map(p=><figure key={p.id}><img src={p.url} alt={p.name}/><figcaption>{p.name}</figcaption>{editable&&<button type="button" onClick={()=>setRetained(current=>current.filter(x=>x.id!==p.id))}>Quitar de esta revisión</button>}</figure>)}</div>
    {photos.map((file,i)=><div className="metric" key={i}><span>{file.name}</span><button type="button" onClick={()=>setPhotos(current=>current.filter((_,j)=>i!==j))}>Quitar</button></div>)}
   </fieldset>
   <p>{computed!.counts.missing} sin responder · {computed!.counts.unverified} requieren revisión de Sistemas · {computed!.counts.na} no aplican.</p>
   <p>Un «NO OK» produce NO APROBADO. Sin «NO OK», las respuestas faltantes o no verificadas producen PENDIENTE. Los N/A no penalizan; si todo es N/A, no hay criterios para aprobar.</p>
   {editable&&<button className="primary" disabled={busy} onClick={()=>{void save();}}>{busy?'Guardando…':saved?'Guardar continuación':'Guardar auditoría'}</button>}
  </section>}
  <div className="columns">{groupTable('Resultados por sucursal',report.byBranch)}{groupTable('Resultados por tipo de equipo',report.byType)}</div>
  <section className="card"><div className="toolbar"><h2>Revisiones registradas</h2><label>Resultado <select value={filters.result} onChange={e=>setFilters({...filters,result:e.target.value})}><option value="">Todos</option>{Object.entries(auditResultLabels).map(([key,label])=><option value={key} key={key}>{label}</option>)}</select></label><button onClick={()=>{void act(loadReport);}}>Actualizar</button></div>
   <div className="table-wrap"><table><thead><tr><th>Fecha</th><th>Sucursal / equipo</th><th>Tipo</th><th>Auditor</th><th>Resultado</th><th/></tr></thead><tbody>{report.items.map((row:any)=><tr key={row.id}><td>{new Date(row.at).toLocaleString('es-MX',{timeZone:'America/Mexico_City'})}</td><td>{row.asset.branch}<small>{row.asset.name}</small></td><td>{row.checklist.name}</td><td>{row.auditor.name}</td><td><span className={'badge audit-'+row.result}>{auditResultLabels[row.result as AuditResult]}</span></td><td><button disabled={busy} onClick={()=>{void open(row.id);}}>{row.result==='PENDIENTE'&&row.auditor.id===user.id?'Revisar / completar':'Ver revisión'}</button></td></tr>)}</tbody></table></div>{!report.items.length&&<p className="empty">Todavía no hay revisiones con estos filtros.</p>}
  </section>
 </>;
}
