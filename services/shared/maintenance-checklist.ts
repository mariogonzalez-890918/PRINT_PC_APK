export const auditResponses={OK:'OK · Cumple',NO_OK:'NO OK · No cumple',NA:'N/A · No aplica',UNVERIFIED:'No se pudo verificar · Revisión de Sistemas'} as const;
export type AuditResponse=keyof typeof auditResponses;
export type AuditResult='APROBADO'|'NO_APROBADO'|'PENDIENTE';
export const auditResultLabels:Record<AuditResult,string>={APROBADO:'APROBADO',NO_APROBADO:'NO APROBADO',PENDIENTE:'PENDIENTE'};
export type Checklist={key:string;name:string;version:number;recognized:boolean;questions:{id:string;text:string}[]};
const common=['¿Puedes ver la hoja o las fotografías del mantenimiento que reportó Sistemas?'];
const templates:Record<string,{name:string;questions:string[]}>= {
 pc:{name:'PC',questions:['¿La computadora enciende sin mostrar avisos de falla?','¿La pantalla muestra la imagen con claridad?','¿El teclado escribe correctamente al hacer una prueba sencilla?','¿El mouse permite mover el cursor y hacer clic?','¿Puedes abrir y usar el programa habitual del equipo?']},
 laptop:{name:'Laptop',questions:['¿La laptop enciende sin mostrar avisos de falla?','¿La pantalla muestra la imagen con claridad?','¿El teclado escribe correctamente al hacer una prueba sencilla?','¿La batería muestra carga o está cargando, según se observa en pantalla?','¿El cargador está disponible y carga la laptop al conectarlo normalmente?','¿Puedes abrir y usar el programa habitual del equipo?']},
 thermal:{name:'Impresora térmica',questions:['¿La impresora enciende sin avisos de falla?','¿Tiene papel colocado y puede avanzar sin atascarse?','¿Se puede imprimir un ticket de prueba sin registrar una venta?','¿El texto del ticket se lee completo y con claridad?','¿El corte del ticket funciona cuando el modelo tiene cortador?']},
 laser:{name:'Impresora láser',questions:['¿La impresora enciende sin avisos de falla?','¿Hay papel y pasa por la impresora sin atascarse?','¿La pantalla o el indicador permite comprobar que hay tóner disponible?','¿La página de prueba sale completa y legible?']},
 tablet:{name:'Tablet',questions:['¿La pantalla muestra la imagen y responde al tocarla?','¿Al conectarla normalmente aparece la señal de carga?','¿Puede conectarse a la red que utiliza habitualmente?','¿La aplicación habitual abre y permite realizar una prueba sencilla?']},
 server:{name:'Servidor',questions:['¿Sistemas presentó fotografías o una hoja que muestre el mantenimiento del servidor?','¿Los servicios que usa la sucursal están disponibles según una prueba de uso habitual acompañada por Sistemas?']},
 dvr:{name:'DVR',questions:['¿Sistemas presentó fotografías o una hoja que muestre el mantenimiento del grabador?','¿Se pueden ver las cámaras en la pantalla autorizada?','¿El personal autorizado puede mostrar una grabación de prueba? No copies ni fotografíes personas o grabaciones.']},
 pdv:{name:'PDV',questions:['¿El punto de venta enciende sin avisos de falla?','¿El sistema de venta abre y muestra su pantalla de trabajo?','¿Los periféricos utilizados en esta caja responden en una prueba sin venta?','¿Puede imprimirse un ticket de prueba sin registrar una venta?']},
 production:{name:'Maquinaria de producción',questions:['¿El exterior y el área de trabajo se ven limpios, según lo permitido para ese equipo?','¿Se presentaron fotografías o una hoja que muestre el mantenimiento?','¿El operador autorizado pudo mostrar el funcionamiento normal sin avisos de falla? No operes ni retires protecciones.']},
 pastry:{name:'Equipo de pastelería',questions:['¿Las superficies y el área de trabajo se ven limpias, según lo permitido para ese equipo?','¿Se presentaron fotografías o una hoja que muestre el mantenimiento?','¿El operador autorizado pudo mostrar una prueba normal de funcionamiento? No enciendas maquinaria por tu cuenta.']},
 general:{name:'Equipo por clasificar',questions:['¿El equipo se ve limpio por fuera, según su uso habitual?','¿El responsable autorizado pudo mostrar que el equipo funciona para su trabajo habitual?']}
};
const norm=(value:string)=>value.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/[_-]/g,' ').trim();
export function checklistFor(equipmentType:string,name=''):Checklist{
 const detect=(value:string)=>{
  const v=norm(value);
  if(/pasteler|reposter/.test(v))return 'pastry';
  if(/maquin|produccion|horno|amasadora|batidora|laminadora/.test(v))return 'production';
  if(/termic|ticketera|impresora.*ticket|thermal/.test(v))return 'thermal';
  if(/laser|toner/.test(v))return 'laser';
  if(/laptop|notebook|portatil/.test(v))return 'laptop';
  if(/tablet|tableta|ipad/.test(v))return 'tablet';
  if(/servidor|server/.test(v))return 'server';
  if(/\b(dvr|nvr)\b|grabador/.test(v))return 'dvr';
  if(/\b(pdv|pos)\b|punto de venta|terminal de venta/.test(v))return 'pdv';
  if(/\bpc\b|computadora|escritorio|desktop|ordenador/.test(v))return 'pc';
  return null;
 };
 const key=detect(equipmentType)||detect(name)||'general',template=templates[key];
 return {key,name:template.name,version:1,recognized:key!=='general',questions:[...common,...template.questions].map((text,i)=>({id:`${key}_${i+1}`,text}))};
}
export function checklistResult(checklist:Checklist,answers:Record<string,string|undefined>){
 const values=checklist.questions.map(q=>answers[q.id]);
 const counts={ok:values.filter(v=>v==='OK').length,notOk:values.filter(v=>v==='NO_OK').length,na:values.filter(v=>v==='NA').length,unverified:values.filter(v=>v==='UNVERIFIED').length,missing:values.filter(v=>!v).length};
 const result:AuditResult=counts.notOk?'NO_APROBADO':!checklist.recognized||counts.missing||counts.unverified||!counts.ok?'PENDIENTE':'APROBADO';
 return {result,counts};
}
