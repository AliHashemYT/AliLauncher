package org.ps4java.fabric;
import java.nio.file.*;
import net.fabricmc.loader.api.FabricLoader;
/** Genuine upstream pack discovery, Knot/Mixin transforms and resource bytes. No game Main. */
public final class FoReference {
 public static void main(String[]args)throws Exception{
  BootReference.main(args);var loader=FabricLoader.getInstance();var target=Thread.currentThread().getContextClassLoader();
  for(String id:new String[]{"controlify","sodium","lithium","ferritecore","fabric-api","iris","indium","immediatelyfast","entityculling","modmenu"})if(!loader.isModLoaded(id))throw new AssertionError("Missing real pack mod "+id);
  if(!loader.getModContainer("controlify").orElseThrow().getMetadata().getVersion().getFriendlyString().equals("1.6.0+1.20"))throw new AssertionError("Pack Controlify was replaced");
  if(loader.isModLoaded("orbiscraft_controller"))throw new AssertionError("Custom controller mod");
  int roots=0,reads=0,entrypoints=0;
  for(var mod:loader.getAllMods()){
   roots+=mod.getRootPaths().size();
   var metadata=mod.findPath("fabric.mod.json");if(metadata.isPresent()){if(Files.readAllBytes(metadata.get()).length<2)throw new AssertionError();reads++;}
   // Resolve authentic entrypoint classes without calling native GL/game startup.
   if(mod instanceof net.fabricmc.loader.impl.ModContainerImpl){
    var meta=((net.fabricmc.loader.impl.ModContainerImpl)mod).getInfo();
    for(String key:new String[]{"main","client"})for(var entry:meta.getEntrypoints(key)){
     String value=entry.getValue().split("::",2)[0];if(!entry.getAdapter().equals("default"))continue;
     Class.forName(value,false,target);entrypoints++;
    }
   }
  }
  Class.forName(FabricBoot.className("enn"),false,target).getDeclaredMethods();
  Class.forName(FabricBoot.className("fmz"),false,target); // GameRenderer: real renderer-facing mixins.
  if(roots<80||reads<80)throw new AssertionError("Pack resource coverage too small");
  System.out.println("FO_REFERENCE_PASS mods="+loader.getAllMods().size()+" roots="+roots+" metadataReads="+reads+" entrypointClasses="+entrypoints+" realPack=5.2.8 fullGameStarted=false physicalPS4=false");
 }
}
