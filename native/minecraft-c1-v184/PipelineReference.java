package org.ps4java.launch;
import java.io.*;
import java.lang.reflect.*;
import java.util.concurrent.*;
import com.mojang.datafixers.util.Either;
/** Actual pipeline core with pinned-shape world/task/buffer boundaries, no GPU execution claim. */
public final class PipelineReference {
 static void check(boolean v,String m){if(!v)throw new AssertionError(m);}
 static Object create(String n,Class<?>[] types,Object...args)throws Exception{return Class.forName(n).getConstructor(types).newInstance(args);}
 static Object call(Object o,String n)throws Exception{return o.getClass().getMethod(n).invoke(o);}
 static String snapshot()throws Exception{ByteArrayOutputStream bytes=new ByteArrayOutputStream();ChunkPipeline.report(new PrintStream(bytes),1234);return bytes.toString("UTF-8");}
 static final class Buffer implements ChunkTraceBuffer {Object source,pending;public Object orbiscraft$source(){return source;}public void orbiscraft$source(Object x){source=x;}public void orbiscraft$pending(Object x){pending=x;}}
 static Buffer mesh(Object builder,Object task,Object section)throws Exception {
  Object enqueue=ChunkPipeline.enter(26,builder,task,null);ChunkPipeline.exit(enqueue,null,null);
  Object run=ChunkPipeline.enter(20,task,null,null);check(run!=null,"sampled actual task context");
  Object rebuild=ChunkPipeline.enter(21,task,null,null);ChunkPipeline.exit(rebuild,null,null);
  Buffer buffer=new Buffer();Object bind=ChunkPipeline.enter(28,section,null,null);check(bind!=null,"mesh context restored after nested rebuild");ChunkPipeline.exit(bind,buffer,null);check(buffer.source!=null,"buffer association captured");
  Object rendered=Class.forName("eie$b").getConstructor().newInstance();ChunkPipeline.scheduleUpload(rendered,buffer);ChunkPipeline.exit(run,CompletableFuture.completedFuture(null),null);check(ChunkPipeline.enter(28,null,null,null)==null,"no thread-local leak into rendering");
  Object upload=ChunkPipeline.enter(22,buffer,rendered,null);check(upload!=null,"queued rendered-buffer identity matched");ChunkPipeline.exit(upload,null,null);check(buffer.pending!=null,"successful upload enables one-shot draw");return buffer;
 }
 public static void main(String[] args)throws Exception{
  Class<?> worldType=Class.forName("cmm"),posType=Class.forName("clt"),builderType=Class.forName("fmp"),sectionType=Class.forName("fmp$c");
  Object world=create("cmm",new Class[]{String.class},"minecraft:overworld"),other=create("cmm",new Class[]{String.class},"minecraft:the_nether");
  Object pos=create("clt",new Class[]{int.class,int.class},0,0),chunk=create("ddx",new Class[]{posType},pos),holder=create("ahp",new Class[]{posType},pos);
  Object server=create("ahr",new Class[]{worldType},world),client=create("feu",new Class[]{worldType},world),builder=create("fmp",new Class[]{worldType},world);
  Object section=create("fmp$c",new Class[]{builderType},builder),task=create("fmp$c$b",new Class[]{sectionType},section);
  ChunkPipeline.phase("world");
  Object request=ChunkPipeline.enter(23,server,holder,null);ChunkPipeline.exit(request,CompletableFuture.completedFuture(Either.left(chunk)),null);
  Object generation=ChunkPipeline.enter(19,"minecraft:full",java.util.List.of(chunk),world);ChunkPipeline.exit(generation,CompletableFuture.completedFuture(Either.left(chunk)),null);
  Object light=ChunkPipeline.enter(10,Class.forName("aii").getConstructor().newInstance(),chunk,null);check(light!=null,"lighting uses weak chunk-to-world association");ChunkPipeline.exit(light,CompletableFuture.completedFuture(chunk),null);
  Object decode=ChunkPipeline.enter(25,client,ChunkPipeline.position(0,0),null);ChunkPipeline.exit(decode,chunk,null);
  Buffer buffer=mesh(builder,task,section);ChunkPipeline.frameStart();ChunkPipeline.draw(buffer.pending);ChunkPipeline.frameStop();String first=snapshot();check(first.contains("\"firstNonzeroDrawNs\":")&&!first.contains("\"firstNonzeroDrawNs\":0"),"post-decode queued mesh draw observed");
  Object failed=ChunkPipeline.enter(23,server,holder,null);ChunkPipeline.exit(failed,CompletableFuture.completedFuture(Either.right("unloaded")),null);
  Object netherServer=create("ahr",new Class[]{worldType},other);Object otherRequest=ChunkPipeline.enter(23,netherServer,holder,null);ChunkPipeline.exit(otherRequest,CompletableFuture.completedFuture(Either.left(chunk)),null);
  // An older pending mesh cannot certify delivery of a newer decoded packet.
  Buffer stale=mesh(builder,task,section);Object again=ChunkPipeline.enter(25,client,ChunkPipeline.position(0,0),null);ChunkPipeline.exit(again,chunk,null);ChunkPipeline.draw(stale.pending);
  String second=snapshot();check(second.contains("\"firstNonzeroDrawNs\":0"),"stale upload rejected for new delivery round");check(second.contains("\"futureFailuresOrUnloadedResults\":1"),"unloaded Either is not reported as success");check(second.contains("\"observerErrors\":0"),"no reflection/observer errors");check(second.contains("minecraft:the_nether"),"dimensions stay separate");
  check(second.contains("\"uploadedVertexPayloadBytes\":256")&&second.contains("\"uploadedIndexPayloadBytes\":48"),"vertex/index payload measured without ByteBuffer copies");
  Object untracked=new Object();ChunkPipeline.scheduleUpload(untracked,buffer);check(ChunkPipeline.enter(22,buffer,untracked,null)==null&&buffer.pending==null,"untracked work cannot reuse old buffer tags");
  for(int i=1;i<=1100;i++){Object p=create("clt",new Class[]{int.class,int.class},i*4,0),h=create("ahp",new Class[]{posType},p);ChunkPipeline.exit(ChunkPipeline.enter(23,server,h,null),CompletableFuture.completedFuture(Either.left(chunk)),null);}
  String bounded=snapshot();check(bounded.contains("\"trackedColumns\":1024")&&!bounded.contains("\"evictions\":0"),"bounded records with explicit evictions");check(bounded.contains("\"pixelVisibilityProven\":false"),"no fake visibility proof");
  System.out.println(first);System.out.println(second);System.out.println("PIPELINE_REFERENCE_PASS dimensions_nested_context_upload_identity_stale_round_failure_and_bounds physicalGpuExecuted=false");
 }
}
