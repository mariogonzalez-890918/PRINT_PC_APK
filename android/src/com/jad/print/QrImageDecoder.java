package com.jad.print;
import com.google.zxing.*;
import com.google.zxing.common.HybridBinarizer;
import java.io.IOException;
import java.util.*;
public final class QrImageDecoder {
    public static String decodeFrame(byte[] nv21,int width,int height)throws IOException{
        if(width<=0||height<=0||(long)width*height>nv21.length)throw new IOException("Fotograma no válido.");
        Map<DecodeHintType,Object> hints=new EnumMap<>(DecodeHintType.class);
        hints.put(DecodeHintType.POSSIBLE_FORMATS,Collections.singletonList(BarcodeFormat.QR_CODE));hints.put(DecodeHintType.TRY_HARDER,Boolean.TRUE);
        PlanarYUVLuminanceSource full=new PlanarYUVLuminanceSource(nv21,width,height,0,0,width,height,false);
        int size=Math.min(width,height);LuminanceSource center=full.crop((width-size)/2,(height-size)/2,size,size);
        for(LuminanceSource source:new LuminanceSource[]{center,full})for(int attempt=0;attempt<2;attempt++)try{return new MultiFormatReader().decode(new BinaryBitmap(new HybridBinarizer(attempt==0?source:source.invert())),hints).getText();}catch(NotFoundException ignored){}
        throw new IOException("QR aún no detectado.");
    }
    public static String decode(int[] pixels,int width,int height)throws IOException{
        RGBLuminanceSource source=new RGBLuminanceSource(width,height,pixels);
        Map<DecodeHintType,Object> hints=new EnumMap<>(DecodeHintType.class);
        hints.put(DecodeHintType.POSSIBLE_FORMATS,Collections.singletonList(BarcodeFormat.QR_CODE));hints.put(DecodeHintType.TRY_HARDER,Boolean.TRUE);
        for(int attempt=0;attempt<2;attempt++)try{return new MultiFormatReader().decode(new BinaryBitmap(new HybridBinarizer(attempt==0?source:source.invert())),hints).getText();}catch(NotFoundException ignored){}
        throw new IOException("No se encontró un QR. Toma una foto centrada, más cercana y sin reflejos.");
    }
}
