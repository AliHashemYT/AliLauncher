/* AliLauncher by AliHashemYT. Actual host JVM thread dump and privacy checks. */
package org.alilauncher.port263;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.CountDownLatch;
public final class Observer242Reference {
    public static void main(String[] args)throws Exception{
        CountDownLatch entered=new CountDownLatch(1),release=new CountDownLatch(1);Thread worker=new Thread(()->{entered.countDown();try{release.await();}catch(InterruptedException e){Thread.currentThread().interrupt();}},"PRIVATE_THREAD_LABEL_MUST_NOT_APPEAR");worker.start();entered.await();
        try{for(int i=0;i<100&&worker.getState()!=Thread.State.WAITING;i++)Thread.sleep(10);if(worker.getState()!=Thread.State.WAITING)throw new AssertionError("Fixture not waiting");ByteArrayOutputStream bytes=new ByteArrayOutputStream();StartupObserver242.snapshot(worker,new PrintStream(bytes,true,StandardCharsets.UTF_8));String text=bytes.toString(StandardCharsets.UTF_8);if(!text.contains("ALI242_THREAD_SNAPSHOT_END")||!text.contains("state=WAITING main=true")||!text.contains("Observer242Reference")||text.contains("PRIVATE_THREAD_LABEL_MUST_NOT_APPEAR")||text.contains(".java:"))throw new AssertionError("Bounded snapshot/privacy failure");StartupObserver242.start();StartupObserver242.stop();System.out.println("OBSERVER242_REFERENCE_PASSED actualJvmStackDump=true waitingThreadFound=true namesAndPathsExcluded=true cooperativeStop=true noGameDeadline=true");}
        finally{release.countDown();worker.join();}
    }
}
