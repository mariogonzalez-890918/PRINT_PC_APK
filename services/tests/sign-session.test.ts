import test from 'node:test';
import assert from 'node:assert/strict';
import {signatureCsrf} from '../web/sign-session.js';

test('firma en el celular autenticado obtiene un token nuevo con su cookie, sin caché',async()=>{
 let count=0;
 const fetcher=(async(url,options)=>{assert.equal(url,'/servicios/api/auth/me');assert.equal(options?.credentials,'same-origin');assert.equal(options?.cache,'no-store');return Response.json({csrf:`session-${++count}`});}) as typeof fetch;
 assert.equal(await signatureCsrf(fetcher),'session-1');
 assert.equal(await signatureCsrf(fetcher),'session-2');
});
test('firma anónima acepta únicamente 401 como ausencia de sesión',async()=>{
 assert.equal(await signatureCsrf((async()=>new Response(null,{status:401})) as typeof fetch),'');
 for(const status of [403,429,500])await assert.rejects(signatureCsrf((async()=>new Response(null,{status})) as typeof fetch),/validar la sesión/);
 await assert.rejects(signatureCsrf((async()=>Response.json({})) as typeof fetch),/token de seguridad/);
 await assert.rejects(signatureCsrf((async()=>{throw new Error('offline');}) as typeof fetch),/offline/);
});
