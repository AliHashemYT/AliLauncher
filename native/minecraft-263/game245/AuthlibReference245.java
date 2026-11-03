/* AliLauncher by AliHashemYT. Host-only genuine Authlib behavior reference. */
package org.alilauncher.port263;
import java.net.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.function.*;
import com.mojang.authlib.services.RetryableFetch;
public final class AuthlibReference245 {
    private static final class Observed extends ScheduledThreadPoolExecutor{
        volatile Throwable failure;
        final CountDownLatch done=new CountDownLatch(1);
        Observed(){super(1,r->{Thread t=new Thread(r,"host-fixture");t.setDaemon(true);return t;});}
        protected void afterExecute(Runnable task,Throwable error){
            super.afterExecute(task,error);
            if(task instanceof Future<?> f&&f.isDone())try{f.get();}catch(ExecutionException e){failure=e.getCause();}catch(Exception e){failure=e;}
            done.countDown();
        }
    }
    public static void main(String[] args)throws Exception{
        URL fixture=URI.create("https://fixture.invalid/discovery").toURL();
        Observed failed=new Observed();Supplier<String> value=RetryableFetch.fetch(()->fixture,failed,url->{throw new UnsatisfiedLinkError("synthetic_unresolved_JNI");},"fallback",1,1);
        if(!failed.done.await(3,TimeUnit.SECONDS)||!(failed.failure instanceof UnsatisfiedLinkError))throw new AssertionError("Scheduled linkage failure was not retained");
        CompletableFuture<String> blocked=new CompletableFuture<>();Thread waiter=new Thread(()->blocked.complete(value.get()),"host-waiter");waiter.setDaemon(true);waiter.start();
        try{blocked.get(150,TimeUnit.MILLISECONDS);throw new AssertionError("Authlib readiness unexpectedly completed after Error");}catch(TimeoutException expected){}
        failed.shutdownNow();
        Observed ordinary=new Observed();Supplier<String> fallback=RetryableFetch.fetch(()->null,ordinary,url->Optional.empty(),"fallback",1,1);
        if(!ordinary.done.await(3,TimeUnit.SECONDS)||!"fallback".equals(fallback.get()))throw new AssertionError("Normal no-result completion changed");ordinary.shutdownNow();
        System.out.println("AUTHLIB245_REFERENCE_PASSED actualAuthlib=true scheduledLinkageErrorLeavesReadinessPending=true normalFallbackPreserved=true");
        if(args.length==1&&args[0].equals("public-https")&&NetworkStartup245.verify()!=0)throw new AssertionError("Host public HTTPS did not return online metadata");
    }
}
