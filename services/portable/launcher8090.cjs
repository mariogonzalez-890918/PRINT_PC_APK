const path=require('node:path');
const {configure,firewall}=require('./network8090.cjs');
(async()=>{const home=path.join(path.dirname(process.execPath),'Datos-ServiciosMiPan');await configure(home);await firewall(home);require('./standalone-launcher.cjs');})().catch(async e=>{console.error('No se pudo iniciar Servicios:',e.message);process.exitCode=1;if(process.stdin.isTTY){console.log('Presiona Enter para cerrar.');await new Promise(r=>{process.stdin.resume();process.stdin.once('data',r);});}});
