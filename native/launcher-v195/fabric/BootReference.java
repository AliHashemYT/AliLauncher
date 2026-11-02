package org.ps4java.fabric;
import java.lang.reflect.*;
import net.fabricmc.loader.api.FabricLoader;
/** Does not open a desktop window or claim a GPU/gameplay result. Exercises real Knot and Mixin. */
public final class BootReference {
 public static void main(String[] args)throws Exception{
  ClassLoader target=FabricBoot.initialize(args);
  if(!FabricLoader.getInstance().isModLoaded("orbiscraft_boot_probe"))throw new AssertionError("Mod discovery failed");
  Object pre=FabricLoader.getInstance().getObjectShare().get("orbiscraft:prelaunch");
  if(!Boolean.TRUE.equals(pre))throw new AssertionError("Real prelaunch entrypoint did not run");
  String shared=FabricBoot.className("aa");
  Class<?> game=Class.forName(shared,true,target);
  if(game.getClassLoader()!=target)throw new AssertionError("Game not owned by Knot");
  for(String preserved:new String[]{"org.lwjgl.glfw.GLFW","org.lwjgl.opengl.GL","org.ps4java.launch.TransitionHooks"}){
   Class<?> inherited=Class.forName(preserved,false,target),parent=Class.forName(preserved,false,BootReference.class.getClassLoader());
   if(inherited!=parent)throw new AssertionError("Native callback class lost parent identity: "+preserved);
  }
  Method probe=game.getDeclaredMethod("orbiscraft$mixinProof");probe.setAccessible(true);String value=(String)probe.invoke(null);
  if(!"real-knot-mixin".equals(value))throw new AssertionError("Mixin injection failed");
  if(!Boolean.TRUE.equals(FabricLoader.getInstance().getObjectShare().get("orbiscraft:client-init"))) {
   // Client entrypoints run from the original game's initialization. This reference intentionally
   // stops before native GL; do not misrepresent prelaunch as successful Minecraft client startup.
   System.out.println("FABRIC_CLIENT_ENTRYPOINT_NOT_EXECUTED_NO_GAME_START_REQUESTED");
  }
  try{FabricBoot.initialize(args);throw new AssertionError("Duplicate session accepted");}catch(IllegalStateException expected){}
  Class<?> minecraft=Class.forName(FabricBoot.className("enn"),false,target);
  if(!org.ps4java.launch.FabricNames.getField(minecraft,"z").getName().equals(FabricBoot.fieldName("enn","z","Leuq;")))throw new AssertionError("Observer field mapping");
  if(!org.ps4java.launch.FabricNames.getMethod(minecraft,"N").getName().equals(FabricBoot.methodName("enn","N","()Lenn;")))throw new AssertionError("Observer method mapping");
  Method frameMethod=org.ps4java.launch.FabricNames.getDeclaredMethod(minecraft,"f",boolean.class);
  if(!frameMethod.getName().equals(FabricBoot.methodName("enn","f","(Z)V")))throw new AssertionError("Original frame method identity changed");
  System.out.println("FABRIC_BOOT_REFERENCE_PASS genuineKnot=true namespace=intermediary discoveredMod=true prelaunch=true transformedGameClass=true nativeLwjglParentIdentity=true callbackParentIdentity=true observerReflectionMapping=true clientGameplay=false physicalPs4=false");
 }
}
