import sharp from 'sharp';

// Normalize actual ink, rather than shrinking a signature together with the
// entire photographed sheet. Reject empty, oversized and dark-background files.
export async function normalizeSignature(value:string):Promise<Buffer>{
 if(typeof value!=='string'||value.length>1500000||!/^data:image\/(png|jpeg);base64,[A-Za-z0-9+/=\r\n]+$/.test(value))throw new Error('Carga una firma PNG o JPG de hasta 1 MB sobre fondo claro');
 try{
  const input=Buffer.from(value.split(',')[1],'base64');
  const source=sharp(input,{limitInputPixels:4000000}).rotate().flatten({background:'#ffffff'}).greyscale();
  const {data,info}=await source.clone().raw().toBuffer({resolveWithObject:true});
  if(info.width<50||info.height<30)throw new Error();
  let left=info.width,top=info.height,right=-1,bottom=-1,ink=0;
  for(let y=0;y<info.height;y++)for(let x=0;x<info.width;x++)if(data[(y*info.width+x)*info.channels]<190){ink++;left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);}
  if(ink<25||right-left<20||bottom-top<5||ink/(info.width*info.height)>.45)throw new Error();
  left=Math.max(0,left-10);top=Math.max(0,top-10);right=Math.min(info.width-1,right+10);bottom=Math.min(info.height-1,bottom+10);
  return await source.extract({left,top,width:right-left+1,height:bottom-top+1}).resize({width:900,height:280,fit:'inside'}).png().toBuffer();
 }catch{throw new Error('La firma está vacía o no es legible. Usa PNG o JPG con trazos oscuros sobre fondo blanco o transparente (máximo 4 megapíxeles).');}
}
