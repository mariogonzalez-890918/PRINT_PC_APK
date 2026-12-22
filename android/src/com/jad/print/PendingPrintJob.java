package com.jad.print;

import android.app.job.*;
import android.content.ComponentName;
import android.content.Context;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;

/** Android keeps this work eligible even when the PRINTER-TAB screen is closed. */
public final class PendingPrintJob extends JobService {
    private static final int ID=8766;
    private static final Object SCHEDULER_LOCK=new Object();
    private static boolean running,requeue;
    private final Handler main=new Handler(Looper.getMainLooper());
    private int generation;
    static void schedule(Context c){
        synchronized(SCHEDULER_LOCK){
        if(running){requeue=true;return;}
        try{
            JobScheduler scheduler=(JobScheduler)c.getSystemService(Context.JOB_SCHEDULER_SERVICE);
            if(scheduler==null)return;
            JobInfo.Builder builder=new JobInfo.Builder(ID,new ComponentName(c,PendingPrintJob.class))
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPersisted(true).setBackoffCriteria(10000,JobInfo.BACKOFF_POLICY_EXPONENTIAL);
            int result=JobScheduler.RESULT_FAILURE;
            if(Build.VERSION.SDK_INT>=31){builder.setExpedited(true);result=scheduler.schedule(builder.build());}
            if(result==JobScheduler.RESULT_FAILURE){if(Build.VERSION.SDK_INT>=31)builder.setExpedited(false);scheduler.schedule(builder.build());}
        }catch(RuntimeException ignored){/* PrintService's direct upload/retry remains available. */}
        }
    }
    @Override public boolean onStartJob(JobParameters parameters){
        final int current=++generation;
        synchronized(SCHEDULER_LOCK){running=true;requeue=false;}
        new Thread(()->{boolean retry;
            try{retry=PrintOutbox.drain(this);}catch(Exception error){retry=true;}
            final boolean again=retry;main.post(()->{synchronized(SCHEDULER_LOCK){if(generation==current){jobFinished(parameters,again||requeue);running=false;}}});
        },"printer-tab-pending-upload").start();return true;
    }
    @Override public boolean onStopJob(JobParameters parameters){synchronized(SCHEDULER_LOCK){generation++;running=false;}return true;}
}
