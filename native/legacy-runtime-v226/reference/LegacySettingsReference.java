package org.ps4java.legacy.reference;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.ps4java.legacy.LegacyRenderSettings;
/** Executes the actual one-time settings migration against isolated synthetic instances. */
public final class LegacySettingsReference {
 static void check(boolean value){if(!value)throw new AssertionError();}
 static Path game(Path root,String id)throws Exception{Path game=root.resolve(id);Files.createDirectories(game.resolve("config"));Files.createDirectories(game.resolve("saves/test/region"));Files.writeString(game.resolve("saves/test/region/marker"),"WORLD_MUST_NOT_CHANGE");return game;}
 public static void main(String[] args)throws Exception{
  Path root=Path.of(args[0]);Path game=game(root,"existing"),options=game.resolve("options.txt");
  byte[] original="renderDistance:12\r\nfancyGraphics:true\r\nuseVbo:false\r\nfullscreen:true\r\n".getBytes(StandardCharsets.UTF_8);Files.write(options,original);
  LegacyRenderSettings.prepare(game);String migrated=Files.readString(options);check(migrated.equals(new String(original,StandardCharsets.UTF_8).replace("useVbo:false","useVbo:true")));
  List<Path> backups;try(var list=Files.list(game.resolve("config"))){backups=list.filter(p->p.getFileName().toString().startsWith("options-before-")).toList();}check(backups.size()==1&&Arrays.equals(Files.readAllBytes(backups.get(0)),original));
  long stamp=Files.getLastModifiedTime(options).toMillis();LegacyRenderSettings.prepare(game);check(Files.getLastModifiedTime(options).toMillis()==stamp);
  Files.writeString(options,migrated.replace("useVbo:true","useVbo:false"));LegacyRenderSettings.prepare(game);check(Files.readString(options).contains("useVbo:false")); // explicit later setting retained
  check(Files.readString(game.resolve("saves/test/region/marker")).equals("WORLD_MUST_NOT_CHANGE"));
  Path fresh=game(root,"fresh");LegacyRenderSettings.prepare(fresh);check(Files.readString(fresh.resolve("options.txt")).equals("useVbo:true\n"));
  Path duplicate=game(root,"duplicate");Files.writeString(duplicate.resolve("options.txt"),"useVbo:false\nuseVbo:true\n");try{LegacyRenderSettings.prepare(duplicate);throw new AssertionError();}catch(java.io.IOException expected){}check(!Files.exists(duplicate.resolve("config/orbiscraft-legacy-vbo-2.18.ini")));
  Path unsafe=game(root,"unsafe");Files.createDirectory(unsafe.resolve("options.txt"));try{LegacyRenderSettings.prepare(unsafe);throw new AssertionError();}catch(java.io.IOException expected){}
  int[] dimensions=org.ps4java.legacy.LegacyResolution.prepare(game);check(dimensions[0]==1920&&dimensions[1]==1080);check(org.ps4java.legacy.LegacyResolution.prepare(game)[0]==1920);check(Files.readString(game.resolve("saves/test/region/marker")).equals("WORLD_MUST_NOT_CHANGE"));
  System.out.println("LEGACY_SETTINGS_PASS exactOtherOptionsAndWorldPreserved=true backupOriginal=true idempotent=true laterUserChoicePreserved=true malformedRejected=true physicalPS4=false");
 }
}
