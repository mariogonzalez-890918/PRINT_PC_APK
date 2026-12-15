import test from 'node:test';
import assert from 'node:assert/strict';
import {sha,token,encrypt,decrypt,assertSignable,serviceSchema} from '../server/core.js';
import {signatureSchema} from '../server/public.js';
test('tokens criptográficos no repetidos y hash unidireccional',()=>{const values=Array.from({length:10000},token);assert.equal(new Set(values).size,10000);assert.ok(values.every(v=>v.length>=43));assert.notEqual(sha(values[0]),values[0]);});
test('configuración SMTP cifrada y manipulación rechazada',()=>{process.env.SETTINGS_KEY='ab'.repeat(32);const c=encrypt('credencial de prueba');assert.ok(!c.includes('credencial'));assert.equal(decrypt(c),'credencial de prueba');const b=Buffer.from(c,'base64');b[20]^=1;assert.throws(()=>decrypt(b.toString('base64')));});
test('impide cerrar sin diagnóstico, acciones o pendientes expresos',()=>{assert.throws(()=>assertSignable({status:'PENDIENTE_FIRMA',details:{diagnosis:'x',result:'x',pending:'Pieza'},actions:[{}]}));assert.doesNotThrow(()=>assertSignable({status:'PENDIENTE_FIRMA',details:{diagnosis:'x',result:'x',pending:'Pieza',pendingAcknowledged:true},actions:[{}]}));});
test('rechaza solicitudes de firma sin aceptación o trazos',()=>{assert.equal(signatureSchema.safeParse({name:'Nombre prueba',accepted:false,png:'data:image/png;base64,abc',vectors:[]}).success,false);});
test('rechaza datos sin formato de fecha y horas válido',()=>{assert.equal(serviceSchema.safeParse({serviceDate:'15/10/2026',startTime:'28:99'}).success,false);});
