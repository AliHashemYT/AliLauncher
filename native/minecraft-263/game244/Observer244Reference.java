/* AliLauncher — created and maintained by AliHashemYT. Host JVM only. */
package org.alilauncher.port263;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.CountDownLatch;
public final class Observer244Reference {
    public static void main(String[] args)throws Exception{
        PrintStream old=System.out;ByteArrayOutputStream direct=new ByteArrayOutputStream(),filtered=new ByteArrayOutputStream();
        CountDownLatch ready=new CountDownLatch(1),release=new CountDownLatch(1);
        Thread watched=new Thread(()->{ready.countDown();try{release.await();}catch(InterruptedException e){Thread.currentThread().interrupt();}},"private-account-label-must-never-appear");watched.start();ready.await();
        System.setOut(new PrintStream(direct,true,StandardCharsets.UTF_8));StartupObserver244.start();
        System.setOut(new PrintStream(filtered,true,StandardCharsets.UTF_8));
        java.lang.reflect.Field sink=StartupObserver244.class.getDeclaredField("capturedOutput");sink.setAccessible(true);PrintStream captured=(PrintStream)sink.get(null);
        StartupObserver244.snapshot(watched,captured);String text=direct.toString(StandardCharsets.UTF_8);
        if(!text.contains("ALI244_THREAD_SNAPSHOT_BEGIN")||!text.contains("state=WAITING")||!text.contains("main=true")||!text.contains("CountDownLatch#await")||filtered.size()!=0)throw new AssertionError("Captured output did not survive game stdout replacement");
        if(text.contains("private-account-label")||text.contains(".java")||text.contains(".class"))throw new AssertionError("Private thread label/source path exposed");
        StartupObserver244.stop();java.lang.reflect.Field worker=StartupObserver244.class.getDeclaredField("observer");worker.setAccessible(true);((Thread)worker.get(null)).join(2000);if(((Thread)worker.get(null)).isAlive())throw new AssertionError("Observer did not stop");
        release.countDown();watched.join(2000);System.setOut(old);old.println("OBSERVER244_REFERENCE_PASSED capturedSinkSurvivesReplacement=true actualWaitingStack=true noPrivateNames=true cooperativeStop=true");
    }
}
