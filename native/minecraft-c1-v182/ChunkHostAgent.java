package org.ps4java.launch;
import java.lang.instrument.*;
import java.security.ProtectionDomain;
/** PC-only: exercise the exact production wrappers with the retained signed-game host controller. */
public final class ChunkHostAgent {
 public static void premain(String unused,Instrumentation instrumentation){
  ChunkTimings.configure(false);
  instrumentation.addTransformer(new ClassFileTransformer(){
   public byte[] transform(ClassLoader loader,String name,Class<?> type,ProtectionDomain domain,byte[] original){
    if(name==null)return null;
    try{return ChunkProfileLoader.instrumentIfPlanned(name,original);}
    catch(Throwable error){error.printStackTrace();Runtime.getRuntime().halt(91);return null;}
   }
  });
  Thread dump=new Thread(()->{try {while(true){Thread.sleep(5000);ChunkTimings.dump(System.out,System.nanoTime());}}catch(InterruptedException normal){}},"PC chunk profile aggregation");dump.setDaemon(true);dump.start();
 }
}
