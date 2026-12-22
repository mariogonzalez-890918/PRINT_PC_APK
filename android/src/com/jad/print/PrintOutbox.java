package com.jad.print;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.AtomicFile;
import android.util.Base64;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

/** A durable upload is independent from Activity and PrintService lifetimes. */
final class PrintOutbox {
    static final Object LOCK=new Object();
    static SharedPreferences prefs(Context c){return c.getSharedPreferences("jadprint",Context.MODE_PRIVATE);}
    static String account(SharedPreferences p){return UUID.nameUUIDFromBytes((new ServerConnection(p).identity()+"\n"+p.getString("token","")).getBytes(StandardCharsets.UTF_8)).toString();}
    static byte[] read(File file,int max)throws IOException{
        try(InputStream in=new FileInputStream(file);ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] buffer=new byte[16384];int n;
            while((n=in.read(buffer))!=-1){if(out.size()+n>max)throw new IOException("Archivo de impresión demasiado grande.");out.write(buffer,0,n);}return out.toByteArray();
        }
    }
    static JSONObject metadata(File file)throws Exception{
        try(InputStream in=new AtomicFile(file).openRead();ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] buffer=new byte[4096];int n;while((n=in.read(buffer))!=-1){if(out.size()+n>65536)throw new IOException("Registro de impresión inválido.");out.write(buffer,0,n);}return new JSONObject(out.toString("UTF-8"));
        }
    }
    static void save(File file,JSONObject value)throws IOException{
        AtomicFile atomic=new AtomicFile(file);FileOutputStream out=atomic.startWrite();
        try{out.write(value.toString().getBytes(StandardCharsets.UTF_8));atomic.finishWrite(out);}catch(Exception e){atomic.failWrite(out);throw new IOException("No se pudo conservar el envío.",e);}
    }
    static JSONObject system(Context c,String id)throws Exception{
        synchronized(LOCK){
            SharedPreferences p=prefs(c);File folder=new File(c.getFilesDir(),"system-print"),metaFile=new File(folder,id+".json");JSONObject meta=metadata(metaFile);
            if(!account(p).equals(meta.getString("account")))throw new ServerConnection.HttpFailure(403,"La vinculación cambió; este trabajo no se enviará con otra cuenta.");
            if(meta.has("upload_error"))throw new ServerConnection.HttpFailure(400,meta.getString("upload_error"));
            if(p.getBoolean("cancel_"+id,false))return new JSONObject(new String(new ServerConnection(p).request("/api/client/jobs/"+id+"/cancel",p.getString("token",""),"POST","{}".getBytes(StandardCharsets.UTF_8),"application/json",null),StandardCharsets.UTF_8));
            if(meta.optBoolean("accepted"))return meta.optJSONObject("receipt");
            try{
                byte[] pdf=read(new File(folder,id+".pdf"),25*1024*1024);
                String options=Base64.encodeToString(meta.getJSONObject("options").toString().getBytes(StandardCharsets.UTF_8),Base64.NO_WRAP);
                JSONObject receipt=new JSONObject(new String(new ServerConnection(p).request("/api/client/jobs/"+id,p.getString("token",""),"POST",pdf,"application/pdf",options),StandardCharsets.UTF_8));
                meta.put("accepted",true).put("receipt",receipt);save(metaFile,meta);return receipt;
            }catch(ServerConnection.HttpFailure error){
                if(error.status>=400&&error.status<500&&error.status!=429){meta.put("upload_error",error.getMessage());save(metaFile,meta);}throw error;
            }
        }
    }
    static JSONObject manual(Context c)throws Exception{
        synchronized(LOCK){
            SharedPreferences p=prefs(c);JSONObject pending=new JSONObject(p.getString("pending","{}"));
            if(!account(p).equals(pending.optString("account")))throw new ServerConnection.HttpFailure(403,"El envío pendiente requiere su cuenta original. Revisa el historial antes de descartarlo.");
            if(pending.has("upload_error"))throw new ServerConnection.HttpFailure(400,pending.getString("upload_error"));
            if(pending.optBoolean("accepted"))return pending.getJSONObject("receipt");
            String options=Base64.encodeToString(pending.getJSONObject("options").toString().getBytes(StandardCharsets.UTF_8),Base64.NO_WRAP);
            try{
                JSONObject receipt=new JSONObject(new String(new ServerConnection(p).request("/api/tablet/jobs/"+pending.getString("id"),p.getString("token",""),"POST",read(new File(c.getFilesDir(),"pending.bin"),25*1024*1024),pending.getString("mime"),options),StandardCharsets.UTF_8));
                pending.put("accepted",true).put("receipt",receipt);
                if(!p.edit().putString("pending",pending.toString()).commit())throw new IOException("No se pudo guardar la confirmación.");return receipt;
            }catch(ServerConnection.HttpFailure error){
                if(error.status>=400&&error.status<500&&error.status!=429)p.edit().putString("pending",pending.put("upload_error",error.getMessage()).toString()).commit();throw error;
            }
        }
    }
    static boolean eligible(JSONObject meta){return !meta.optBoolean("accepted")&&!meta.has("upload_error");}
    static boolean drain(Context c)throws Exception{
        boolean retry=false;SharedPreferences p=prefs(c);File[] list=new File(c.getFilesDir(),"system-print").listFiles((d,n)->n.endsWith(".json"));int attempted=0;
        if(list!=null)for(File file:list){
            try{JSONObject meta=metadata(file);if(!eligible(meta)||!account(p).equals(meta.optString("account")))continue;
                if(++attempted>4){retry=true;break;}system(c,file.getName().replaceFirst("\\.json$",""));
            }catch(ServerConnection.HttpFailure error){if(error.status>=500||error.status==429)retry=true;}
            catch(FileNotFoundException ignored){}catch(Exception error){retry=true;}
        }
        if(p.contains("pending"))try{JSONObject meta=new JSONObject(p.getString("pending","{}"));if(eligible(meta)&&account(p).equals(meta.optString("account")))manual(c);}
        catch(ServerConnection.HttpFailure error){if(error.status>=500||error.status==429)retry=true;}catch(Exception error){retry=true;}
        return retry;
    }
}
