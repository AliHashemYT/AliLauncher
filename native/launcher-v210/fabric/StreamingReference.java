package org.ps4java.fabric;
import org.ps4java.launch.*;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;
import java.io.*;
import java.nio.charset.StandardCharsets;

/** Genuine Sodium class verification plus bounded trace/policy contracts; no host FPS claim. */
public final class StreamingReference {
 public static void exercise(ClassLoader knot)throws Exception {
  Path directory=Files.createTempDirectory("orbis-stream-reference-");Files.createDirectory(directory.resolve("config"));StreamingPolicy.configure(directory);
  Object sentinel=new LinkedList<>();
  if(StreamingPolicy.importantFutures(false,sentinel)!=null||StreamingPolicy.importantFutures(true,sentinel)!=sentinel)throw new AssertionError("Explicit immediate barrier changed");
  if(StreamingPolicy.automaticWorkers(1,4)!=2||StreamingPolicy.automaticWorkers(1,1)!=1)throw new AssertionError("Worker ceiling");
  Class<?> builder=Class.forName("me.jellysquid.mods.sodium.client.render.chunk.compile.ChunkBuilder",false,knot);Method automatic=builder.getDeclaredMethod("getOptimalThreadCount");automatic.setAccessible(true);
  int actual=(int)automatic.invoke(null);if(actual<1||actual>Runtime.getRuntime().availableProcessors())throw new AssertionError("Actual Sodium auto worker path");
  Class.forName("me.jellysquid.mods.sodium.client.render.chunk.RenderSectionManager",false,knot).getDeclaredMethods();
  // Exercise the transformed genuine builder and its genuine task/future objects, without GPU work.
  var unsafeField=sun.misc.Unsafe.class.getDeclaredField("theUnsafe");unsafeField.setAccessible(true);var unsafe=(sun.misc.Unsafe)unsafeField.get(null);
  Class<?> section=Class.forName("me.jellysquid.mods.sodium.client.render.chunk.RenderSection",false,knot),rebuild=Class.forName("me.jellysquid.mods.sodium.client.render.chunk.tasks.ChunkRenderRebuildTask",false,knot);
  Class<?> kind=Class.forName("me.jellysquid.mods.sodium.client.render.chunk.ChunkUpdateType",true,knot);Field pending=section.getDeclaredField("pendingUpdate");pending.setAccessible(true);
  Object ordinarySection=unsafe.allocateInstance(section),editSection=unsafe.allocateInstance(section);
  pending.set(ordinarySection,kind.getField("INITIAL_BUILD").get(null));pending.set(editSection,kind.getField("IMPORTANT_REBUILD").get(null));
  var makeTask=rebuild.getDeclaredConstructors()[0];Object ordinaryTask=makeTask.newInstance(ordinarySection,null,0),editTask=makeTask.newInstance(editSection,null,0);
  Class<?> sodium=Class.forName("me.jellysquid.mods.sodium.client.SodiumClientMod",true,knot);Field config=sodium.getDeclaredField("CONFIG");config.setAccessible(true);Object savedConfig=config.get(null);
  config.set(null,Class.forName("me.jellysquid.mods.sodium.client.gui.SodiumGameOptions",true,knot).getConstructor().newInstance());
  Object actualBuilder=builder.getConstructors()[0].newInstance(new Object[]{null});Field queueField=builder.getDeclaredField("buildQueue"),running=builder.getDeclaredField("running");queueField.setAccessible(true);running.setAccessible(true);
  ((java.util.concurrent.atomic.AtomicBoolean)running.get(actualBuilder)).set(true);Deque<?> queue=(Deque<?>)queueField.get(actualBuilder);if(!(queue instanceof MeshWorkQueue))throw new AssertionError("Priority constructor not active");
  Method schedule=builder.getMethod("schedule",rebuild.getSuperclass());
  var normal=(java.util.concurrent.CompletableFuture<?>)schedule.invoke(actualBuilder,ordinaryTask);
  Object important=kind.getField("IMPORTANT_REBUILD").get(null);if(MeshWorkQueue.editBudget(0,important,actualBuilder)!=1)throw new AssertionError("Reserved edit slot unavailable");
  List<java.util.concurrent.CompletableFuture<?>> edits=new ArrayList<>();for(int i=0;i<6;i++)edits.add((java.util.concurrent.CompletableFuture<?>)schedule.invoke(actualBuilder,editTask));
  if(MeshWorkQueue.editBudget(0,important,actualBuilder)!=0||MeshWorkQueue.editBudget(3,important,actualBuilder)!=3)throw new AssertionError("Unbounded edit admission");
  Field future=queue.peek().getClass().getDeclaredField("future");future.setAccessible(true);
  for(int i=0;i<4;i++)if(future.get(queue.remove())!=edits.get(i))throw new AssertionError("Urgent FIFO priority lost");
  if(future.get(queue.remove())!=normal)throw new AssertionError("Background starved");
  edits.get(4).cancel(true);Object cancelled=queue.remove();if(future.get(cancelled)!=edits.get(4)||!edits.get(4).isCancelled())throw new AssertionError("Cancellation/future replaced");
  if(future.get(queue.remove())!=edits.get(5)||!queue.isEmpty())throw new AssertionError("Job lost");
  Class<?> empty=Class.forName("me.jellysquid.mods.sodium.client.render.chunk.tasks.ChunkRenderEmptyBuildTask",false,knot);
  Object emptyTask=empty.getConstructors()[0].newInstance(editSection,0);
  var behind=(java.util.concurrent.CompletableFuture<?>)schedule.invoke(actualBuilder,ordinaryTask);var emptyFuture=(java.util.concurrent.CompletableFuture<?>)schedule.invoke(actualBuilder,emptyTask);
  if(future.get(queue.remove())!=emptyFuture||future.get(queue.remove())!=behind)throw new AssertionError("Last solid block / empty section priority lost");
  MeshWorkQueue<Integer> concurrent=new MeshWorkQueue<>();Set<Integer> seen=java.util.concurrent.ConcurrentHashMap.newKeySet();
  Thread producer=new Thread(()->{for(int i=0;i<10000;i++)concurrent.add(i);});producer.start();List<Thread> consumers=new ArrayList<>();java.util.concurrent.atomic.AtomicReference<Throwable> threadFailure=new java.util.concurrent.atomic.AtomicReference<>();
  for(int n=0;n<3;n++){Thread t=new Thread(()->{while(producer.isAlive()||!concurrent.isEmpty()){Integer value=concurrent.poll();if(value!=null&&!seen.add(value))threadFailure.compareAndSet(null,new AssertionError("Duplicate mesh job"));Thread.yield();}});consumers.add(t);t.start();}
  producer.join();for(Thread t:consumers)t.join();if(seen.size()!=10000||threadFailure.get()!=null)throw new AssertionError("Lost/duplicate concurrent job",threadFailure.get());
  if(!MeshWorkQueue.snapshot().contains("\"classificationErrors\":0"))throw new AssertionError("Actual task identity failed "+MeshWorkQueue.snapshot());
  System.out.println("MESH_PRIORITY_REFERENCE_PASS actualSodiumConstructor=true actualTasksAndFutures=true emptySectionPriority=true urgentFifo=true backgroundAfterFour=true cancellationPreserved=true concurrentExactlyOnce=10000 physicalPs4=false");

  var resolver=net.fabricmc.loader.api.FabricLoader.getInstance().getMappingResolver();
  String runtime=resolver.mapClassName("official","qr");String expectedName=resolver.unmapClassName("official",runtime);
  long before=System.nanoTime();for(int i=0;i<2000;i++)if(!resolver.unmapClassName("official",runtime).equals(expectedName))throw new AssertionError("Resolver changed");long baselineNs=System.nanoTime()-before;
  before=System.nanoTime();for(int i=0;i<2000;i++)if(!FabricNames.officialName(runtime).equals(expectedName))throw new AssertionError("Cached mapping changed");long cachedNs=System.nanoTime()-before;
  for(String name:new String[]{"qr","gu","ddx","dcb","dey","enn","hz"})if(!FabricNames.className(name).equals(resolver.mapClassName("official",name)))throw new AssertionError("Forward mapping changed");
  System.out.println("FABRIC_MAPPING_CACHE_REFERENCE_PASS exactResolverResults=true iterations=2000 baselineNs="+baselineNs+" cachedNs="+cachedNs+" physicalPs4=false "+FabricNames.cacheSnapshot());
  Files.writeString(directory.resolve("config/orbiscraft-streaming.properties"),"mesh.workers=1\nasync.nearby=false\n");StreamingPolicy.configure(directory);
  if(StreamingPolicy.importantFutures(false,sentinel)!=sentinel||StreamingPolicy.automaticWorkers(1,4)!=1)throw new AssertionError("Baseline switches");
  Object baselineBuilder=builder.getConstructors()[0].newInstance(new Object[]{null});if(queueField.get(baselineBuilder)instanceof MeshWorkQueue)throw new AssertionError("Baseline FIFO switch lost");
  Files.writeString(directory.resolve("config/orbiscraft-streaming.properties"),"mesh.workers=6\n");try{StreamingPolicy.configure(directory);throw new AssertionError("Unbounded worker setting");}catch(IOException expected){}
  Files.delete(directory.resolve("config/orbiscraft-streaming.properties"));StreamingPolicy.configure(directory);
  long now=System.nanoTime();StreamTrace.configure(now);StreamTrace.phase("world");Object pos=StreamTrace.section(2,4,-3);
  Object action=StreamTrace.begin(23,null,pos,now+1_000_000);StreamTrace.end(action,Boolean.TRUE,null,now+2_000_000);
  Object request=StreamTrace.begin(32,null,StreamTrace.column(2,-3),now+3_000_000);StreamTrace.future(request,null,now+4_000_000);
  Object mesh=StreamTrace.begin(21,pos,null,now+5_000_000);StreamTrace.end(mesh,new Object(),null,now+6_000_000);
  Object activation=StreamTrace.begin(34,null,pos,now+7_000_000);StreamTrace.end(activation,null,null,now+8_000_000);
  Thread.sleep(12);StreamTrace.frameStart();StreamTrace.frameStop();Thread.sleep(2);StreamTrace.frameStart();StreamTrace.frameStop();
  // Later same-section updates must not rewrite a completed block-action chain.
  Object late=StreamTrace.begin(21,pos,null,now+30_000_000);StreamTrace.end(late,null,null,now+31_000_000);
  ByteArrayOutputStream bytes=new ByteArrayOutputStream();StreamTrace.dump(new PrintStream(bytes,true,StandardCharsets.UTF_8),System.nanoTime()+6_000_000_000L);String log=bytes.toString(StandardCharsets.UTF_8);
  if(!log.contains("BLOCK_TRACE {")||!log.contains("CHUNK_TRACE {")||!log.contains("FRAME_WINDOW {")||!log.contains("\"successfulClientResult\":true")||!log.contains("\"observerErrors\":0"))throw new AssertionError("Trace sequence "+log);
  if(!log.contains("\"meshCompleteFromActionUs\":5000"))throw new AssertionError("Completed action rewritten "+log);
  config.set(null,savedConfig);
  System.out.println("STREAMING_REFERENCE_PASS genuineSodiumClassesVerified=true immediateBarriersPreserved=true explicitUserThreadCountUnchanged=true boundedAutoWorkers=true baselineSwitches=true boundedBlockChunkFrameCorrelation=true physicalPs4=false fpsGainMeasured=false");
 }
}
