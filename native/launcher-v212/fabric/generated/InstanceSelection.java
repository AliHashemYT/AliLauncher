package org.ps4java.launch;
import java.io.*;
import java.nio.file.*;
import java.util.*;
/** Instance choice cannot replace shared classpath, authentication or native libraries. */
public final class InstanceSelection {
 public static Path game(Path previous)throws IOException {
  String base=System.getProperty("ps4java.launcher.root","");if(base.isEmpty())return previous;
  Path root=Path.of(base).toRealPath();if(!root.equals(Path.of("/data/ps4java/launcher/v1"))&&!Boolean.getBoolean("ps4java.launcher.reference"))throw new IOException("Unexpected launcher root");
  Properties chosen=read(root.resolve("selected.ini"));String id=chosen.getProperty("id","");
  if(!id.matches("i-[a-z0-9-]{1,45}"))throw new IOException("Invalid instance identity");
  Path instances=root.resolve("instances");requireDirectory(instances);Path instance=instances.resolve(id);requireDirectory(instance);
  Properties metadata=read(instance.resolve("instance.ini"));
  if(!id.equals(metadata.getProperty("id"))||!"1".equals(metadata.getProperty("schema"))||!"1.20.1".equals(metadata.getProperty("minecraft"))||!"vanilla".equals(metadata.getProperty("loader")))throw new IOException("Instance runtime is not verified");
  Path game=instance.resolve("game");requireDirectory(game);
  for(String part:new String[]{"saves","mods","config","resourcepacks","shaderpacks","screenshots","logs"})requireDirectory(game.resolve(part));
  // Plain vanilla never scans user mods. Fabric safe-mode filtering is gated with Fabric integration.
  return game.toRealPath();
 }
 private static void requireDirectory(Path path)throws IOException {if(Files.isSymbolicLink(path)||!Files.isDirectory(path,LinkOption.NOFOLLOW_LINKS))throw new IOException("Unsafe instance directory");}
 private static Properties read(Path p)throws IOException {
  if(Files.isSymbolicLink(p)||!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)||Files.size(p)>4096)throw new IOException("Unsafe instance metadata");
  Properties result=new Properties();try(InputStream in=Files.newInputStream(p)){result.load(in);}return result;
 }
 public static OutputStream output(String archive,Path game)throws IOException {
  OutputStream first=new FileOutputStream(archive);
  if(System.getProperty("ps4java.launcher.root","").isEmpty())return first;
  final OutputStream second;
  try{Path log=game.resolve("logs").resolve("orbis-"+Path.of(archive).getFileName());if(Files.exists(log,LinkOption.NOFOLLOW_LINKS))throw new IOException("Do not overwrite an instance run");second=Files.newOutputStream(log,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);}
  catch(IOException e){first.close();throw e;}
  return new OutputStream(){
   public void write(int b)throws IOException{first.write(b);second.write(b);}
   public void write(byte[] b,int o,int n)throws IOException{first.write(b,o,n);second.write(b,o,n);}
   public void flush()throws IOException{first.flush();second.flush();}
   public void close()throws IOException{try{first.close();}finally{second.close();}}
  };
 }
}
