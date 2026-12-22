package com.jad.print;
import android.content.*;
import com.sun.net.httpserver.*;
import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import org.json.*;

/** Real durable submissions over a loopback HTTP fixture; no Android UI or printing. */
public class PrintOutboxTest {
    static void check(boolean condition,String message){if(!condition)throw new AssertionError(message);}
    static void reply(HttpExchange e,int status,String body)throws IOException{byte[] b=body.getBytes(StandardCharsets.UTF_8);e.sendResponseHeaders(status,b.length);e.getResponseBody().write(b);e.close();}
    public static void main(String[] args)throws Exception{
        Path root=Files.createTempDirectory("printer-tab-outbox-");AtomicInteger posts=new AtomicInteger(),cancels=new AtomicInteger();Set<String> accepted=ConcurrentHashMap.newKeySet();AtomicBoolean lose=new AtomicBoolean(false),deny=new AtomicBoolean(false);
        HttpServer server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/api/",e->{String path=e.getRequestURI().getPath();e.getRequestBody().readAllBytes();
            if(path.endsWith("/cancel")){cancels.incrementAndGet();reply(e,200,"{\"cancelled\":true}");return;}
            if(deny.get()){reply(e,403,"{\"error\":\"fixture revoked\"}");return;}
            posts.incrementAndGet();accepted.add(path);
            if(lose.compareAndSet(true,false)){e.close();return;}
            reply(e,200,"{\"id\":\"fixture\",\"status\":\"queued\"}");});server.start();
        Map<String,Object> values=new ConcurrentHashMap<>();values.put("url","http://127.0.0.1:"+server.getAddress().getPort());values.put("token","fixture-token");values.put("server_id","fixture-server");
        SharedPreferences prefs=ServerConnectionTest.preferences(values);
        Context context=new Context(){public File getFilesDir(){return root.toFile();}public SharedPreferences getSharedPreferences(String n,int m){return prefs;}};
        File folder=root.resolve("system-print").toFile();folder.mkdirs();String account=PrintOutbox.account(prefs);
        try{
            String id=UUID.randomUUID().toString();File meta=new File(folder,id+".json");
            JSONObject record=new JSONObject().put("account",account).put("options",new JSONObject().put("printer","fixture-printer")).put("accepted",false);
            PrintOutbox.save(meta,record);Files.write(new File(folder,id+".pdf").toPath(),"%PDF-1.4 fixture only".getBytes(StandardCharsets.UTF_8));
            lose.set(true);try{PrintOutbox.system(context,id);}catch(IOException expected){}
            PrintOutbox.system(context,id);check(accepted.size()==1,"lost response must keep original job ID");
            int count=posts.get();PrintOutbox.system(context,id);check(posts.get()==count,"accepted upload must not be sent again");
            check(PrintOutbox.metadata(meta).optBoolean("accepted"),"ack must persist on disk");
            values.put("token","another-account");try{PrintOutbox.system(context,id);throw new AssertionError("account switch accepted");}catch(ServerConnection.HttpFailure expected){check(expected.status==403,"account binding");}values.put("token","fixture-token");
            String concurrent=UUID.randomUUID().toString();PrintOutbox.save(new File(folder,concurrent+".json"),record);Files.write(new File(folder,concurrent+".pdf").toPath(),"%PDF-fixture".getBytes());
            ExecutorService pool=Executors.newFixedThreadPool(2);List<Future<JSONObject>> futures=new ArrayList<>();
            for(int n=0;n<2;n++)futures.add(pool.submit(()->PrintOutbox.system(context,concurrent)));
            for(Future<JSONObject> f:futures)f.get(5,TimeUnit.SECONDS);pool.shutdown();check(posts.get()==count+1,"service and background job must share one submission lock");
            String cancelled=UUID.randomUUID().toString();PrintOutbox.save(new File(folder,cancelled+".json"),record);values.put("cancel_"+cancelled,true);PrintOutbox.system(context,cancelled);check(cancels.get()==1,"cancel before upload");check(posts.get()==count+1,"cancelled job must not upload");
            String denied=UUID.randomUUID().toString();File deniedMeta=new File(folder,denied+".json");PrintOutbox.save(deniedMeta,record);Files.write(new File(folder,denied+".pdf").toPath(),"%PDF-fixture".getBytes());deny.set(true);
            try{PrintOutbox.system(context,denied);throw new AssertionError("revocation accepted");}catch(ServerConnection.HttpFailure expected){}
            check(!PrintOutbox.eligible(PrintOutbox.metadata(deniedMeta)),"permanent permission failure must stop automatic retry");deny.set(false);
            JSONObject pending=new JSONObject().put("id",UUID.randomUUID().toString()).put("account",account).put("mime","application/pdf").put("options",new JSONObject().put("printer","fixture-printer"));values.put("pending",pending.toString());Files.write(root.resolve("pending.bin"),"%PDF-fixture".getBytes());
            PrintOutbox.manual(context);count=posts.get();PrintOutbox.manual(context);check(posts.get()==count,"manual background receipt must not duplicate on reopen");
            System.out.println("PASS outbox: persistent receipt, lost response, concurrent upload, account binding, cancellation, revocation, manual reopen without duplicates.");
        }finally{server.stop(0);try(java.util.stream.Stream<Path> paths=Files.walk(root)){for(Path p:paths.sorted(Comparator.reverseOrder()).toList())Files.deleteIfExists(p);}}
    }
}
