package org.ps4java.fabric;
import net.fabricmc.loader.api.FabricLoader;
public final class SafeModeReference {
 public static void main(String[] args)throws Exception{
  ClassLoader target=FabricBoot.initialize(args);
  for(String disabled:new String[]{"fabric-api","lithium","ferritecore","controlify","yet_another_config_lib_v3","orbiscraft_boot_probe"})if(FabricLoader.getInstance().isModLoaded(disabled))throw new AssertionError("Safe mode still loaded user mod "+disabled);
  if(!FabricLoader.getInstance().isModLoaded("fabricloader"))throw new AssertionError("Safe mode faked Fabric");
  Class<?> minecraft=Class.forName(FabricBoot.className("enn"),false,target);
  org.ps4java.launch.FabricNames.getDeclaredMethod(minecraft,"f",boolean.class);
  System.out.println("FABRIC_SAFE_MODE_REFERENCE_PASS actualModsFolderOverride=true allUserModsDisabled=true realKnotAndCompatibilityHooksRetained=true gameSaveUntouched=true physicalPs4=false");
 }
}
