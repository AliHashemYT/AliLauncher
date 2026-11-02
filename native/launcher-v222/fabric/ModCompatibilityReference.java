package org.ps4java.fabric;
import java.lang.reflect.*;
import java.util.*;
import java.util.jar.JarFile;
import net.fabricmc.loader.api.FabricLoader;
import org.ps4java.launch.ModCompatibility;
import org.ps4java.launch.OrbisControllerIdentity;

/** Runs actual transformed Controlify methods against IF's actual API contracts.
 * API receiver is a counting fixture; this does not claim GL batching or PS4 input passed. */
public final class ModCompatibilityReference {
 public static void exercise(ClassLoader target)throws Exception{
  Class<?> api=Class.forName("net.raphimc.immediatelyfastapi.ImmediatelyFastApi",true,target);
  Class<?> access=Class.forName("net.raphimc.immediatelyfastapi.ApiAccess",false,target);
  Class<?> batching=Class.forName("net.raphimc.immediatelyfastapi.BatchingAccess",false,target);
  int[] counts={0,0};boolean[] active={false};
  Object batch=Proxy.newProxyInstance(target,new Class<?>[]{batching},(p,m,a)->{
   switch(m.getName()){
    case "beginHudBatching":if(active[0])throw new AssertionError("Nested batching");active[0]=true;counts[0]++;return null;
    case "endHudBatching":if(!active[0])throw new AssertionError("Unmatched batching");active[0]=false;counts[1]++;return null;
    case "isHudBatching":return active[0];
    default:throw new AssertionError("Unexpected batching API "+m.getName());
   }
  });
  Object impl=Proxy.newProxyInstance(target,new Class<?>[]{access},(p,m,a)->{
   if(m.getName().equals("getBatching"))return batch;throw new AssertionError("Unexpected API "+m.getName());
  });
  // Knot/preLaunch has already initialized the genuine IF implementation. Temporarily
  // replace only the receiver in this PC fixture to verify dispatch without a GL context.
  Field receiver=api.getDeclaredField("API_IMPL");receiver.setAccessible(true);
  Object originalReceiver=receiver.get(null);if(originalReceiver==null)throw new AssertionError("Real IF initialization absent");
  receiver.set(null,impl);
  Class<?> compat=Class.forName("dev.isxander.controlify.compatibility.immediatelyfast.ImmediatelyFastCompat",true,target);
  Method begin=compat.getMethod("beginHudBatching"),end=compat.getMethod("endHudBatching");
  try{for(int i=0;i<10000;i++){begin.invoke(null);end.invoke(null);}}
  finally{receiver.set(null,originalReceiver);}
  if(counts[0]!=10000||counts[1]!=10000||active[0])throw new AssertionError("Batching calls lost");
  Class<?> hid=Class.forName("dev.isxander.controlify.hid.ControllerHIDService",false,target);
  hid.getDeclaredMethods(); // JVM verifies the actual injected DS4 branch and original fallback.
  Class<?> type=Class.forName("dev.isxander.controlify.controller.ControllerType",true,target);
  Object ds4=type.getConstructor(String.class,String.class,String.class,boolean.class,boolean.class).newInstance("DualShock 4",null,"dualshock4",false,false);
  Object unknown=type.getField("UNKNOWN").get(null);
  if(OrbisControllerIdentity.selectPlatformType(true,ds4,unknown)!=ds4||OrbisControllerIdentity.selectPlatformType(false,ds4,unknown)!=unknown||OrbisControllerIdentity.selectPlatformType(true,unknown,unknown)!=unknown)throw new AssertionError("Non-HID platform type selection");
  Class.forName("dev.isxander.controlify.controller.AbstractController",false,target).getDeclaredConstructors();
  if(!type.getMethod("themeId").invoke(ds4).equals("dualshock4"))throw new AssertionError("Theme");
  String guid="5053344a415641000000000000000001";
  if(!OrbisControllerIdentity.matches("Orbis DualShock 4",guid,true)
   ||OrbisControllerIdentity.matches("Generic",guid,true)
   ||OrbisControllerIdentity.matches("Orbis DualShock 4","054c0000",true)
   ||OrbisControllerIdentity.matches("Orbis DualShock 4",guid,false))throw new AssertionError("Platform identity not exact");
  var origin=FabricLoader.getInstance().getModContainer("controlify").orElseThrow().getOrigin().getPaths().get(0);
  try(JarFile jar=new JarFile(origin.toFile())){
   if(jar.stream().noneMatch(e->e.getName().startsWith("assets/controlify/")&&e.getName().contains("dualshock4")))throw new AssertionError("Real PS glyph resources absent");
   String name="dev.isxander.controlify.compatibility.immediatelyfast.ImmediatelyFastCompat";
   byte[] raw=jar.getInputStream(jar.getJarEntry(name.replace('.','/')+".class")).readAllBytes();
   if(ModCompatibility.transform("unrelated.Class",raw)!=raw)throw new AssertionError("Unrelated class changed");
   raw[raw.length-1]^=1;
   if(ModCompatibility.transform(name,raw)!=raw)throw new AssertionError("Unknown revision patched");
  }
  System.out.println("MOD_COMPAT_REFERENCE_PASS actualControlifyMethods=true actualIFPublicApi=true matchedBatchPairs=10000 ds4BytecodeVerified=true platformIdentityExact=true realDualshockGlyphsPresent=true unknownHashUntouched=true physicalPs4=false realGLBatching=false");
 }
}
