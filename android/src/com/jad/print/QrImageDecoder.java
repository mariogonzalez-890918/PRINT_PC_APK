package com.jad.print;
import com.google.zxing.*;
import com.google.zxing.common.HybridBinarizer;
import java.io.IOException;
import java.util.*;
public final class QrImageDecoder {
    public static String decode(int[] pixels,int width,int height)throws IOException{
        RGBLuminanceSource source=new RGBLuminanceSource(width,height,pixels);
        Map<DecodeHintType,Object> hints=new EnumMap<>(DecodeHintType.class);
        hints.put(DecodeHintType.POSSIBLE_FORMATS,Collections.singletonList(BarcodeFormat.QR_CODE));hints.put(DecodeHintType.TRY_HARDER,Boolean.TRUE);
        for(int attempt=0;attempt<2;attempt++)try{return new MultiFormatReader().decode(new BinaryBitmap(new HybridBinarizer(attempt==0?source:source.invert())),hints).getText();}catch(NotFoundException ignored){}
        throw new IOException("No se encontró un QR. Toma una foto centrada, más cercana y sin reflejos.");
    }
}
