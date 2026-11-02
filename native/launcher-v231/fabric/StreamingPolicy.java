package org.ps4java.launch;
import java.io.*;
import java.nio.file.*;
import java.util.*;

/** Per-instance experiment switches. No resolution/distance/heap/world changes. */
public final class StreamingPolicy {
 private static volatile boolean configured,asyncNearby=true;
 private static volatile int meshWorkers=2;
 public static void configure(Path game)throws IOException {
  Properties values=new Properties();Path file=game.resolve("config/orbiscraft-streaming.properties");
  if(Files.exists(file,LinkOption.NOFOLLOW_LINKS)){
   if(Files.isSymbolicLink(file)||!Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)||Files.size(file)>4096)throw new IOException("Unsafe streaming settings");
   try(InputStream in=Files.newInputStream(file,LinkOption.NOFOLLOW_LINKS)){values.load(in);}
  }
  String workers=values.getProperty("mesh.workers","2"),async=values.getProperty("async.nearby","true");
  if(!Set.of("1","2").contains(workers)||!Set.of("true","false").contains(async))throw new IOException("Streaming settings require mesh.workers=1/2 and async.nearby=true/false");
  meshWorkers=Integer.parseInt(workers);asyncNearby=Boolean.parseBoolean(async);configured=true;
  System.out.println("ORBIS_STREAM_POLICY meshWorkers="+meshWorkers+" asyncNearby="+asyncNearby+" explicitUserThreadCountPreserved=true heapDistanceResolutionUnchanged=true");
 }
 public static Object importantFutures(boolean allImmediately,Object futures){return configured&&asyncNearby&&!allImmediately?null:futures;}
 public static int automaticWorkers(int upstream,int reported){return !configured?upstream:Math.min(Math.max(1,reported),Math.max(upstream,meshWorkers));}
 public static boolean configured(){return configured;}
 public static boolean priorityEdits(){return configured&&asyncNearby;}
 public static boolean vanillaAsync(){return configured;}
}
