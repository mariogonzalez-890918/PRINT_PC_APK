package com.jad.print;

import android.Manifest;
import android.app.Activity;
import android.content.*;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.hardware.Camera;
import android.os.*;
import android.provider.Settings;
import android.view.*;
import android.widget.*;
import java.util.*;
import java.util.concurrent.*;

/** In-memory preview decoding; never captures, saves or uploads photos. */
@SuppressWarnings("deprecation")
public class LiveQrScannerActivity extends Activity implements SurfaceHolder.Callback {
    private final ExecutorService decoder=Executors.newSingleThreadExecutor();
    private final Handler main=new Handler(Looper.getMainLooper());
    private Camera camera;private SurfaceView preview;private FrameLayout viewport;
    private TextView status;private Button light;private boolean resumed,surfaceReady,done,decoding,torch,permissionRequested;
    private int width,height,generation,displayRotation;private long lastFrame;
    private ArrayList<String> allowed;
    private final Runnable focus=new Runnable(){public void run(){Camera c=camera;if(c!=null&&!done){try{if(Camera.Parameters.FOCUS_MODE_AUTO.equals(c.getParameters().getFocusMode()))c.autoFocus((ok,cam)->{});}catch(RuntimeException ignored){}main.postDelayed(this,1800);}}};
    @Override public void onCreate(Bundle state){
        super.onCreate(state);allowed=getIntent().getStringArrayListExtra("allowed");if(allowed==null)allowed=new ArrayList<>(Arrays.asList(InventoryQr.DEFAULTS));
        LinearLayout root=new LinearLayout(this);root.setOrientation(1);root.setBackgroundColor(0xff102c49);int p=dp(16);root.setPadding(p,p,p,p);setContentView(root);
        root.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(p+i.getSystemWindowInsetLeft(),p+i.getSystemWindowInsetTop(),p+i.getSystemWindowInsetRight(),p+i.getSystemWindowInsetBottom());return i;});
        TextView title=new TextView(this);title.setText("PRINTER-TAB · Escanear QR");title.setTextSize(22);title.setTextColor(Color.WHITE);root.addView(title);
        status=new TextView(this);status.setText("Apunta al QR y mantenlo dentro del recuadro. Se detecta automáticamente, sin tomar una foto.");status.setTextColor(Color.WHITE);status.setTextSize(16);status.setPadding(0,dp(12),0,dp(12));status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);root.addView(status);
        viewport=new FrameLayout(this);viewport.setBackgroundColor(Color.BLACK);root.addView(viewport,new LinearLayout.LayoutParams(-1,0,1));
        preview=new SurfaceView(this);viewport.addView(preview,new FrameLayout.LayoutParams(-1,-1,Gravity.CENTER));preview.getHolder().addCallback(this);
        viewport.addView(new View(this){protected void onDraw(Canvas c){super.onDraw(c);Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);paint.setColor(0xff55d9d0);paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(dp(3));float size=Math.min(getWidth(),getHeight())*.72f,left=(getWidth()-size)/2,top=(getHeight()-size)/2;c.drawRoundRect(left,top,left+size,top+size,dp(10),dp(10),paint);}},new FrameLayout.LayoutParams(-1,-1));
        viewport.addOnLayoutChangeListener((v,l,t,r,b,ol,ot,or,ob)->fitPreview());
        light=new Button(this);light.setText("Encender linterna");light.setAllCaps(false);light.setEnabled(false);root.addView(light);light.setOnClickListener(v->toggleTorch());
        Button permission=new Button(this);permission.setText("Permiso de cámara / Ajustes");permission.setAllCaps(false);root.addView(permission);permission.setOnClickListener(v->startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,android.net.Uri.parse("package:"+getPackageName()))));
        Button back=new Button(this);back.setText("Cancelar");back.setAllCaps(false);root.addView(back);back.setOnClickListener(v->finish());
    }
    private int dp(int value){return (int)(value*getResources().getDisplayMetrics().density+.5f);}
    @Override protected void onResume(){super.onResume();resumed=true;if(checkSelfPermission(Manifest.permission.CAMERA)==PackageManager.PERMISSION_GRANTED)open();else if(!permissionRequested){permissionRequested=true;requestPermissions(new String[]{Manifest.permission.CAMERA},71);}}
    @Override public void onRequestPermissionsResult(int request,String[] permissions,int[] grants){super.onRequestPermissionsResult(request,permissions,grants);if(request==71){if(grants.length>0&&grants[0]==PackageManager.PERMISSION_GRANTED)open();else status.setText("Permite el acceso a la cámara para detectar el QR. Puedes habilitarlo en Ajustes o volver para elegir una imagen o pegar el enlace.");}}
    @Override protected void onPause(){resumed=false;release();super.onPause();}
    @Override protected void onDestroy(){release();decoder.shutdownNow();super.onDestroy();}
    public void surfaceCreated(SurfaceHolder holder){surfaceReady=true;open();}
    public void surfaceChanged(SurfaceHolder holder,int format,int w,int h){fitPreview();}
    public void surfaceDestroyed(SurfaceHolder holder){surfaceReady=false;release();}
    private void open(){
        if(!resumed||!surfaceReady||done||camera!=null||checkSelfPermission(Manifest.permission.CAMERA)!=PackageManager.PERMISSION_GRANTED)return;
        try{
            int id=-1;Camera.CameraInfo info=new Camera.CameraInfo();for(int i=0;i<Camera.getNumberOfCameras();i++){Camera.getCameraInfo(i,info);if(info.facing==Camera.CameraInfo.CAMERA_FACING_BACK){id=i;break;}}
            if(id<0&&Camera.getNumberOfCameras()>0)id=0;if(id<0)throw new IllegalStateException("Sin cámara");Camera.getCameraInfo(id,info);camera=Camera.open(id);
            camera.setErrorCallback((error,c)->{release();status.setText("La cámara dejó de responder. Vuelve a abrir el lector; revisa que otra app no esté usando la cámara.");});
            Camera.Parameters params=camera.getParameters();List<Camera.Size> sizes=params.getSupportedPreviewSizes();Camera.Size chosen=null;long best=Long.MAX_VALUE;
            for(Camera.Size size:sizes){if(size.width>1920||size.height>1920)continue;long score=Math.abs((long)size.width*size.height-1280L*720);if(score<best){chosen=size;best=score;}}
            if(chosen==null)chosen=sizes.get(sizes.size()-1);width=chosen.width;height=chosen.height;params.setPreviewSize(width,height);params.setPreviewFormat(ImageFormat.NV21);
            List<String> modes=params.getSupportedFocusModes();if(modes!=null){if(modes.contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE))params.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE);else if(modes.contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_VIDEO))params.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_VIDEO);else if(modes.contains(Camera.Parameters.FOCUS_MODE_AUTO))params.setFocusMode(Camera.Parameters.FOCUS_MODE_AUTO);}
            camera.setParameters(params);int degrees=getWindowManager().getDefaultDisplay().getRotation()*90;
            displayRotation=info.facing==Camera.CameraInfo.CAMERA_FACING_FRONT?(360-(info.orientation+degrees)%360)%360:(info.orientation-degrees+360)%360;camera.setDisplayOrientation(displayRotation);
            camera.setPreviewDisplay(preview.getHolder());camera.setPreviewCallbackWithBuffer((data,c)->frame(data,c));
            int bytes=width*height*ImageFormat.getBitsPerPixel(ImageFormat.NV21)/8;camera.addCallbackBuffer(new byte[bytes]);camera.addCallbackBuffer(new byte[bytes]);camera.startPreview();
            List<String> flashes=params.getSupportedFlashModes();light.setEnabled(flashes!=null&&flashes.contains(Camera.Parameters.FLASH_MODE_TORCH));fitPreview();main.post(focus);
            status.setText("Apunta al QR. La lectura es automática; no se guarda ninguna foto.");
        }catch(Exception e){release();status.setText("No se pudo abrir la cámara. Revisa el permiso y cierra otras apps que la usen. También puedes volver y elegir una imagen o pegar el enlace.");}
    }
    private void fitPreview(){if(width<=0||height<=0||viewport.getWidth()==0||viewport.getHeight()==0)return;boolean swap=displayRotation==90||displayRotation==270;int w=swap?height:width,h=swap?width:height;float scale=Math.min(viewport.getWidth()/(float)w,viewport.getHeight()/(float)h);int fittedW=Math.round(w*scale),fittedH=Math.round(h*scale);if(preview.getLayoutParams().width!=fittedW||preview.getLayoutParams().height!=fittedH)preview.setLayoutParams(new FrameLayout.LayoutParams(fittedW,fittedH,Gravity.CENTER));}
    private void frame(byte[] data,Camera source){
        if(camera!=source||done)return;long now=SystemClock.elapsedRealtime();if(decoding||now-lastFrame<250){source.addCallbackBuffer(data);return;}
        decoding=true;lastFrame=now;int epoch=generation,w=width,h=height;
        decoder.execute(()->{String value=null;try{value=QrImageDecoder.decodeFrame(data,w,h);}catch(Exception ignored){}final String result=value;main.post(()->{
            if(epoch!=generation||camera!=source)return;decoding=false;
            if(result!=null){try{InventoryQr.token(result,allowed);done=true;setResult(RESULT_OK,new Intent().putExtra("qr",result));release();finish();return;}catch(Exception e){status.setText("El código detectado no es un QR de inventario del servidor configurado. Apunta a una etiqueta PRINTER-TAB.");}}
            if(camera==source&&!done)try{source.addCallbackBuffer(data);}catch(RuntimeException ignored){}
        });});
    }
    private void toggleTorch(){if(camera==null)return;try{Camera.Parameters p=camera.getParameters();p.setFlashMode(torch?Camera.Parameters.FLASH_MODE_OFF:Camera.Parameters.FLASH_MODE_TORCH);camera.setParameters(p);torch=!torch;light.setText(torch?"Apagar linterna":"Encender linterna");}catch(RuntimeException e){status.setText("No se pudo cambiar la linterna.");}}
    private void release(){generation++;decoding=false;main.removeCallbacks(focus);Camera c=camera;camera=null;if(c!=null){try{c.setPreviewCallbackWithBuffer(null);c.stopPreview();}catch(RuntimeException ignored){}try{c.release();}catch(RuntimeException ignored){}}torch=false;if(light!=null){light.setEnabled(false);light.setText("Encender linterna");}}
}
