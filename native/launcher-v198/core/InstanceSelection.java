package org.ps4java.launch;
import java.io.*;
import java.nio.file.*;
import java.util.*;
/** Selected metadata selects only validated runtimes, never arbitrary native binaries. */
public final class InstanceSelection {
 private static Properties metadata,choice;
 private static Path root,instance;
 public static Path game(Path previous)throws IOException {
  String base=System.getProperty("ps4java.launcher.root","");if(base.isEmpty())return previous;
  root=Path.of(base).toRealPath();if(!root.equals(Path.of("/data/ps4java/launcher/v1"))&&!Boolean.getBoolean("ps4java.launcher.reference"))throw new IOException("Unexpected launcher root");
  choice=read(root.resolve("selected.ini"));String id=choice.getProperty("id","");if(!id.matches("i-[a-z0-9-]{1,45}"))throw new IOException("Invalid instance identity");
  Path instances=root.resolve("instances");directory(instances);instance=instances.resolve(id);directory(instance);metadata=read(instance.resolve("instance.ini"));
  String schema=metadata.getProperty("schema"),loader=metadata.getProperty("loader");
  if(!id.equals(metadata.getProperty("id"))||!Arrays.asList("1","2").contains(schema)||!"1.20.1".equals(metadata.getProperty("minecraft"))||!Arrays.asList("vanilla","fabric").contains(loader))throw new IOException("Selected version has no validated native runtime");
  if(loader.equals("fabric")&&!"0.16.14".equals(metadata.getProperty("fabricLoader")))throw new IOException("Selected Fabric Loader is not packaged");
  System.setProperty("ps4java.instance.loader",loader);System.setProperty("ps4java.instance.safe",choice.getProperty("safe","0"));
  Path game=instance.resolve("game");directory(game);for(String part:new String[]{"saves","mods","config","resourcepacks","shaderpacks","screenshots","logs"})directory(game.resolve(part));
  if(loader.equals("fabric")){
   Path installed=game.resolve("mods");System.setProperty("fabric.modsFolder",installed.toString());
   if(choice.getProperty("safe","0").equals("1")){
    Path safe=instance.resolve("safe-mode-empty-mods");if(!Files.exists(safe,LinkOption.NOFOLLOW_LINKS))Files.createDirectory(safe);directory(safe);try(var list=Files.list(safe)){if(list.findAny().isPresent())throw new IOException("Safe Mode directory must be empty");}
    System.setProperty("fabric.modsFolder",safe.toString());
   }
  }
  return game.toRealPath();
 }
 public static boolean demo(){return choice!=null&&choice.getProperty("officialDemoExplicit","0").equals("1");}
 public static Path accountConfig(){return root.resolve("account-public.ini");}
 public static void fabric(Properties p)throws IOException {
  if(!System.getProperty("ps4java.instance.loader","vanilla").equals("fabric"))return;
  Properties f=read(Path.of("/app0/runtime/fabric/ready.ini"));if(!f.getProperty("minecraft","").equals("1.20.1")||!f.getProperty("fabricLoader","").equals("0.16.14"))throw new IOException("Fabric runtime manifest mismatch");
  if(!p.getProperty("fabric.client","").equals(root.resolve("shared/1.20.1/minecraft-1.20.1-orbis-official.jar").toString())||!p.getProperty("fabric.client.sha256","").matches("[0-9a-f]{64}"))throw new IOException("Locally prepared Fabric client missing; repair official installation");
 }
 private static void directory(Path p)throws IOException{if(Files.isSymbolicLink(p)||!Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Unsafe instance directory");}
 private static Properties read(Path p)throws IOException{if(Files.isSymbolicLink(p)||!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)||Files.size(p)>8192)throw new IOException("Unsafe instance metadata");Properties r=new Properties();try(InputStream in=Files.newInputStream(p)){r.load(in);}return r;}
 public static OutputStream output(String archive,Path game)throws IOException{
  OutputStream first=new FileOutputStream(archive);if(System.getProperty("ps4java.launcher.root","").isEmpty())return first;final OutputStream second;
  try{Path log=game.resolve("logs").resolve("orbis-"+Path.of(archive).getFileName());second=Files.newOutputStream(log,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);}catch(IOException e){first.close();throw e;}
  return new OutputStream(){public void write(int b)throws IOException{first.write(b);second.write(b);}public void write(byte[]b,int o,int n)throws IOException{first.write(b,o,n);second.write(b,o,n);}public void flush()throws IOException{first.flush();second.flush();}public void close()throws IOException{try{first.close();}finally{second.close();}}};
 }
}
