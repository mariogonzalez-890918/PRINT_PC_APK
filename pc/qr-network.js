'use strict';
(async()=>{
 const root=document.querySelector('[data-qr-network]');if(!root)return;
 const config=JSON.parse(root.dataset.qrNetwork),token=location.pathname.split('/').pop(),box=document.createElement('section'),status=document.createElement('p');box.className='panel';box.append(status);root.prepend(box);
 const names=['Red local','Radmin','ZeroTier'],order=config.order||[0,1,2];
 for(const i of order){const link=document.createElement('a');link.href=config.routes[i]+'/q/'+encodeURIComponent(token)+'?ruta=manual';link.textContent=names[i];link.style.marginRight='1em';box.append(link);}
 if(new URLSearchParams(location.search).get('ruta')==='manual'){status.textContent='Ruta elegida manualmente. No se cambiará automáticamente; puedes probar otra ruta con los enlaces.';return;}
 let checking=false;
 async function check(){
 if(checking||document.hidden)return;checking=true;
 try{
 for(const i of order){
  const base=config.routes[i];status.textContent='Comprobando '+names[i]+' (máximo 5 segundos)…';
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),5000);
  try{
   const response=await fetch(base+'/qr-health/'+encodeURIComponent(token),{signal:controller.signal,mode:'cors',credentials:'omit',cache:'no-store'}),data=await response.json();
   if(response.ok&&data.ready&&data.token===token&&data.server_id===config.server_id){
    const target=base+'/q/'+encodeURIComponent(token);status.textContent='Conectado por '+names[i]+'.';
    if(new URL(target).origin!==location.origin)location.replace(target);return;
   }
  }catch{}finally{clearTimeout(timer);}
 }
 status.textContent='No se pudo verificar ninguna ruta. Comprueba la VPN o usa los enlaces. El cambio automático requiere que esta página haya cargado; el navegador puede bloquear conexiones HTTP o a redes privadas.';
 }finally{checking=false;}
 }
 await check();
 setInterval(check,5000);window.addEventListener('online',check);document.addEventListener('visibilitychange',()=>{if(!document.hidden)check();});
})();
