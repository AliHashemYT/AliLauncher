package org.ps4java.fabric;
import java.lang.reflect.*;
import net.fabricmc.loader.api.FabricLoader;
/** Genuine resolution/transform verification; no synthetic controller initializer replaces Controlify. */
public final class CombinedReference {
 public static void main(String[] args)throws Exception{
  BootReference.main(args);ClassLoader target=Thread.currentThread().getContextClassLoader();
  for(String required:new String[]{"fabric-api","lithium","ferritecore","controlify","yet_another_config_lib_v3"})if(!FabricLoader.getInstance().isModLoaded(required))throw new AssertionError("Missing upstream mod "+required);
  if(FabricLoader.getInstance().isModLoaded("orbiscraft_controller"))throw new AssertionError("Substitute controller mod still present");
  Class<?> manager=Class.forName("dev.isxander.controlify.controllermanager.GLFWControllerManager",false,target);
  Class.forName("dev.isxander.controlify.driver.glfw.GLFWGamepadDriver",false,target);
  int gameArgument=java.util.Arrays.asList(args).indexOf("--gameDir");if(gameArgument<0)throw new AssertionError("Game directory missing");
  String config=java.nio.file.Files.readString(java.nio.file.Path.of(args[gameArgument+1],"config/controlify.json"));
  Object gson=Class.forName("dev.isxander.controlify.config.ControlifyConfig",true,target).getField("GSON").get(null);
  Method parse=gson.getClass().getMethod("fromJson",String.class,Class.class),encode=gson.getClass().getMethod("toJson",Object.class);
  java.util.Map<?,?> tree=(java.util.Map<?,?>)parse.invoke(gson,config,java.util.Map.class);
  Class<?> settings=Class.forName("dev.isxander.controlify.config.GlobalSettings",true,target);
  Object decoded=parse.invoke(gson,(String)encode.invoke(gson,tree.get("global")),settings);
  if(settings.getField("loadVibrationNatives").getBoolean(decoded)||!settings.getField("vibrationOnboarded").getBoolean(decoded))throw new AssertionError("Upstream config did not select the no-SDL route");
  // Resolve actual renderer/screen transforms, stopping before native game construction.
  Class.forName(FabricBoot.className("enn"),false,target).getDeclaredMethods();
  int roots=0,metadataReads=0;
  for(var mod:FabricLoader.getInstance().getAllMods()){
   var paths=mod.getRootPaths();roots+=paths.size();
   for(var path:paths)if(path.getFileSystem()!=java.nio.file.FileSystems.getDefault()&&!path.getFileSystem().isReadOnly())throw new AssertionError("Writable mod resource root");
   var metadata=mod.findPath("fabric.mod.json");if(metadata.isPresent()){byte[] bytes=java.nio.file.Files.readAllBytes(metadata.get());if(bytes.length<2||bytes[0]!='{')throw new AssertionError("Resource bytes unavailable");metadataReads++;}
  }
  if(roots<60||metadataReads<60)throw new AssertionError("Real mod roots not exercised");
  System.out.println("FABRIC_RESOURCE_ROOTS_PASS roots="+roots+" metadataReads="+metadataReads+" actualGameMainStarted=false physicalPS4=false");
  System.out.println("FABRIC_COMBINED_REFERENCE_PASS upstreamControlify=true glfwFallbackClassPresent=true actualUpstreamConfigDecoded=true customControllerMod=false fullGameStarted=false physicalPs4=false controllerInputVerified=false");
 }
}
