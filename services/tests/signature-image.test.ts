import test from 'node:test';
import assert from 'node:assert/strict';
import sharp from 'sharp';
import {normalizeSignature} from '../server/signature-image.js';
test('recorta márgenes de una firma oscura y normaliza PNG/JPG y transparencia',async()=>{
 for(const format of ['png','jpeg'] as const){
  const image=await sharp(Buffer.from('<svg width="1200" height="900"><rect width="1200" height="900" fill="white"/><path d="M450 470 Q500 340 540 440 T720 400" fill="none" stroke="#12304a" stroke-width="4"/></svg>'))[format]().toBuffer();
  const cropped=await normalizeSignature(`data:image/${format};base64,${image.toString('base64')}`),meta=await sharp(cropped).metadata();
  assert.equal(meta.format,'png');assert.ok(meta.width!<=900);assert.ok(meta.height!<=280);assert.ok(meta.width!>meta.height!);
 }
 const transparent=await sharp(Buffer.from('<svg width="600" height="300"><path d="M100 200 Q200 20 300 120 T500 100" fill="none" stroke="black" stroke-width="5"/></svg>')).png().toBuffer();assert.ok((await normalizeSignature('data:image/png;base64,'+transparent.toString('base64'))).length);
});
test('rechaza imágenes vacías, fondos oscuros, SVG y demasiados píxeles',async()=>{
 for(const color of ['white','black']){const image=await sharp({create:{width:600,height:300,channels:3,background:color}}).png().toBuffer();await assert.rejects(normalizeSignature('data:image/png;base64,'+image.toString('base64')),/vacía o no es legible/);}
 await assert.rejects(normalizeSignature('data:image/svg+xml;base64,AAAA'),/PNG o JPG/);
 const large=await sharp({create:{width:3000,height:2000,channels:3,background:'white'}}).png().toBuffer();await assert.rejects(normalizeSignature('data:image/png;base64,'+large.toString('base64')),/4 megapíxeles/);
});
