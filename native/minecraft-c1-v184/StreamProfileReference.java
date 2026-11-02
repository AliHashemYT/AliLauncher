package org.ps4java.launch;
import java.nio.file.*;
public final class StreamProfileReference {
 public static void main(String[] args)throws Exception{
  Path root=Path.of(args[0]);Path game=Files.createDirectories(root.resolve("game"));
  if(!StreamProfile.select(game.toString(),true).equals(game.toRealPath()))throw new AssertionError("optimized selection changed");
  boolean rejected=false;try{StreamProfile.select(game.toString(),false);}catch(java.io.IOException expected){rejected=true;}if(!rejected)throw new AssertionError("missing control must not reuse original");
  Path control=Files.createDirectories(root.resolve("vanilla-game"));Files.writeString(game.resolve("sentinel"),"original");Files.writeString(control.resolve("sentinel"),"control");
  if(!StreamProfile.select(game.toString(),false).equals(control.toRealPath()))throw new AssertionError("control selection");
  if(!Files.readString(game.resolve("sentinel")).equals("original")||!Files.readString(control.resolve("sentinel")).equals("control"))throw new AssertionError("selection wrote save data");
  System.out.println("STREAM_PROFILE_REFERENCE_PASS selected_prepared_sibling_without_writes missing_control_rejected");
 }
}
