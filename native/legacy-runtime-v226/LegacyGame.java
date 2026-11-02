package org.ps4java.launch;
import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import org.ps4java.auth.*;
import org.ps4java.services.Json;
import org.ps4java.legacy.*;
import org.ps4java.legacy189.Legacy189Content;
import org.ps4java.forge189.Forge189Content;

/** Separate 1.8.9 launch route. No modern game classes/transforms or automatic gameplay timer. */
public final class LegacyGame {
 private static final Path ROOT=Path.of("/data/ps4java/launcher/v1"),CONTENT=ROOT.resolve("legacy189");
 private static volatile boolean ended;private static boolean nativeEvents,forgeMode;private static long started;
 private static long lastInstallProgress;
 private static void stage(String text,int phase){long now=System.nanoTime();if(phase==0&&text.contains("_install_")){if(now-lastInstallProgress<1_000_000_000L)return;lastInstallProgress=now;}System.out.println("LEGACY189 elapsedMs="+((now-started)/1000000L)+" stage="+text);if(nativeEvents){LegacyNative.status(text);if(phase>0)RealMinecraftStart.legacyCheckpoint(phase);}}
 private static Properties metadata(Path p)throws IOException{if(Files.isSymbolicLink(p)||!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)||Files.size(p)>8192)throw new IOException("Invalid legacy instance metadata");Properties v=new Properties();try(InputStream in=Files.newInputStream(p)){v.load(in);}return v;}
 public static int run(String unusedConfiguration,String log,boolean events)throws Throwable{
  nativeEvents=events;started=System.nanoTime();ended=false;Properties selected=metadata(ROOT.resolve("selected.ini"));String id=selected.getProperty("id","");if(!id.matches("i-[a-z0-9-]{1,45}"))throw new IOException("Invalid legacy instance ID");Path instance=ROOT.resolve("instances").resolve(id);if(Files.isSymbolicLink(instance)||!Files.isDirectory(instance,LinkOption.NOFOLLOW_LINKS))throw new IOException("Unsafe legacy instance directory");Properties m=metadata(instance.resolve("instance.ini"));
  if(!id.equals(m.getProperty("id"))||!"1.8.9".equals(m.getProperty("minecraft"))||!Set.of("vanilla","forge").contains(m.getProperty("loader")))throw new IOException("Legacy selection mismatch");
  Path game=instance.resolve("game");for(String d:new String[]{"","saves","mods","config","resourcepacks","shaderpacks","screenshots","logs"}){Path p=d.isEmpty()?game:game.resolve(d);if(Files.isSymbolicLink(p)||!Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Unsafe legacy game directory");}
  boolean controller="forge".equals(m.getProperty("loader"))&&"optimized".equals(m.getProperty("template"));boolean optimized="optimized".equals(m.getProperty("template"))&&!"forge".equals(m.getProperty("loader"));System.setProperty("ps4java.legacy.optifine",Boolean.toString(optimized||controller));boolean forge="forge".equals(m.getProperty("loader"));forgeMode=forge;PrintStream beforeOut=System.out,beforeErr=System.err;ClassLoader before=Thread.currentThread().getContextClassLoader();
  try(LaunchIdentity identity=LauncherAccount.game(false);PrintStream file=new PrintStream(InstanceSelection.output(log,game),true,StandardCharsets.UTF_8)){
   if(!identity.ownershipVerified())throw new IOException("Verified Minecraft Java ownership required for this launch");PrintStream guarded=identity.guarded(file);System.setOut(guarded);System.setErr(guarded);
   try{
    stage("verified_account_received_no_credentials_logged",0);Legacy189Content content=new Legacy189Content(CONTENT,(s,c,t)->stage("official_install_"+s+"_"+c+"_of_"+t,0));content.prepare(identity::ownershipVerified);content.verify();
    Path plan=Legacy189Content.configuration(CONTENT);
    if(forge){if(!Forge189Content.FORGE_VERSION.equals(m.getProperty("forgeLoader")))throw new IOException("Forge version not validated for this bridge");new Forge189Content(CONTENT,Path.of("/app0/launcher/forge189-lock.json"),Path.of("/app0/runtime/legacy189/forge17-adaptation.jar"),(s,c,t)->stage("forge_install_"+s+"_"+c+"_of_"+t,0)).prepare(identity::ownershipVerified);plan=CONTENT.resolve(Forge189Content.PLAN_PATH);Path splash=game.resolve("config/splash.properties");if(!Files.exists(splash,LinkOption.NOFOLLOW_LINKS))Files.writeString(splash,"enabled=false\n# Native Orbis exposes one unshared GL context; use original synchronous loading.\n",StandardOpenOption.CREATE_NEW);if(!"false".equals(metadata(splash).getProperty("enabled")))throw new IOException("Forge threaded splash requires an unsupported shared context; set config/splash.properties enabled=false");stage("Forge_threaded_splash_disabled_single_context_vanilla_loading_retained",0);}
    if(controller){stage("preparing_genuine_Joypad_Forge_OptiFine_separate_instance",0);LegacyJoypad.prepare(CONTENT,game,identity.username());}
    Path optifine=null;if(optimized){stage("preparing_genuine_OptiFine_M5_private_local_install",0);optifine=LegacyOptiFine.prepare(CONTENT);stage("genuine_OptiFine_M5_local_derivation_verified_PS4_compatibility_pending",0);}
    Map<String,Object> descriptor=Json.object(Json.parse(Files.readString(plan)));List<URL> urls=new ArrayList<>();if(controller){urls.add(Path.of("/app0/runtime/legacy189/controller-facade.jar").toUri().toURL());urls.add(LegacyOptiFine.vecmath(CONTENT).toUri().toURL());}if(optifine!=null){urls.add(optifine.toUri().toURL());urls.add(LegacyOptiFine.vecmath(CONTENT).toUri().toURL());}for(String p:new String[]{"/app0/runtime/legacy189/platform-facade.jar","/app0/runtime/legacy189/gl-facade.jar","/app0/runtime/legacy189/supplement-facade.jar","/app0/runtime/legacy189/forge-native-tweaker.jar"})urls.add(Path.of(p).toUri().toURL());
    for(Object v:Json.array(descriptor.get("classpath"))){String relative=(String)v;if(optimized&&relative.equals("shared/1.8.9/client.jar"))continue;Path p=CONTENT.resolve(relative).normalize();if(!p.startsWith(CONTENT)||Files.isSymbolicLink(p)||!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Unsafe legacy classpath");urls.add(p.toUri().toURL());}
    // Only the explicitly selected Optimized instance uses the pinned M5 derivation.
    LegacyRenderSettings.prepare(game);int[] size=LegacyResolution.prepare(game);Path logging=LegacyLogging.configure(CONTENT.resolve("shared/logging/client-1.7.xml"),game);System.setProperty("java.awt.headless","true");System.setProperty("org.lwjgl.util.NoChecks","false");
    List<String> base=new ArrayList<>(List.of("--version","1.8.9","--gameDir",game.toString(),"--assetsDir",CONTENT.resolve("shared/assets").toString(),"--assetIndex","1.8","--userProperties","{}","--width",Integer.toString(size[0]),"--height",Integer.toString(size[1])));
    if(forge){base.add("--tweakClass");base.add("net.minecraftforge.fml.common.launcher.FMLTweaker");base.add("--tweakClass");base.add("org.ps4java.legacyforge.NativeTweaker");}
    String[] arguments=identity.arguments(base.toArray(new String[0]));for(int i=0;i<arguments.length-1;i++)if(arguments[i].equals("--userType"))arguments[i+1]="mojang"; // 2015 parser has no msa enum; same verified token/profile.
    try(LegacyLoader loader=new LegacyLoader(urls.toArray(new URL[0]),LegacyGame.class.getClassLoader());AutoCloseable gl=RealMinecraftStart.legacyGlProvider();AutoCloseable audio=RealMinecraftStart.legacyAudioProvider()){
     Thread.currentThread().setContextClassLoader(loader);stage("official_inputs_verified_legacy_child_loader_ready",1);Thread observer=new Thread(()->observe(loader),"OrbisCraft 1.8.9 progress");observer.setDaemon(true);observer.start();
     try{String main=forge?"net.minecraft.launchwrapper.Launch":"net.minecraft.client.main.Main";Class<?> entry=Class.forName(main,true,loader);if(entry.getClassLoader()!=loader)throw new IOException("Legacy entry shadowed by modern runtime");stage(forge?"genuine_Forge_Main_invoked":"official_Minecraft_1_8_9_Main_invoked",2);entry.getMethod("main",String[].class).invoke(null,(Object)arguments);stage("original_game_Main_returned",5);return 0;}
     catch(InvocationTargetException e){throw e.getCause();}finally{ended=true;Arrays.fill(arguments,null);observer.join(2500);LegacyPlatform.destroy();org.lwjgl.glfw.GLFW.glfwTerminate();}
    }
   }catch(Throwable error){stage("failure_type_"+error.getClass().getName(),0);error.printStackTrace(System.err);throw new IOException("Minecraft 1.8.9 launch failed ("+error.getClass().getName()+"); see guarded per-instance log");}
   finally{Thread.currentThread().setContextClassLoader(before);System.setOut(beforeOut);System.setErr(beforeErr);}
  }
 }
 private static void observe(LegacyLoader loader){
  Class<?> observedType=null;Object observedGame=null;long next=0;boolean loop=false,title=false,stopping=false;int stable=0;try{while(!ended){Thread.sleep(1000);long frames=LegacyPlatform.presentedFrames();if(!loop&&frames>=2){stage("actual_legacy_Display_swap_observed_startup_watchdog_disarmed",3);loop=true;}if(loop){ClassLoader actual=loader;if(forgeMode){Class<?> launch=Class.forName("net.minecraft.launchwrapper.Launch",false,loader);actual=(ClassLoader)launch.getField("classLoader").get(null);if(actual==null)continue;}Class<?> mc=Class.forName(forgeMode?"net.minecraft.client.Minecraft":"ave",false,actual);Field singleton=mc.getDeclaredField(forgeMode?"field_71432_P":"S");singleton.setAccessible(true);Object game=singleton.get(null);observedType=mc;observedGame=game;Field screen=mc.getDeclaredField(forgeMode?"field_71462_r":"m");screen.setAccessible(true);Object current=game==null?null:screen.get(game);if(!title&&current!=null&&current.getClass().getName().equals(forgeMode?"net.minecraft.client.gui.GuiMainMenu":"aya")){if(++stable>=2){stage("actual_1_8_9_GuiMainMenu_observed_kept_interactive",4);title=true;}}else stable=0;if(nativeEvents&&!stopping&&game!=null&&RealMinecraftStart.legacyTerminationSignal()==15){stopping=true;stage("SIGTERM_original_game_stop_requested",5);mc.getMethod(forgeMode?"func_71400_g":"m").invoke(game);}}long now=System.nanoTime();if(now>=next){Runtime r=Runtime.getRuntime();System.out.println("LEGACY189_PROGRESS elapsedMs="+((now-started)/1000000L)+" swaps="+frames+" heapUsed="+(r.totalMemory()-r.freeMemory())+" heapCommitted="+r.totalMemory()+" heapMax="+r.maxMemory()+LegacyDiagnostics.sample(loader,observedType,observedGame,(now-started)/1000000L));next=now+10_000_000_000L;}}}catch(InterruptedException done){Thread.currentThread().interrupt();}catch(Throwable failure){System.err.println("LEGACY189_OBSERVER_UNAVAILABLE type="+failure.getClass().getName());}
 }
}
