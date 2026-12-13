package com.jad.print;
import com.sun.net.httpserver.*;
import com.google.zxing.*;
import com.google.zxing.common.BitMatrix;
import java.net.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

/** Loopback only: no enrollment, printers, real accounts or production data. */
public class InventoryQrTest {
    static final String TAG="abcdefghijklmnop",ID="synthetic-server";
    static void check(boolean value,String message){if(!value)throw new AssertionError(message);}
    static String base(HttpServer s){return "http://127.0.0.1:"+s.getAddress().getPort();}
    static void reply(HttpExchange e,String token,String id)throws IOException{
        check(e.getRequestHeaders().getFirst("Authorization")==null,"No authorization on public probe");
        check(e.getRequestHeaders().getFirst("Cookie")==null||e.getRequestHeaders().getFirst("Cookie").isEmpty(),"No cookies");
        byte[] body=("{\"ready\":true,\"token\":\""+token+"\",\"server_id\":\""+id+"\"}").getBytes(StandardCharsets.UTF_8);e.sendResponseHeaders(200,body.length);try(OutputStream o=e.getResponseBody()){o.write(body);}
    }
    public static void main(String[] args)throws Exception{
        HttpServer lan=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0),zero=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0),radmin=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        AtomicInteger mode=new AtomicInteger(),zeroCalls=new AtomicInteger(),radCalls=new AtomicInteger();
        lan.setExecutor(Executors.newCachedThreadPool(r->{Thread t=new Thread(r);t.setDaemon(true);return t;}));
        lan.createContext("/",e->{try{if(mode.get()==1){e.sendResponseHeaders(503,-1);e.close();}else if(mode.get()==2)reply(e,TAG,"wrong-server");else if(mode.get()==3)reply(e,"wrong-token",ID);else if(mode.get()==4){try{Thread.sleep(7000);}catch(InterruptedException ignored){}reply(e,TAG,ID);}else reply(e,TAG,ID);}catch(IOException ignored){}});
        zero.createContext("/",e->{zeroCalls.incrementAndGet();if(mode.get()==5){e.sendResponseHeaders(302,-1);e.close();}else reply(e,TAG,ID);});
        radmin.createContext("/",e->{radCalls.incrementAndGet();reply(e,TAG,ID);});lan.start();zero.start();radmin.start();
        try{
            List<String> routes=Arrays.asList(base(lan),base(zero),base(radmin));String link=base(lan)+"/q/"+TAG;
            String result=new InventoryQr().resolve(link,routes,routes,ID,b->{});check(result.startsWith(base(lan)),"Healthy LAN remains LAN");check(zeroCalls.get()==0,"No VPN probe after healthy LAN");
            for(int i=1;i<=3;i++){mode.set(i);result=new InventoryQr().resolve(link,routes,routes,ID,b->{});check(result.startsWith(base(zero)),"LAN failure/wrong identity/token goes ZeroTier");}
            mode.set(5);List<String> unavailableLan=Arrays.asList("http://127.0.0.1:1",base(zero),base(radmin));result=new InventoryQr().resolve(link,unavailableLan,routes,ID,b->{});check(result.startsWith(base(radmin)),"Radmin third, redirect not followed");check(radCalls.get()==1,"Only expected Radmin request");
            mode.set(4);long start=System.nanoTime();result=new InventoryQr().resolve(link,routes,routes,ID,b->{});long elapsed=TimeUnit.NANOSECONDS.toMillis(System.nanoTime()-start);check(result.startsWith(base(zero))&&elapsed<6000,"Deadline per candidate: "+elapsed);
            try{InventoryQr.token("http://evil.invalid/q/"+TAG,routes);throw new AssertionError("Foreign URL accepted");}catch(IOException expected){}
            for(String suffix:Arrays.asList("../api/reset","abc","%61bcdefghijklmnop"))try{InventoryQr.token(base(lan)+"/q/"+suffix,routes);throw new AssertionError("Invalid token accepted");}catch(IOException expected){}
            InventoryQr cancelled=new InventoryQr();cancelled.cancel();try{cancelled.resolve(link,routes,routes,ID,b->{});throw new AssertionError("Cancelled request opened");}catch(InterruptedException expected){}
            BitMatrix qr=new MultiFormatWriter().encode(link,BarcodeFormat.QR_CODE,420,420);int[] pixels=new int[420*420];for(int y=0;y<420;y++)for(int x=0;x<420;x++)pixels[y*420+x]=qr.get(x,y)?0xff000000:0xffffffff;
            check(link.equals(QrImageDecoder.decode(pixels,420,420)),"Printed QR decoded");
            int[] rotated=new int[pixels.length];for(int y=0;y<420;y++)for(int x=0;x<420;x++)rotated[x*420+419-y]=pixels[y*420+x];check(link.equals(QrImageDecoder.decode(rotated,420,420)),"Rotated QR decoded");
            Arrays.fill(pixels,0xffffffff);try{QrImageDecoder.decode(pixels,420,420);throw new AssertionError("Blank image accepted");}catch(IOException expected){}
            System.out.println("OK: LAN, ZeroTier, Radmin, no credentials/redirects, UUID/token, deadline, cancellation, URL validation, QR image/rotation/blank.");
        }finally{lan.stop(0);zero.stop(0);radmin.stop(0);}
    }
}
