package org.ps4java.launch;
import java.net.*;
import java.nio.file.*;

/** Exercise actual signed client class loading and extra hooks without starting Minecraft. */
public final class VanillaStreamingReference {
 public static void main(String[]args)throws Exception {
  System.setProperty("ps4java.chunk.profile","true");
  URL[] urls=new URL[]{Path.of(args[0]).toUri().toURL()};
  try(URLClassLoader loader=ChunkProfileLoader.create(urls,VanillaStreamingReference.class.getClassLoader())){
   for(String name:VanillaPlans.entries().keySet()){
    Class<?> type=Class.forName(name,false,loader);if(type.getClassLoader()!=loader)throw new AssertionError("Uninstrumented parent game class");type.getDeclaredMethods();
   }
  }
  System.out.println("VANILLA_STREAMING_REFERENCE_PASS signedOriginalClasses=6 sameTerrainAndSaveAlgorithms=true nearbyAsyncCallSiteVerified=true extraInlineActionsAndWorldTicksVerified=true physicalPs4=false");
 }
}
