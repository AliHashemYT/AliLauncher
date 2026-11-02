package org.ps4java.fabric.probe;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.entrypoint.PreLaunchEntrypoint;
public final class ProbeMod implements PreLaunchEntrypoint {
 public void onPreLaunch(){FabricLoader.getInstance().getObjectShare().put("orbiscraft:prelaunch",Boolean.TRUE);System.out.println("ORBIS_FABRIC_MOD_PRELAUNCH orbiscraft_boot_probe@1.0.0");}
}
