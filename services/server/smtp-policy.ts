export type SmtpEndpoint={host:string;port:number;secure:boolean};
export function validateSmtpEndpoint(c:SmtpEndpoint){
 const reception:Record<number,string>={110:'POP3',995:'POP3 con TLS',143:'IMAP',993:'IMAP con TLS'};
 const reject=(message:string)=>{throw Object.assign(new Error(message),{status:400,code:'SMTP_CONFIG_INVALID'});};
 if(reception[c.port])reject(`El puerto ${c.port} es de recepción (${reception[c.port]}), no de envío SMTP. Usa el puerto SMTP de tu proveedor: normalmente 465 con TLS implícito o 587 con STARTTLS.`);
 if(c.port===465&&!c.secure)reject('El puerto 465 requiere activar TLS implícito. Selecciona «465 · TLS implícito».');
 if(c.port===587&&c.secure)reject('El puerto 587 utiliza STARTTLS. Desactiva TLS implícito o selecciona «587 · STARTTLS».');
 if(!c.host||/[\s/@\\?#]/.test(c.host)||c.host.includes('://'))reject('Servidor SMTP inválido: escribe solo el nombre del servidor, sin http://, correo, rutas ni espacios.');
}
export function smtpFailure(error:any,c?:SmtpEndpoint,log:(entry:string)=>void=console.error){
 if(error?.code==='SMTP_CONFIG_INVALID')return error;
 const code=typeof error?.code==='string'?error.code:'UNKNOWN';
 const detail=(code+' '+String(error?.message||'')).toLowerCase();
 let publicCode='SMTP_CONNECTION_FAILED',message='No se pudo completar la conexión SMTP. Confirma el servidor, el puerto y el tipo de TLS con tu proveedor.';
 if(code==='EAUTH'||error?.responseCode===535){publicCode='SMTP_AUTH_FAILED';message='El servidor rechazó la autenticación SMTP. Revisa el usuario y la contraseña de correo o la contraseña de aplicación que solicite tu proveedor.';}
 else if(['EDNS','ENOTFOUND','EAI_AGAIN'].includes(code)){publicCode='SMTP_DNS_FAILED';message='No se pudo resolver el servidor de correo. Revisa su nombre y la conexión a Internet del servidor.';}
 else if(code==='ECONNREFUSED'||/econnrefused/.test(detail)){publicCode='SMTP_PORT_REFUSED';message='El servidor de correo rechazó la conexión a ese puerto. Revisa el puerto SMTP y el firewall.';}
 else if(code==='ETIMEDOUT'||/timeout|timed out/.test(detail)){publicCode='SMTP_TIMEOUT';message='El servidor de correo no respondió a tiempo. Revisa el puerto SMTP, el tipo de TLS y la salida de red del servidor.';}
 else if(/certificate|cert_|self.signed|unable to verify/.test(detail)){publicCode='SMTP_CERTIFICATE_INVALID';message='No se pudo validar el certificado TLS del servidor de correo. Revisa el nombre del servidor, su certificado y la fecha del equipo; la validación de seguridad sigue activa.';}
 else if(/tls|ssl|wrong version|eproto/.test(detail)){publicCode='SMTP_TLS_FAILED';message='No se pudo establecer TLS. Usa 465 con TLS implícito o 587 con STARTTLS según tu proveedor.';}
 else if(code==='EENVELOPE'||error?.responseCode===550||error?.responseCode===553){publicCode='SMTP_RECIPIENT_REJECTED';message='El servidor rechazó el remitente o el destinatario. Revisa que la cuenta tenga permiso para enviar con ese remitente.';}
 // Never log error.message, response, auth, password, or the complete config.
 // Only known protocol codes and numeric reply codes are written to the log.
 const safeCode=/^[A-Z][A-Z0-9_]{0,45}$/.test(code)?code:'UNKNOWN';
 const command=['CONN','EHLO','HELO','STARTTLS','AUTH PLAIN','AUTH LOGIN','MAIL FROM','RCPT TO','DATA'].includes(error?.command)?error.command:undefined;
 log(JSON.stringify({event:'SMTP_OPERATION_FAILED',code:safeCode,publicCode,port:c?.port,implicitTLS:c?.secure,responseCode:Number.isInteger(error?.responseCode)?error.responseCode:undefined,command}));
 return Object.assign(new Error(message),{status:502,code:publicCode});
}
