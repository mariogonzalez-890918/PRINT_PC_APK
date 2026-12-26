'use strict';
window.printerRemember=async()=>{try{const r=await fetch('/api/session',{cache:'no-store',credentials:'same-origin'});if(!r.ok)return '';const value=await r.json();if(value.token){sessionStorage.setItem('jadPrintAdmin',value.token);return value.token;}}catch{}return '';};
