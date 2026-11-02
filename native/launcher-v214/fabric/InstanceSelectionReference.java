package org.ps4java.launch;
import java.nio.file.*;
import java.util.*;
public final class InstanceSelectionReference {
 public static void main(String[] args)throws Exception{
  Path root=Path.of(args[0]).toAbsolutePath();Path instance=root.resolve("instances/i-legacy-1"),game=instance.resolve("game");
  for(String part:new String[]{"saves","mods","config","resourcepacks","shaderpacks","screenshots","logs"})Files.createDirectories(game.resolve(part));
  Files.writeString(root.resolve("selected.ini"),"id=i-legacy-1\nsafe=1\n");
  Files.writeString(instance.resolve("instance.ini"),"schema=2\nid=i-legacy-1\nloader=fabric\nfabricLoader=0.16.14\nminecraft=1.20.1\n");
  Path sentinel=game.resolve("mods/unchanged-sentinel.jar");Files.writeString(sentinel,"PC fixture, never installed on console");
  System.setProperty("ps4java.launcher.root",root.toString());System.setProperty("ps4java.launcher.reference","true");
  if(!InstanceSelection.game(game).equals(game.toRealPath()))throw new AssertionError();
  if(!"0".equals(System.getProperty("ps4java.instance.safe"))||!Path.of(System.getProperty("fabric.modsFolder")).equals(game.resolve("mods")))throw new AssertionError();
  if(!Files.readString(sentinel).equals("PC fixture, never installed on console"))throw new AssertionError();
  if(Files.exists(instance.resolve("safe-mode-empty-mods")))throw new AssertionError();
  System.out.println("INSTANCE_SELECTION_REFERENCE_PASS legacySafeFlagIgnored=true installedModsPreserved=true physicalPs4=false");
 }
}
