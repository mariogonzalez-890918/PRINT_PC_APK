import fs from 'node:fs/promises';
import path from 'node:path';
import sharp from 'sharp';
import {dataDir,sha,fail} from './core.js';
// Freeze the exact evidence displayed to the signer into the immutable version.
// Original files and their hashes remain in storage for download and backup.
export async function evidenceSnapshot(evidence:any[]){
 const result=[];
 for(const e of evidence){
  const bytes=await fs.readFile(path.join(dataDir,e.path));
  if(sha(bytes)!==e.sha256)fail('Una evidencia no coincide con su archivo original; revisa el servicio antes de firmar',409);
  const base={id:e.id,name:e.name,sha256:e.sha256,mime:e.mime};
  if(e.mime.startsWith('image/')){
   const preview=await sharp(bytes,{limitInputPixels:40000000}).rotate().resize({width:1600,height:1200,fit:'inside',withoutEnlargement:true}).flatten({background:'white'}).jpeg({quality:85}).toBuffer();
   result.push({...base,image:'data:image/jpeg;base64,'+preview.toString('base64')});
  }else if(e.mime==='application/pdf')result.push({...base,attachment:bytes.toString('base64')});
  else result.push(base);
 }return result;
}
