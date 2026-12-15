import fs from 'node:fs/promises';
import path from 'node:path';
import {DatabaseSync} from 'node:sqlite';
export async function unifiedConfig(home){
 const port=Number(process.env.PT_INTERNAL_PORT),urls=JSON.parse(process.env.PT_PUBLIC_URLS||'[]');
 if(!Number.isInteger(port)||port<1024||port>65535||port===8090||!Array.isArray(urls)||!urls.length)throw new Error('Configuración interna de Servicios inválida');
 const database=path.join(home,'data','servicios.sqlite'),key=await fs.readFile(path.join(home,'data','.clave-servidor'));
 if(key.length!==32)throw new Error('Clave original de Servicios inválida');
 const sql=new DatabaseSync(database,{readOnly:true});try{if(sql.prepare('PRAGMA user_version').get().user_version!==1||sql.prepare('PRAGMA quick_check').get().quick_check!=='ok')throw new Error('Base de Servicios incompatible');}finally{sql.close();}
 const allowed=urls.map(v=>{const u=new URL(v);if(!['http:','https:'].includes(u.protocol)||u.pathname!=='/'||u.username||u.password||u.search||u.hash)throw new Error('Origen público inválido');return u.origin;});
 return {config:{port,https:allowed[0].startsWith('https:'),settingsKey:key.toString('hex')},url:allowed[0]+'/servicios',allowed};
}
