package org.ps4java.launch;
import java.nio.file.*;
import java.io.*;
public final class InstanceSelectionReference{
 public static void main(String[]args)throws Exception{
  Path root=Path.of(args[0]).toRealPath();System.setProperty("ps4java.launcher.root",root.toString());System.setProperty("ps4java.launcher.reference","true");
  Path inst=root.resolve("instances/i-test");Files.createDirectories(inst.resolve("game"));
  for(String d:new String[]{"saves","mods","config","resourcepacks","shaderpacks","screenshots","logs"})Files.createDirectory(inst.resolve("game/"+d));
  Files.writeString(root.resolve("selected.ini"),"id=i-test\nsafe=1\n");Files.writeString(inst.resolve("instance.ini"),"schema=1\nid=i-test\nminecraft=1.20.1\nloader=vanilla\n");
  Path game=InstanceSelection.game(root);if(!game.equals(inst.resolve("game")))throw new AssertionError("wrong game directory");
  Path archive=root.resolve("run.log");try(OutputStream out=InstanceSelection.output(archive.toString(),game)){out.write("same-run-evidence".getBytes());}
  if(!Files.readString(archive).equals(Files.readString(game.resolve("logs/orbis-run.log"))))throw new AssertionError("log copies differ");
  Files.writeString(root.resolve("selected.ini"),"id=../../outside\n");boolean rejected=false;try{InstanceSelection.game(root);}catch(IOException expected){rejected=true;}if(!rejected)throw new AssertionError("escape accepted");
  Files.writeString(root.resolve("selected.ini"),"id=i-test\n");Files.writeString(inst.resolve("instance.ini"),"schema=1\nid=i-test\nminecraft=1.21\nloader=vanilla\n");rejected=false;try{InstanceSelection.game(root);}catch(IOException expected){rejected=true;}if(!rejected)throw new AssertionError("wrong version accepted");
  Files.writeString(inst.resolve("instance.ini"),"schema=1\nid=i-test\nminecraft=1.20.1\nloader=fabric\n");rejected=false;try{InstanceSelection.game(root);}catch(IOException expected){rejected=true;}if(!rejected)throw new AssertionError("unverified Fabric enabled");
  System.out.println("INSTANCE_SELECTION_PASS isolated_game_directory_duplicate_log_no_escape_wrong_version_and_unverified_fabric_rejected");
 }
}
