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
  var resolver=net.fabricmc.loader.api.FabricLoader.getInstance().getMappingResolver();
  String runtime=resolver.mapClassName("official","qr");String expectedName=resolver.unmapClassName("official",runtime);
  long before=System.nanoTime();for(int i=0;i<2000;i++)if(!resolver.unmapClassName("official",runtime).equals(expectedName))throw new AssertionError("Resolver changed");long baselineNs=System.nanoTime()-before;
  before=System.nanoTime();for(int i=0;i<2000;i++)if(!FabricNames.officialName(runtime).equals(expectedName))throw new AssertionError("Cached mapping changed");long cachedNs=System.nanoTime()-before;
  for(String name:new String[]{"qr","gu","ddx","dcb","dey","enn","hz"})if(!FabricNames.className(name).equals(resolver.mapClassName("official",name)))throw new AssertionError("Forward mapping changed");
  System.out.println("FABRIC_MAPPING_CACHE_REFERENCE_PASS exactResolverResults=true iterations=2000 baselineNs="+baselineNs+" cachedNs="+cachedNs+" physicalPs4=false "+FabricNames.cacheSnapshot());
  Files.writeString(directory.resolve("config/orbiscraft-streaming.properties"),"mesh.workers=1\nasync.nearby=false\n");StreamingPolicy.configure(directory);
  if(StreamingPolicy.importantFutures(false,sentinel)!=sentinel||StreamingPolicy.automaticWorkers(1,4)!=1)throw new AssertionError("Baseline switches");
  Files.writeString(directory.resolve("config/orbiscraft-streaming.properties"),"mesh.workers=6\n");try{StreamingPolicy.configure(directory);throw new AssertionError("Unbounded worker setting");}catch(IOException expected){}
  Files.delete(directory.resolve("config/orbiscraft-streaming.properties"));StreamingPolicy.configure(directory);
  long now=System.nanoTime();StreamTrace.configure(now);StreamTrace.phase("world");Object pos=StreamTrace.section(2,4,-3);
  Object action=StreamTrace.begin(23,null,pos,now+1_000_000);StreamTrace.end(action,Boolean.TRUE,null,now+2_000_000);
  Object request=StreamTrace.begin(32,null,StreamTrace.column(2,-3),now+3_000_000);StreamTrace.future(request,null,now+4_000_000);
  Object mesh=StreamTrace.begin(21,pos,null,now+5_000_000);StreamTrace.end(mesh,new Object(),null,now+6_000_000);
  Object activation=StreamTrace.begin(34,null,pos,now+7_000_000);StreamTrace.end(activation,null,null,now+8_000_000);
  Thread.sleep(12);StreamTrace.frameStart();StreamTrace.frameStop();Thread.sleep(2);StreamTrace.frameStart();StreamTrace.frameStop();
  ByteArrayOutputStream bytes=new ByteArrayOutputStream();StreamTrace.dump(new PrintStream(bytes,true,StandardCharsets.UTF_8),System.nanoTime()+6_000_000_000L);String log=bytes.toString(StandardCharsets.UTF_8);
  if(!log.contains("BLOCK_TRACE {")||!log.contains("CHUNK_TRACE {")||!log.contains("FRAME_WINDOW {")||!log.contains("\"successfulClientResult\":true")||!log.contains("\"observerErrors\":0"))throw new AssertionError("Trace sequence "+log);
  System.out.println("STREAMING_REFERENCE_PASS genuineSodiumClassesVerified=true immediateBarriersPreserved=true explicitUserThreadCountUnchanged=true boundedAutoWorkers=true baselineSwitches=true boundedBlockChunkFrameCorrelation=true physicalPs4=false fpsGainMeasured=false");
 }
}
