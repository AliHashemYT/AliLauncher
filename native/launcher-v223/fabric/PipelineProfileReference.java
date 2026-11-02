package org.ps4java.fabric;
import java.lang.reflect.*;
import java.util.concurrent.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import org.ps4java.launch.*;

public final class PipelineProfileReference {
 public static final class Fixture {
  public Object echo(Object value){return value;}
  public int number(int x){return x*7+3;}
  public long wide(long x){return x^0x1122334455667788L;}
  public double real(double x){return x*2.5;}
  public Object fail(RuntimeException error){throw error;}
  public Object caught(RuntimeException error){try{throw error;}catch(RuntimeException same){return same;}}
  public int nested(int count){return count==0?0:1+nested(count-1);}
  public CompletableFuture<?> future(CompletableFuture<?> value){return value;}
 }
 private static final class Loader extends ClassLoader {
  Loader(){super(PipelineProfileReference.class.getClassLoader());}
  Class<?> install(byte[] bytes){return defineClass(Fixture.class.getName(),bytes,0,bytes.length);}
 }
 public static void exercise(ClassLoader knot)throws Exception {
  System.setProperty("ps4java.chunk.profile","true");ChunkTimings.configure(false);ChunkTimings.phase("world",System.nanoTime());
  String path=Fixture.class.getName().replace('.','/')+".class";
  byte[] original;try(InputStream in=PipelineProfileReference.class.getClassLoader().getResourceAsStream(path)){original=in.readAllBytes();}
  PipelineProfile.Plan[] plans={new PipelineProfile.Plan(21,"echo","(Ljava/lang/Object;)Ljava/lang/Object;",0),new PipelineProfile.Plan(21,"number","(I)I",-1),new PipelineProfile.Plan(21,"wide","(J)J",-1),new PipelineProfile.Plan(21,"real","(D)D",-1),new PipelineProfile.Plan(21,"fail","(Ljava/lang/RuntimeException;)Ljava/lang/Object;",0),new PipelineProfile.Plan(21,"caught","(Ljava/lang/RuntimeException;)Ljava/lang/Object;",0),new PipelineProfile.Plan(21,"nested","(I)I",-1),new PipelineProfile.Plan(20,"future","(Ljava/util/concurrent/CompletableFuture;)Ljava/util/concurrent/CompletableFuture;",0)};
  Class<?> type=new Loader().install(PipelineProfile.inline(original,plans));Object object=type.getConstructor().newInstance();
  Object sentinel=new Object();if(type.getMethod("echo",Object.class).invoke(object,sentinel)!=sentinel)throw new AssertionError("Reference return changed");
  if(!Integer.valueOf(38).equals(type.getMethod("number",int.class).invoke(object,5)))throw new AssertionError("Int changed");
  if(!Long.valueOf(91L^0x1122334455667788L).equals(type.getMethod("wide",long.class).invoke(object,91L)))throw new AssertionError("Long changed");
  if(!Double.valueOf(7.5).equals(type.getMethod("real",double.class).invoke(object,3.0)))throw new AssertionError("Double changed");
  RuntimeException error=new RuntimeException("identity-sentinel");
  try{type.getMethod("fail",RuntimeException.class).invoke(object,error);throw new AssertionError("Exception hidden");}catch(InvocationTargetException expected){if(expected.getCause()!=error)throw new AssertionError("Exception identity changed");}
  if(type.getMethod("caught",RuntimeException.class).invoke(object,error)!=error)throw new AssertionError("Existing catch changed");
  if(!Integer.valueOf(80).equals(type.getMethod("nested",int.class).invoke(object,80)))throw new AssertionError("Recursion/overflow changed");
  CompletableFuture<Object> future=new CompletableFuture<>();if(type.getMethod("future",CompletableFuture.class).invoke(object,future)!=future)throw new AssertionError("Future replaced");future.complete(sentinel);
  var buffer=new ByteArrayOutputStream();ChunkTimings.dump(new PrintStream(buffer,true,StandardCharsets.UTF_8),System.nanoTime());String result=buffer.toString(StandardCharsets.UTF_8);
  if(!result.contains("\"stage\":\"mesh.rebuild\"")||!result.contains("\"failed\":1")||!result.contains("\"futureCompleted\":1")||result.contains("\"active\":1,"))throw new AssertionError("Incomplete span accounting "+result);
  for(String name:PipelineProfile.targets())Class.forName(name,false,knot).getDeclaredMethods();
  if(!PipelineProfile.installed().containsAll(PipelineProfile.targets()))throw new AssertionError("Uninstalled real profile classes "+PipelineProfile.targets().stream().filter(n->!PipelineProfile.installed().contains(n)).toList());
  System.out.println("PIPELINE_PROFILE_REFERENCE_PASS actualKnotClasses="+PipelineProfile.installed().size()+" unchangedNames=true primitiveReferenceAndFutureIdentity=true exceptionIdentity=true existingCatch=true nestedOverflowBalanced=true physicalPs4=false perChunkSpeedupClaimed=false");
 }
}
