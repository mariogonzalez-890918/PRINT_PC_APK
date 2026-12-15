import test from 'node:test';
import assert from 'node:assert/strict';
import {checklistFor,checklistResult} from '../shared/maintenance-checklist.js';

test('cada tipo de equipo obtiene preguntas distintas y sencillas',()=>{
 const cases=[['PC','pc','mouse'],['Laptop','laptop','cargador'],['Impresora térmica','thermal','corte'],['Impresora láser','laser','tóner'],['Tablet','tablet','tocarla'],['Servidor','server','servicios'],['DVR','dvr','grabación'],['PDV','pdv','venta'],['Maquinaria de producción','production','operador'],['Equipo de pastelería','pastry','superficies']];
 const signatures=new Set<string>();
 for(const [type,key,word]of cases){const form=checklistFor(type);assert.equal(form.key,key);assert.equal(form.recognized,true);assert.ok(form.questions.some(q=>q.text.toLowerCase().includes(word)));assert.equal(new Set(form.questions.map(q=>q.id)).size,form.questions.length);signatures.add(form.questions.map(q=>q.text).join(' '));}
 assert.equal(signatures.size,cases.length);
 assert.equal(checklistFor('','Laptop de RH').key,'laptop');
 assert.equal(checklistFor('Equipo no clasificado','Sensor').recognized,false);
});
test('resultado calculado: NO OK tiene prioridad, N/A no resta y falta de verificación mantiene pendiente',()=>{
 const form=checklistFor('Laptop'),answers=Object.fromEntries(form.questions.map(q=>[q.id,'OK']));
 assert.equal(checklistResult(form,answers).result,'APROBADO');
 answers[form.questions[1].id]='NA';assert.equal(checklistResult(form,answers).result,'APROBADO');
 answers[form.questions[2].id]='UNVERIFIED';assert.equal(checklistResult(form,answers).result,'PENDIENTE');
 answers[form.questions[3].id]='NO_OK';assert.equal(checklistResult(form,answers).result,'NO_APROBADO');
 assert.equal(checklistResult(form,{}).counts.missing,form.questions.length);
 assert.equal(checklistResult(form,{}).result,'PENDIENTE');
 assert.equal(checklistResult(form,Object.fromEntries(form.questions.map(q=>[q.id,'NA']))).result,'PENDIENTE');
 const unknown=checklistFor('X');assert.equal(checklistResult(unknown,Object.fromEntries(unknown.questions.map(q=>[q.id,'OK']))).result,'PENDIENTE');
});
