package org.ps4java.legacy.reference;
import java.nio.file.*;
import java.util.*;
import org.ps4java.legacy.LegacyJoypad;
/** Host-only personal-cache install and non-destructive failure tests. */
public final class JoypadInstallReference {
 public static void main(String[] args)throws Exception{
  Path content=Path.of(args[0]),game=Path.of(args[1]);Files.createDirectories(game.resolve("mods"));Files.createDirectories(game.resolve("config"));Files.createDirectories(game.resolve("saves/untouched"));Path sentinel=game.resolve("saves/untouched/marker");Files.writeString(sentinel,"world unchanged");
  LegacyJoypad.prepare(content,game,"LegacyRef");Path jar=game.resolve("mods/"+LegacyJoypad.FILE),config=game.resolve("config/JoypadSplitscreenMod.cfg");byte[] first=Files.readAllBytes(jar);String text=Files.readString(config);if(!text.contains("S:JoyName=Orbis DualShock 4")||!text.contains("I:JoyNo=0"))throw new AssertionError();
  Files.writeString(config,text+"\n# preserve user settings\n");LegacyJoypad.prepare(content,game,"LegacyRef");if(!Files.readString(config).endsWith("# preserve user settings\n")||!Arrays.equals(first,Files.readAllBytes(jar)))throw new AssertionError();
  Files.write(jar,new byte[]{1,2,3});boolean reject=false;try{LegacyJoypad.prepare(content,game,"LegacyRef");}catch(java.io.IOException expected){reject=expected.getMessage().contains("integrity mismatch");}if(!reject||Files.size(jar)!=3)throw new AssertionError("Damaged mod silently overwritten");
  reject=false;try{LegacyJoypad.prepare(content,game,"../not-a-profile");}catch(java.io.IOException expected){reject=true;}if(!reject||!Files.readString(sentinel).equals("world unchanged"))throw new AssertionError();
  System.out.println("JOYPAD_INSTALL_PASS genuine_hashes=true idempotent=true user_config_preserved=true corrupted_existing_jar_rejected=true username_escape_rejected=true worlds_unchanged=true");
 }
}
