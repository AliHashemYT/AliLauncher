package org.ps4java.fabric;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import net.fabricmc.loader.api.FabricLoader;
import org.ps4java.services.Json;

/** One-time configuration migration for genuine Controlify's existing GLFW fallback.
 * No mod code, controller bindings, gamepad mappings or world files are replaced. */
public final class ControlifyProfilePolicy {
 static final String VERSION="1.6.0+1.20";
 static final String SHA="dc15458c8b628ae500533cab988122512ab58c0206ee49e253db837dbfa35eb7";
 static final String BACKUP="controlify.orbis-2.00.original.json";
 static final String RECEIPT="controlify.orbis-2.00.migration.json";
 static final int LIMIT=1024*1024;
 private ControlifyProfilePolicy(){}
 public static void initialize()throws Exception{
  var loader=FabricLoader.getInstance();var mod=loader.getModContainer("controlify");
  if(mod.isEmpty())return;
  if(!"/data/ps4java/launcher/v1".equals(System.getProperty("ps4java.launcher.root","")))return;
  Path game=loader.getGameDir().toRealPath();Path instances=Path.of("/data/ps4java/launcher/v1/instances").toRealPath();
  if(!game.startsWith(instances)||!game.getFileName().toString().equals("game")||!game.getParent().getFileName().toString().matches("i-[a-z0-9-]{1,45}"))throw new IOException("Controlify instance boundary");
  if(!VERSION.equals(mod.get().getMetadata().getVersion().getFriendlyString())){
   System.out.println("ORBIS_CONTROLIFY_CONFIG status=unrecognized-version configurationUnchanged=true");return;
  }
  var paths=mod.get().getOrigin().getPaths();
  if(paths.size()!=1||!hash(read(paths.get(0),16*1024*1024)).equals(SHA))throw new IOException("Controlify upstream JAR verification");
  String result=apply(game);
  System.out.println("ORBIS_CONTROLIFY_CONFIG status="+result+" backend=upstream-GLFW oneTimeMigration=true bindingsPreserved=true");
 }
 static String apply(Path supplied)throws Exception{
  Path game=supplied.toRealPath();Path config=game.resolve("config");directory(config);
  if(!config.toRealPath().equals(config))throw new IOException("Controlify configuration directory boundary");
  Path file=config.resolve("controlify.json"),backup=config.resolve(BACKUP),receipt=config.resolve(RECEIPT);
  boolean present=Files.exists(file,LinkOption.NOFOLLOW_LINKS);
  byte[] original=present?read(file,LIMIT):new byte[0];String before=hash(original);
  if(Files.exists(receipt,LinkOption.NOFOLLOW_LINKS)){
   Map<String,Object> old=Json.object(Json.parse(new String(read(receipt,4096),StandardCharsets.UTF_8)));
   if(!"2.00-glfw-v1".equals(old.get("policy")))throw new IOException("Controlify migration receipt policy");
   String first=Json.text(old,"before",""),after=Json.text(old,"after","");
   if(!first.matches("[0-9a-f]{64}")||!after.matches("[0-9a-f]{64}"))throw new IOException("Controlify migration receipt hashes");
   if(!hash(read(backup,LIMIT)).equals(first))throw new IOException("Controlify original backup changed");
   if(before.equals(after))return "already-applied";
   if(!before.equals(first))return "subsequent-user-settings-preserved";
   // Interrupted before the config rename: regenerate only from the unchanged original.
   byte[] replacement=updated(original);
   if(!hash(replacement).equals(after))throw new IOException("Controlify migration recovery mismatch");
   replace(file,replacement);return "recovered-interrupted-migration";
  }
  byte[] replacement=updated(original); // Parse/validate before touching any file.
  if(Files.exists(backup,LinkOption.NOFOLLOW_LINKS)){
   if(!hash(read(backup,LIMIT)).equals(before))throw new IOException("Controlify backup conflict; settings preserved");
  }else create(backup,original);
  Map<String,Object> record=Json.map("policy","2.00-glfw-v1","before",before,"after",hash(replacement),"originalPresent",present);
  // Immutable transaction record precedes config replacement, allowing a bounded retry.
  create(receipt,(Json.encode(record)+"\n").getBytes(StandardCharsets.UTF_8));
  replace(file,replacement);return "applied";
 }
 private static byte[] updated(byte[] original)throws IOException{
  Map<String,Object> root=original.length==0?Json.map():Json.object(Json.parse(new String(original,StandardCharsets.UTF_8)));
  Map<String,Object> global=root.containsKey("global")?Json.object(root.get("global")):Json.map();
  // The pack's delegate_setup postpones discovery. SDL desktop natives are not Orbis natives.
  global.put("delegate_setup",false);global.put("load_vibration_natives",false);global.put("vibration_onboarded",true);root.put("global",global);
  byte[] bytes=(Json.encode(root)+"\n").getBytes(StandardCharsets.UTF_8);
  if(bytes.length>LIMIT)throw new IOException("Controlify replacement size");return bytes;
 }
 private static void directory(Path p)throws IOException{
  if(Files.isSymbolicLink(p)||!Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Unsafe Controlify directory");
 }
 private static byte[] read(Path p,int limit)throws IOException{
  if(Files.isSymbolicLink(p)||!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)||Files.size(p)>limit)throw new IOException("Unsafe Controlify file");
  try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(limit+1);if(b.length>limit)throw new IOException("Controlify file grew");return b;}
 }
 private static String hash(byte[] b)throws Exception{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));}
 private static void create(Path p,byte[] bytes)throws IOException{
  try(var channel=FileChannel.open(p,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){
   ByteBuffer b=ByteBuffer.wrap(bytes);while(b.hasRemaining())channel.write(b);channel.force(true);
  }
 }
 private static void replace(Path file,byte[] bytes)throws IOException{
  Path pending=file.resolveSibling("controlify.orbis-2.00.pending");
  if(Files.exists(pending,LinkOption.NOFOLLOW_LINKS)){
   // A prior failed write is disposable only if it is this bounded ordinary file.
   read(pending,LIMIT);Files.delete(pending);
  }
  create(pending,bytes);
  if(Files.isSymbolicLink(file))throw new IOException("Controlify target became a link");
  Files.move(pending,file,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
 }
}
