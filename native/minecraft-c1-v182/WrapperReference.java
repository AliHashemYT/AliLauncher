package org.ps4java.launch;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.concurrent.CompletableFuture;
public final class WrapperReference extends ClassLoader {
 private Class<?> define(byte[] bytes){return defineClass("org.ps4java.launch.CoarseFixture",bytes,0,bytes.length);}
 private static void check(boolean v){if(!v)throw new AssertionError();}
 public static void main(String[] args)throws Exception {
  ChunkTimings.configure(false);ChunkTimings.phase("world-loading",System.nanoTime());
  ChunkProfileLoader.Plan[] plans={new ChunkProfileLoader.Plan(3,"integer","(II)I",-1),new ChunkProfileLoader.Plan(4,"wide","(JI)J",-1),new ChunkProfileLoader.Plan(5,"floating","(D)D",-1),new ChunkProfileLoader.Plan(6,"reference","(Ljava/lang/Object;)Ljava/lang/Object;",0),new ChunkProfileLoader.Plan(7,"failure","(Ljava/lang/RuntimeException;)V",0),new ChunkProfileLoader.Plan(8,"future","(Ljava/util/concurrent/CompletableFuture;)Ljava/util/concurrent/CompletableFuture;",0),new ChunkProfileLoader.Plan(9,"locked","()Z",-1)};
  byte[] input=Files.readAllBytes(Path.of(args[0]));Class<?> c=new WrapperReference().define(ChunkProfileLoader.instrument(input,"org/ps4java/launch/CoarseFixture",plans));Object instance=c.getConstructor().newInstance(),reference=new Object();
  check(c.getMethod("integer",int.class,int.class).invoke(instance,7,-3).equals(214));
  check(c.getMethod("wide",long.class,int.class).invoke(null,0x123456789L,9).equals(0x123456789L*65537L+9));
  check(c.getMethod("floating",double.class).invoke(instance,10.0).equals(1.25));
  check(c.getMethod("reference",Object.class).invoke(instance,reference)==reference);
  check(c.getMethod("locked").invoke(instance).equals(true));
  RuntimeException expected=new RuntimeException("same exception object");try{c.getMethod("failure",RuntimeException.class).invoke(instance,expected);throw new AssertionError();}catch(InvocationTargetException wrapped){check(wrapped.getCause()==expected);}
  CompletableFuture<String> future=new CompletableFuture<>();check(c.getMethod("future",CompletableFuture.class).invoke(instance,future)==future);check(!future.isDone());future.complete("unchanged");check(future.join().equals("unchanged"));
  try{ChunkProfileLoader.instrumentIfPlanned("dhn",new byte[]{0,1,2});throw new AssertionError();}catch(SecurityException correct){}
  ChunkTimings.dump(System.out,System.nanoTime());System.out.println("WRAPPER_REFERENCE_PASS wide_slots return_identity exception_identity monitor future malformed_hash");
 }
}
