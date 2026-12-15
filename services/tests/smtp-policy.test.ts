import test from 'node:test';
import assert from 'node:assert/strict';
import {validateSmtpEndpoint,smtpFailure} from '../server/smtp-policy.js';
const endpoint={host:'smtp.example.test',port:465,secure:true};
test('SMTP rechaza puertos POP/IMAP y combinaciones TLS incorrectas',()=>{
 for(const port of [110,143,993,995])assert.throws(()=>validateSmtpEndpoint({...endpoint,port}),/recepción/);
 assert.throws(()=>validateSmtpEndpoint({...endpoint,secure:false}),/465 requiere/);
 assert.throws(()=>validateSmtpEndpoint({...endpoint,port:587}),/STARTTLS/);
 for(const c of [endpoint,{...endpoint,port:587,secure:false},{...endpoint,port:2525,secure:false}])assert.doesNotThrow(()=>validateSmtpEndpoint(c));
 for(const host of ['https://smtp.example.test','user@example.test','smtp.example.test/path','smtp example.test'])assert.throws(()=>validateSmtpEndpoint({...endpoint,host}),/Servidor SMTP inválido/);
});
test('SMTP devuelve mensajes específicos sin registrar contraseñas, respuestas ni direcciones',()=>{
 const cases=[['EAUTH',535,'autenticación'],['EDNS',undefined,'resolver'],['ECONNREFUSED',undefined,'rechazó la conexión'],['ETIMEDOUT',undefined,'tiempo'],['EPROTO',undefined,'TLS'],['EENVELOPE',550,'remitente']];
 for(const [code,responseCode,phrase]of cases){const logs:string[]=[];const r=smtpFailure({code,responseCode,command:'AUTH PLAIN',message:'password=secreto-123 token=secreto-123 user=privado@example.test',response:'secreto-123'},endpoint,s=>logs.push(s));assert.equal(r.status,502);assert.ok(r.message.includes(String(phrase)));assert.ok(!JSON.stringify({logs,error:r.message}).includes('secreto-123'));assert.ok(!logs.join('').includes('privado@example.test'));assert.equal(JSON.parse(logs[0]).event,'SMTP_OPERATION_FAILED');}
 const wrapped=smtpFailure({code:'ESOCKET',message:'connect ECONNREFUSED 127.0.0.1:9999'},endpoint,()=>{});assert.match(wrapped.message,/rechazó la conexión/);
 const cert=smtpFailure({code:'ESOCKET',message:'self signed certificate password=secret'},endpoint,()=>{});assert.match(cert.message,/certificado/);
 const bad=Object.assign(new Error('Puerto inválido'),{status:400,code:'SMTP_CONFIG_INVALID'});assert.equal(smtpFailure(bad,endpoint,()=>assert.fail('No registra configuración inválida como error externo')),bad);
});
