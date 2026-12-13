package com.jad.print;

import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import org.json.JSONObject;

/** Public, credential-free QR lookup. Never changes enrollment or printed tags. */
public final class InventoryQr {
    public static final String[] DEFAULTS={"http://192.178.0.220:8765","http://10.82.173.226:8765","http://26.18.148.82:8765"};
    public interface Progress {void checking(String base);}
    private volatile boolean cancelled;
    private volatile HttpURLConnection active;
    public void cancel(){cancelled=true;HttpURLConnection c=active;if(c!=null)c.disconnect();}
    public boolean isCancelled(){return cancelled;}
    public static String origin(String value)throws Exception{
        URI u=new URI(value.trim());String scheme=u.getScheme();
        if(!("http".equalsIgnoreCase(scheme)||"https".equalsIgnoreCase(scheme))||u.getHost()==null||u.getUserInfo()!=null||u.getFragment()!=null)
            throw new IOException("Dirección no válida.");
        return scheme.toLowerCase(Locale.ROOT)+"://"+u.getHost().toLowerCase(Locale.ROOT)+(u.getPort()==-1?"":":"+u.getPort());
    }
    public static String token(String value,Collection<String> allowed)throws Exception{
        URI u=new URI(value.trim());String host=origin(value);boolean known=false;
        for(String base:allowed)if(origin(base).equals(host))known=true;
        if(!known||u.getRawPath()==null||!u.getRawPath().matches("/q/[A-Za-z0-9_-]{16}"))
            throw new IOException("Este QR no es una etiqueta del servidor configurado. Revisa las direcciones LAN y VPN.");
        return u.getRawPath().substring(3);
    }
    public String resolve(String value,List<String> routes,Collection<String> allowed,String expected,Progress progress)throws Exception{
        String tag=token(value,allowed);
        // Deadline includes connect, response and body, rather than five seconds per socket operation.
        ExecutorService probe=Executors.newCachedThreadPool(r->{Thread t=new Thread(r,"qr-probe");t.setDaemon(true);return t;});
        try{
            for(String address:new LinkedHashSet<>(routes)){
                if(cancelled||Thread.currentThread().isInterrupted())throw new InterruptedException();
                String base=origin(address);progress.checking(base);
                InventoryQr attempt=new InventoryQr();
                Future<Boolean> result=probe.submit(()->attempt.ready(base,tag,expected));
                try{if(result.get(5,TimeUnit.SECONDS)&&!cancelled)return base+"/q/"+tag+"?ruta=manual";}
                catch(ExecutionException|TimeoutException ignored){}
                finally{attempt.cancel();result.cancel(true);}
            }
        }finally{probe.shutdownNow();}
        if(cancelled)throw new InterruptedException();
        throw new IOException("No se pudo abrir la ficha por LAN, ZeroTier ni Radmin. Conecta la VPN del móvil y verifica que el servidor esté encendido (versión 0.9.4 o posterior).");
    }
    private boolean ready(String base,String tag,String expected)throws Exception{
        if(cancelled)return false;
        HttpURLConnection c=(HttpURLConnection)new URL(base+"/qr-health/"+tag).openConnection();active=c;
        c.setConnectTimeout(4500);c.setReadTimeout(4500);c.setInstanceFollowRedirects(false);c.setUseCaches(false);
        // Explicit empty Cookie prevents app-wide cookie handlers from supplying credentials.
        c.setRequestProperty("Cookie","");c.setRequestProperty("Accept","application/json");
        try{
            if(c.getResponseCode()!=200)return false;
            ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] buf=new byte[1024];
            try(InputStream in=c.getInputStream()){int n;while((n=in.read(buf))!=-1){if(cancelled||Thread.currentThread().isInterrupted())return false;if(out.size()+n>16384)return false;out.write(buf,0,n);}}
            JSONObject data=new JSONObject(new String(out.toByteArray(),StandardCharsets.UTF_8));String id=data.optString("server_id","");
            return data.optBoolean("ready",false)&&tag.equals(data.optString("token"))&&!id.isEmpty()&&(expected.isEmpty()||expected.equals(id));
        }finally{c.disconnect();if(active==c)active=null;}
    }
}
