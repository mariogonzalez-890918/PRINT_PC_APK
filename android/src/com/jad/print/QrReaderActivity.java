package com.jad.print;

import android.app.*;
import android.content.*;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.net.Uri;
import android.os.Bundle;
import android.provider.MediaStore;
import android.text.InputType;
import android.widget.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;
import org.json.JSONArray;

/** Capture a photograph or select an image, resolve routes natively, then open the public card. */
public class QrReaderActivity extends Activity {
    private static final int PHOTO=51,IMAGE=52;
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private InventoryQr resolver;
    private TextView status;private EditText link;private LinearLayout root;
    private SharedPreferences prefs;private Uri capture;private volatile boolean busy,closed;
    @Override public void onCreate(Bundle state){
        super.onCreate(state);prefs=getSharedPreferences("jadprint",MODE_PRIVATE);
        if(state!=null&&state.getString("capture")!=null)capture=Uri.parse(state.getString("capture"));
        ScrollView scroll=new ScrollView(this);root=new LinearLayout(this);root.setOrientation(1);int p=dp(18);root.setPadding(p,p,p,p);scroll.addView(root);setContentView(scroll);
        root.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(p+i.getSystemWindowInsetLeft(),p+i.getSystemWindowInsetTop(),p+i.getSystemWindowInsetRight(),p+i.getSystemWindowInsetBottom());return i;});
        text("PRINTER-TAB · Leer QR de inventario",23);text("Toma una foto centrada y nítida del QR, elige una imagen o pega su enlace. No necesitas entrar a la consola.",16);
        add("Tomar foto del QR",()->photo());add("Elegir imagen QR",()->{Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.setType("image/*");i.addCategory(Intent.CATEGORY_OPENABLE);try{startActivityForResult(i,IMAGE);}catch(ActivityNotFoundException e){say("No hay un selector de imágenes instalado.");}});
        link=new EditText(this);link.setHint("http://…/q/…");link.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);link.setMaxLines(4);root.addView(link);
        add("Abrir enlace QR",()->lookup(link.getText().toString()));add("Direcciones LAN / ZeroTier / Radmin",()->settings());
        status=text("Orden: LAN → ZeroTier → Radmin. Hasta 5 segundos por dirección. La VPN debe estar conectada; se conservan los QR impresos.",16);status.setAccessibilityLiveRegion(android.view.View.ACCESSIBILITY_LIVE_REGION_POLITE);
        add("Cancelar búsqueda",()->{if(resolver!=null)resolver.cancel();});add("Volver",()->finish());
        text("Aplicaciones gestionadas, desarrolladas y administradas por Área de TI GMP · sistemas@grupomipan.com",12);
        if(Intent.ACTION_SEND.equals(getIntent().getAction())){String value=getIntent().getStringExtra(Intent.EXTRA_TEXT);if(value!=null){link.setText(value);lookup(value);}}
    }
    private int dp(int n){return (int)(n*getResources().getDisplayMetrics().density+.5f);}
    private TextView text(String s,int size){TextView v=new TextView(this);v.setText(s);v.setTextSize(size);v.setTextColor(0xff19304d);v.setPadding(0,dp(8),0,dp(8));root.addView(v);return v;}
    private void add(String s,Runnable action){Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setMinHeight(dp(52));root.addView(b,new LinearLayout.LayoutParams(-1,-2));b.setOnClickListener(v->{if(!busy||s.startsWith("Cancelar")||s.equals("Volver"))action.run();});}
    private void say(String value){runOnUiThread(()->{if(!closed)status.setText(value);});}
    private List<String> routes(){ArrayList<String> result=new ArrayList<>();for(int i=0;i<3;i++)result.add(prefs.getString("qr_route_"+i,InventoryQr.DEFAULTS[i]));return result;}
    private List<String> allowed(){List<String> result=routes();result.addAll(Arrays.asList(InventoryQr.DEFAULTS));String primary=prefs.getString("url","");if(!primary.isEmpty())result.add(primary);try{JSONArray urls=new JSONArray(prefs.getString("urls","[]"));for(int i=0;i<urls.length();i++)result.add(urls.getString(i));}catch(Exception ignored){}return result;}
    private void settings(){
        LinearLayout box=new LinearLayout(this);box.setOrientation(1);EditText[] inputs=new EditText[3];String[] names={"LAN","ZeroTier","Radmin"};List<String> values=routes();
        for(int i=0;i<3;i++){TextView t=new TextView(this);t.setText(names[i]);box.addView(t);inputs[i]=new EditText(this);inputs[i].setSingleLine(true);inputs[i].setText(values.get(i));box.addView(inputs[i]);}
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle("Rutas del inventario QR").setView(box).setNegativeButton("Cancelar",null).setPositiveButton("Guardar",null).create();
        dialog.setOnShowListener(d->dialog.getButton(-1).setOnClickListener(v->{try{String[] checked=new String[3];for(int i=0;i<3;i++){String value=inputs[i].getText().toString().trim();checked[i]=InventoryQr.origin(value);if(!value.equals(checked[i])&&!value.equals(checked[i]+"/"))throw new IOException("Usa solo protocolo, IP y puerto.");}SharedPreferences.Editor edit=prefs.edit();for(int i=0;i<3;i++)edit.putString("qr_route_"+i,checked[i]);edit.apply();dialog.dismiss();}catch(Exception e){say(e.getMessage());}}));dialog.show();
    }
    private void photo(){
        String name=UUID.randomUUID().toString().replace("-","")+".jpg";capture=Uri.parse("content://com.jad.print.qrcapture/"+name);
        Intent i=new Intent(MediaStore.ACTION_IMAGE_CAPTURE);i.putExtra(MediaStore.EXTRA_OUTPUT,capture);i.setClipData(ClipData.newRawUri("QR",capture));i.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION|Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try{startActivityForResult(i,PHOTO);}catch(ActivityNotFoundException e){say("No hay una aplicación de cámara. Elige una imagen o pega el enlace.");cleanup();}
    }
    @Override protected void onSaveInstanceState(Bundle state){super.onSaveInstanceState(state);if(capture!=null)state.putString("capture",capture.toString());}
    @Override protected void onActivityResult(int request,int result,Intent data){super.onActivityResult(request,result,data);if(request!=PHOTO&&request!=IMAGE)return;if(result!=RESULT_OK){if(request==PHOTO)cleanup();return;}Uri image=request==PHOTO?capture:data==null?null:data.getData();if(image==null){say("No se recibió la imagen.");return;}busy=true;say("Leyendo QR…");worker.execute(()->{try{String value=decode(image);runOnUiThread(()->{if(!closed)link.setText(value);});resolve(value);}catch(Exception e){say(e.getMessage()==null?"No se pudo leer el QR. Toma una foto más cercana y nítida.":e.getMessage());}finally{if(request==PHOTO)cleanup();busy=false;}});}
    private String decode(Uri uri)throws Exception{
        BitmapFactory.Options options=new BitmapFactory.Options();options.inJustDecodeBounds=true;try(InputStream in=getContentResolver().openInputStream(uri)){BitmapFactory.decodeStream(in,null,options);}
        if(options.outWidth<=0||options.outHeight<=0||options.outWidth>40000||options.outHeight>40000)throw new IOException("Imagen no válida.");
        options.inSampleSize=1;while(Math.max(options.outWidth,options.outHeight)/options.inSampleSize>2048)options.inSampleSize*=2;options.inJustDecodeBounds=false;
        Bitmap bitmap;try(InputStream in=getContentResolver().openInputStream(uri)){bitmap=BitmapFactory.decodeStream(in,null,options);}if(bitmap==null)throw new IOException("No se pudo abrir la imagen.");
        try{int w=bitmap.getWidth(),h=bitmap.getHeight();int[] pixels=new int[w*h];bitmap.getPixels(pixels,0,w,0,0,w,h);return QrImageDecoder.decode(pixels,w,h);}finally{bitmap.recycle();}
    }
    private void lookup(String value){if(busy)return;busy=true;worker.execute(()->{try{resolve(value);}catch(Exception e){say(e instanceof InterruptedException?"Búsqueda cancelada.":e.getMessage());}finally{busy=false;}});}
    private void resolve(String value)throws Exception{
        if(closed)return;InventoryQr task=new InventoryQr();resolver=task;String target=task.resolve(value,routes(),allowed(),prefs.getString("server_id",""),base->say("Comprobando "+base+"… (máximo 5 s)"));
        runOnUiThread(()->{if(!closed&&!task.isCancelled()){say("Ficha disponible. Abriendo navegador…");try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(target)));}catch(ActivityNotFoundException e){say("No hay navegador instalado.");}}});
    }
    private void cleanup(){Uri uri=capture;if(uri!=null){File f=new File(new File(getCacheDir(),"qr-capture"),uri.getLastPathSegment());f.delete();revokeUriPermission(uri,Intent.FLAG_GRANT_WRITE_URI_PERMISSION|Intent.FLAG_GRANT_READ_URI_PERMISSION);capture=null;}}
    @Override protected void onDestroy(){closed=true;if(resolver!=null)resolver.cancel();worker.shutdownNow();if(isFinishing())cleanup();super.onDestroy();}
}
