package org.ps4java.fabric;
import java.nio.file.*;
import java.util.*;
import java.lang.reflect.*;
import java.net.URL;
import java.io.File;
import java.security.MessageDigest;
import net.fabricmc.api.EnvType;
import net.fabricmc.loader.impl.launch.knot.Knot;
import net.fabricmc.loader.impl.FabricLoaderImpl;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.MappingResolver;
/** One Knot/Mixin session per fresh process, sharing Orbis's existing native JNI adapters. */
public final class FabricBoot {
 private static boolean initialized;
 public static ClassLoader prepareAndInitialize(URL[] originalGameUrls,Path derived,String expectedSha256,String[] gameArgs)throws Exception{
  Path client=derived.toRealPath();
  if(!Files.isRegularFile(client)||Files.size(client)>64L*1024*1024||!expectedSha256.matches("[0-9a-f]{64}"))throw new SecurityException("Fabric client bounds");
  MessageDigest digest=MessageDigest.getInstance("SHA-256");
  try(var input=Files.newInputStream(client)){byte[] block=new byte[65536];for(int n;(n=input.read(block))!=-1;)digest.update(block,0,n);}
  if(!HexFormat.of().formatHex(digest.digest()).equals(expectedSha256))throw new SecurityException("Fabric pre-remap client hash mismatch");
  LinkedHashSet<String> entries=new LinkedHashSet<>(Arrays.asList(System.getProperty("java.class.path").split(java.util.regex.Pattern.quote(File.pathSeparator))));
  entries.add(client.toString());
  for(int i=1;i<originalGameUrls.length;i++)entries.add(Path.of(originalGameUrls[i].toURI()).toRealPath().toString());
  System.setProperty("java.class.path",String.join(File.pathSeparator,entries));
  System.setProperty("fabric.gameJarPath.client",client.toString());System.setProperty("fabric.gameVersion","1.20.1");System.setProperty("fabric.development","false");
  return initialize(gameArgs);
 }
 public static synchronized ClassLoader initialize(String[] gameArgs)throws Exception{
  if(initialized)throw new IllegalStateException("Fabric/JVM session cannot be reinitialized");
  if(!"1.20.1".equals(System.getProperty("ps4java.fabric.minecraft","1.20.1")))throw new IllegalArgumentException("Unverified native game version");
  if(Boolean.getBoolean("fabric.development"))throw new IllegalArgumentException("Use production intermediary namespace");
  // Controlify's optional controller-report screen uses the standard JDK HTTP API.
  // Fail with the missing API before opening its UI, rather than on a button press.
  Class<?> httpClient=Class.forName("java.net.http.HttpClient",false,ClassLoader.getPlatformClassLoader());
  if(!"java.net.http".equals(httpClient.getModule().getName()))throw new IllegalStateException("Wrong HTTP API module");
  System.out.println("ORBIS_FABRIC_API java.net.http=available");
  // Knot configures Log4j before returning. It must never use the game's bundled relative logs/latest.log.
  if(System.getProperty("log4j.configurationFile")==null){
   Path config=Path.of(System.getProperty("ps4java.gameLogging","/app0/runtime/minecraft/game-log4j2.xml"));
   if(!Files.isRegularFile(config))throw new java.io.IOException("Native game logging configuration missing");
   System.setProperty("log4j.configurationFile",config.toUri().toString());
  }
  initialized=true;
  // Mod resources retain genuine ZipFS semantics without one permanent FD per JAR.
  System.setProperty("ps4java.fabric.boundedJarChannels","true");
  org.ps4java.launch.FileBudget.capture(1);
  Knot knot=new Knot(EnvType.CLIENT);ClassLoader target;
  try{target=knot.init(gameArgs);}catch(Throwable failure){org.ps4java.launch.FileBudget.capture(5);archiveCensus();throw failure;}
  // YOSBR's preLaunch config import has now finished; migrate before Controlify's client init.
  ControlifyProfilePolicy.initialize();
  archiveCensus();
  org.ps4java.launch.FileBudget.capture(2);
  if(!FabricLoader.getInstance().getMappingResolver().getCurrentRuntimeNamespace().equals("intermediary"))throw new SecurityException("Wrong Fabric namespace");
  if(FabricLoaderImpl.INSTANCE.getGameProvider()==null)throw new IllegalStateException("No genuine Fabric game provider");
  org.ps4java.launch.FabricNames.initialize();
  // Resolve every real resource root now, rather than leaving failure until Options.
  for(var mod:FabricLoader.getInstance().getAllMods())mod.getRootPaths();
  org.ps4java.launch.FileBudget.capture(6);
  List<String> loaded=new ArrayList<>();
  FabricLoader.getInstance().getAllMods().forEach(mod->loaded.add(mod.getMetadata().getId()+"@"+mod.getMetadata().getVersion().getFriendlyString()));
  Collections.sort(loaded);
  System.out.println("ORBIS_FABRIC_INITIALIZED {\"loader\":\""+FabricLoaderImpl.VERSION+"\",\"namespace\":\"intermediary\",\"mods\":\""+String.join(",",loaded)+"\",\"physicalPs4Verified\":false}");
  return target;
 }
 public static void launch(ClassLoader target){
  if(!initialized||target!=Thread.currentThread().getContextClassLoader())throw new IllegalStateException("Wrong Knot session");
  org.ps4java.launch.FileBudget.capture(3);
  try{FabricLoaderImpl.INSTANCE.getGameProvider().launch(target);}finally{org.ps4java.launch.FileBudget.capture(4);}
 }
 public static String className(String official){return resolver().mapClassName("official",official);}
 public static String fieldName(String owner,String name,String descriptor){return resolver().mapFieldName("official",owner,name,descriptor);}
 public static String methodName(String owner,String name,String descriptor){return resolver().mapMethodName("official",owner,name,descriptor);}
 private static void archiveCensus(){
  try{var type=Class.forName("java.util.zip.OrbisZipArchive");var method=type.getDeclaredMethod("census");method.setAccessible(true);int[] counts=(int[])method.invoke(null);
   System.out.println("ORBIS_ARCHIVE_POOL retained="+counts[0]+" peak="+counts[1]+" limit="+counts[2]+" poisoned="+counts[3]);
  }catch(ReflectiveOperationException unavailable){System.out.println("ORBIS_ARCHIVE_POOL unavailable");}
 }
 private static MappingResolver resolver(){return FabricLoader.getInstance().getMappingResolver();}
 public static Method gameMethod(ClassLoader loader,String owner,String name,String descriptor,Class<?>... arguments)throws Exception{
  return Class.forName(className(owner),false,loader).getMethod(methodName(owner,name,descriptor),arguments);
 }
 public static Field gameField(ClassLoader loader,String owner,String name,String descriptor)throws Exception{
  return Class.forName(className(owner),false,loader).getField(fieldName(owner,name,descriptor));
 }
}
