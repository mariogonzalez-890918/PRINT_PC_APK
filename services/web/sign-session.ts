// A signature page can share an HttpOnly session cookie with the technician's
// dashboard even after a full navigation. Obtain its matching CSRF token before
// submitting; an anonymous signer still uses the one-time signature capability.
export async function signatureCsrf(fetcher:typeof fetch=fetch):Promise<string>{
 const response=await fetcher('/servicios/api/auth/me',{credentials:'same-origin',cache:'no-store'});
 if(response.status===401)return '';
 if(!response.ok)throw new Error('No se pudo validar la sesión de firma. Intenta de nuevo; tu firma sigue en pantalla.');
 const session=await response.json();
 if(typeof session.csrf!=='string'||!session.csrf)throw new Error('No se recibió el token de seguridad. Intenta de nuevo; tu firma sigue en pantalla.');
 return session.csrf;
}
