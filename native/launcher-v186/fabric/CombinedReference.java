package org.ps4java.fabric;
import java.lang.reflect.*;
import java.util.*;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.api.ClientModInitializer;
/** Genuine mod resolution and transformed-game verification, NOT a PS4 gameplay benchmark. */
public final class CombinedReference {
 public static void main(String[] args)throws Exception{
  BootReference.main(args);ClassLoader target=Thread.currentThread().getContextClassLoader();
  for(String required:new String[]{"fabric-api","lithium","ferritecore","orbiscraft_controller"})if(!FabricLoader.getInstance().isModLoaded(required))throw new AssertionError("Missing real mod "+required);
  Class<?> client=Class.forName(FabricBoot.className("enn"),false,target);
  boolean injected=false;for(Method m:client.getDeclaredMethods())if(m.getName().contains("orbiscraft")&&m.getName().contains("controller"))injected=true;
  if(!injected)throw new AssertionError("Controller mixin was not injected");
  boolean controller=false;
  for(var entry:FabricLoader.getInstance().getEntrypointContainers("client",ClientModInitializer.class))if(entry.getProvider().getMetadata().getId().equals("orbiscraft_controller")){
   entry.getEntrypoint().onInitializeClient();controller=true;
  }
  if(!controller)throw new AssertionError("Controller initializer missing");
  System.out.println("FABRIC_COMBINED_REFERENCE_PASS realModMetadata=true realMinecraftMixinResolution=true controllerInitializer=true physicalPadNotExercised=true rendererNotExercised=true fullGameNotStarted=true");
 }
}
