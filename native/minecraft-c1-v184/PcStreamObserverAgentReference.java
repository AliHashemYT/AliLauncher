package org.ps4java.launch;
import java.lang.instrument.Instrumentation;
/** PC test supplement only; excluded from the target observer JAR. */
public final class PcStreamObserverAgentReference {
 public static void premain(String args,Instrumentation instrumentation){
  Thread t=new Thread(()->{long origin=System.nanoTime();ChunkPipeline.originNs=origin;for(;;)try{Thread.sleep(5000);ChunkPipeline.report(System.out,(System.nanoTime()-origin)/1000000L);}catch(InterruptedException stop){return;}},"PC exact stream aggregation");t.setDaemon(true);t.start();
 }
}
