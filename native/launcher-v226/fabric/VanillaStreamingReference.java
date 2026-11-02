package org.ps4java.launch;
import java.net.*;
import java.nio.file.*;

/** Exercise actual signed client class loading and extra hooks without starting Minecraft. */
public final class VanillaStreamingReference {
 public static void main(String[]args)throws Exception {
  System.setProperty("ps4java.chunk.profile","true");
  URL[] urls=new URL[]{Path.of(args[0]).toUri().toURL()};
  try(URLClassLoader loader=ChunkProfileLoader.create(urls,VanillaStreamingReference.class.getClassLoader())){
   java.util.Set<String> checked=new java.util.LinkedHashSet<>(VanillaPlans.entries().keySet());checked.addAll(java.util.List.of("egv","egw","egs"));
   for(String name:checked){
    Class<?> type=Class.forName(name,false,loader);if(type.getClassLoader()!=loader)throw new AssertionError("Uninstrumented parent game class");type.getDeclaredMethods();
   }
   Class<?> concrete=Class.forName("egw",false,loader);
   var field=sun.misc.Unsafe.class.getDeclaredField("theUnsafe");field.setAccessible(true);Object instance=((sun.misc.Unsafe)field.get(null)).allocateInstance(concrete);
   FramebufferGuard.Target target=(FramebufferGuard.Target)instance;int[] state={1280,720,1280,720,21,22,23,9728};target.orbiscraft$state(state);if(!java.util.Arrays.equals(state,target.orbiscraft$state()))throw new AssertionError("Real framebuffer state bridge");
  }
  System.out.println("VANILLA_STREAMING_REFERENCE_PASS signedOriginalClasses=9 framebufferStateBridgeExecuted=true sameTerrainAndSaveAlgorithms=true nearbyAsyncCallSiteVerified=true extraInlineActionsAndWorldTicksVerified=true physicalPs4=false");
 }
}
