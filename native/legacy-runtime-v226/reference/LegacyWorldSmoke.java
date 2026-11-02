package org.ps4java.legacy.reference;

import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicReference;
import org.ps4java.legacy.*;
import org.ps4java.services.Json;

/** Host-only fixture. Calls the real Mojang Main in official demo mode, never a substitute game. */
public final class LegacyWorldSmoke {
    private static volatile boolean finished,menuObserved,quitRequested; private static volatile int step; private static long worldTime; private static int entries; private static boolean demoDismissQueued;
    private static long menuStart,menuSwaps,started;private static boolean forge,recovered;private static boolean settingsMenusDone;private static int distanceStep;private static long distanceSwap;
    private static final AtomicReference<Throwable> observerFailure=new AtomicReference<>();
    public static void main(String[] args)throws Throwable{
        if(args.length<6)throw new IllegalArgumentException("content-root game-dir plan platform-facade typed-facade supplement-facade [extra-child-jars]");
        Path root=Path.of(args[0]).toAbsolutePath().normalize(),game=Path.of(args[1]);Files.createDirectories(game);
        Map<String,Object> plan=Json.object(Json.parse(Files.readString(Path.of(args[2]))));
        List<URL> urls=new ArrayList<>();for(int i=3;i<args.length;i++)urls.add(Path.of(args[i]).toUri().toURL());
        for(Object raw:Json.array(plan.get("classpath"))){if(Boolean.getBoolean("ps4java.legacy.optifine")&&!Boolean.getBoolean("reference.ownedLocalTitle")&&raw.equals("shared/1.8.9/client.jar"))continue;Path p=root.resolve(String.valueOf(raw)).normalize();if(!p.startsWith(root)||!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Unreviewed child path");urls.add(p.toUri().toURL());}
        if(Boolean.getBoolean("ps4java.legacy.optifine"))urls.add(root.resolve("shared/libraries/java3d/vecmath/1.5.2/vecmath-1.5.2.jar").toUri().toURL());
        LegacyLoader loader=new LegacyLoader(urls.toArray(new URL[0]),LegacyWorldSmoke.class.getClassLoader());
        Thread.currentThread().setContextClassLoader(loader);
        System.setProperty("java.awt.headless","true");System.setProperty("ps4java.legacy.hidden","true");System.setProperty("org.lwjgl.util.NoChecks","false");
        System.setProperty("log4j.configurationFile",root.resolve("shared/logging/client-1.7.xml").toString());
        // Test-local settings only. There are no user worlds, account sessions or online credentials here.
        Files.writeString(game.resolve("options.txt"),"renderDistance:12\nfancyGraphics:false\nmaxFps:30\nfullscreen:false\nuseVbo:true\nshowDebugInfo:false\n");
        if(Boolean.getBoolean("reference.consoleOptions"))Files.writeString(game.resolve("options.txt"),"useVbo:true\n");
        Files.createDirectories(game.resolve("config"));Files.writeString(game.resolve("config/splash.properties"),"enabled=false\n# Console backend has a single unshared OpenGL context.\n");
        if(Boolean.getBoolean("reference.activeController"))Files.writeString(game.resolve("config/JoypadSplitscreenMod.cfg"),"-Global- {\n I:LoggingLevel=1\n S:SharedProfile=false\n S:GrabMouse=true\n}\nJoypad-LegacyDemoSmoke {\n I:JoyNo=0\n S:JoyName=Orbis DualShock 4\n S:ConfigVersion=0.21\n}\n");
        LegacyResolution.prepare(game);
        Thread observer=new Thread(()->observe(loader),"Host-only real 1.8.9 title observer");observer.setDaemon(true);observer.start();
        started=System.nanoTime();String main=Json.text(plan,"mainClass","net.minecraft.client.main.Main");forge=main.equals("net.minecraft.launchwrapper.Launch");
        List<String> arguments=new ArrayList<>(Arrays.asList("--demo","--username","LegacyDemoSmoke","--uuid","00000000000000000000000000000000","--accessToken","0","--userProperties","{}","--userType","legacy","--version","1.8.9","--gameDir",game.toString(),"--assetsDir",root.resolve("shared/assets").toString(),"--assetIndex","1.8","--width","1920","--height","1080"));
        if(Boolean.getBoolean("reference.ownedLocalTitle")){if(!forge)throw new AssertionError();arguments.remove("--demo");System.out.println("OWNER_LOCAL_OFFLINE_REFERENCE licensed_local_cache=true network_authentication_claim=false production_entitlement_gate_unchanged=true");}
        if(main.equals("net.minecraft.launchwrapper.Launch")){arguments.add("--tweakClass");arguments.add("net.minecraftforge.fml.common.launcher.FMLTweaker");arguments.add("--tweakClass");arguments.add("org.ps4java.legacyforge.NativeTweaker");}
        System.out.println("LEGACY189_HOST_SMOKE BEGIN officialDemo=true credentialsPresent=false actualMain="+main);
        try{
            Class<?> entry=Class.forName(main,true,loader);if(entry.getClassLoader()!=loader)throw new AssertionError("Game Main escaped isolation");
            entry.getMethod("main",String[].class).invoke(null,(Object)arguments.toArray(new String[0]));
        }catch(InvocationTargetException e){e.getCause().printStackTrace();throw e.getCause();}
        finally{finished=true;observer.join(1500);}
        Throwable failure=observerFailure.get();if(failure!=null)throw failure;
        if(!menuObserved||!quitRequested)throw new AssertionError("Real main returned before a stable actual GuiMainMenu and normal quit");
        System.out.println("LEGACY189_HOST_SMOKE PASS actualGuiMainMenu=aya stableFrames="+(LegacyPlatform.presentedFrames()-menuSwaps)+" elapsedMs="+((System.nanoTime()-started)/1000000)+" normalQuitRequested=true physicalPS4=false actualWorld=false fullGameOwnershipClaim=false");
    }
    static void queue(Class<?> type,Object game,Runnable r)throws Exception{type.getMethod("a",Runnable.class).invoke(game,r);}
    static void click(LegacyLoader loader,Object game,int id)throws Exception{Class<?> type=game.getClass(),base=Class.forName("axu",true,loader);Object screen=type.getField("m").get(game);Field buttons=base.getDeclaredField("n");buttons.setAccessible(true);Class<?> buttonType=Class.forName("avs",true,loader);for(Object button:(List<?>)buttons.get(screen)){if(buttonType.getField("k").getInt(button)==id){Method action=screen.getClass().getDeclaredMethod("a",buttonType);action.setAccessible(true);action.invoke(screen,button);return;}}throw new AssertionError("Original GUI button missing "+id);}
    static void observe(LegacyLoader loader){
        try{if(Boolean.getBoolean("reference.ownedLocalWorld")){ForgeWorldReference.observe(loader);return;}long next=0,nextDump=0;while(!finished){Thread.sleep(100); if(System.nanoTime()>nextDump){ nextDump=System.nanoTime()+15_000_000_000L; for(var entry:Thread.getAllStackTraces().entrySet()){Thread t=entry.getKey();if(t.getName().equals("Client thread")||t.getName().equals("Server thread")||t.getName().equals("File IO Thread")||t.getName().startsWith("Chunk Batcher")){System.out.println("WORLD_THREAD "+t.getName()+" "+t.getState()+" "+java.util.Arrays.toString(entry.getValue()));}}} long swaps=LegacyPlatform.presentedFrames();if(swaps<1)continue;
            ClassLoader gameLoader=loader;if(forge){Class<?> launch=Class.forName("net.minecraft.launchwrapper.Launch",false,loader);gameLoader=(ClassLoader)launch.getField("classLoader").get(null);if(gameLoader==null)continue;}
            Class<?> minecraft=Class.forName(forge?"net.minecraft.client.Minecraft":"ave",false,gameLoader);Field singleton=minecraft.getDeclaredField(forge?"field_71432_P":"S");singleton.setAccessible(true);Object game=singleton.get(null);if(game==null)continue;
            Object screen=minecraft.getField(forge?"field_71462_r":"m").get(game);String screenName=screen==null?"null":screen.getClass().getName();boolean isMenu=screenName.equals(forge?"net.minecraft.client.gui.GuiMainMenu":"aya");
            if(!menuObserved&&isMenu){menuObserved=true;menuStart=System.nanoTime();menuSwaps=swaps;System.out.println("LEGACY189_HOST_SMOKE REAL_GUI_MAIN_MENU class="+screenName+" swaps="+swaps+" elapsedMs="+((System.nanoTime()-started)/1000000L));}
            if(System.nanoTime()>=next){System.out.println("LEGACY189_HOST_SMOKE PROGRESS swaps="+swaps+" currentScreen="+screenName);next=System.nanoTime()+5_000_000_000L;}
            if(screenName.equals("axf")&&!demoDismissQueued){demoDismissQueued=true;queue(minecraft,game,()->{try{click(loader,game,2);System.out.println("WORLD_FIXTURE DISMISSED_OFFICIAL_DEMO_HELP");}catch(Throwable e){throw new RuntimeException(e);}});}
            if(Boolean.getBoolean("reference.ownedLocalTitle")){if(isMenu&&swaps-menuSwaps>=30&&System.nanoTime()-menuStart>=3_000_000_000L){quitRequested=true;System.out.println("OWNER_LOCAL_FORGE_TITLE_NORMAL_QUIT");minecraft.getMethod("func_71400_g").invoke(game);return;}continue;}
            Object world=minecraft.getField("f").get(game), player=minecraft.getField("h").get(game);
            if(!recovered&&isMenu&&swaps-menuSwaps>=10){recovered=true;queue(minecraft,game,()->{try{if(minecraft.getField("d").getInt(game)!=1920||minecraft.getField("e").getInt(game)!=1080||LegacyPlatform.width()!=1920||LegacyPlatform.height()!=1080)throw new AssertionError("Initial dimensions not native1080");if(Boolean.getBoolean("ps4java.legacy.optifine")){Class<?> config=Class.forName("Config",true,loader);if(!"OptiFine_1.8.9_HD_U_M5".equals(config.getField("VERSION").get(null)))throw new AssertionError("Genuine M5 absent");System.out.println("WORLD_FIXTURE GENUINE_OPTIFINE_M5_LOADED");}Method key=LegacyPlatform.class.getDeclaredMethod("key",int.class,int.class);key.setAccessible(true);key.invoke(null,297,1);LegacyResolution.frame(game);key.invoke(null,297,0);LegacyResolution.frame(game);if(minecraft.getField("d").getInt(game)!=1280||minecraft.getField("e").getInt(game)!=720||LegacyPlatform.width()!=1280||LegacyPlatform.height()!=720)throw new AssertionError("F8 dimensions inconsistent");System.out.println("WORLD_FIXTURE NATIVE1080_AND_F8_MINECRAFT_RESIZE_PASS");}catch(Throwable e){observerFailure.set(e);throw new RuntimeException(e);}});}
            if(Boolean.getBoolean("reference.settingsTest")&&!settingsMenusDone&&isMenu&&swaps-menuSwaps>=20){settingsMenusDone=true;queue(minecraft,game,()->{try{OptiFineSettingsReference.menus(loader,game);}catch(Throwable e){observerFailure.set(e);e.printStackTrace();try{minecraft.getMethod("m").invoke(game);}catch(Exception ignored){}}});}
            if(step==0&&isMenu&&swaps-menuSwaps>=30){step=1; queue(minecraft,game,()->{try{ click(loader,game,11); }catch(Throwable e){throw new RuntimeException(e);}});}
            if((step==1||step==4)&&world!=null&&player!=null){step=step==1?2:5;entries++;worldTime=System.nanoTime();System.out.println("WORLD_FIXTURE ENTERED entries="+entries+" elapsedMs="+((worldTime-started)/1000000));}
            if(Boolean.getBoolean("reference.settingsTest")&&step==2&&world!=null&&swaps>=distanceSwap&&distanceStep<4){int stage=distanceStep++;distanceSwap=swaps+60;queue(minecraft,game,()->{try{if(stage==0)OptiFineSettingsReference.menus(loader,game);OptiFineSettingsReference.distance(loader,game,new int[]{10,16,12,8}[stage]);if(stage==3)System.out.println("SETTINGS_FIXTURE IN_WORLD_DISTANCE_ROUNDTRIP_PASS");}catch(Throwable e){observerFailure.set(e);e.printStackTrace();try{minecraft.getMethod("m").invoke(game);}catch(Exception ignored){}}});}
            if((step==2||step==5)&&world!=null&&(!Boolean.getBoolean("reference.settingsTest")||distanceStep>=4)&&System.nanoTime()-worldTime>5_000_000_000L){step=step==2?3:6;queue(minecraft,game,()->{try{Class<?> gui=Class.forName("axp",true,loader);Object pause=gui.getConstructor().newInstance();minecraft.getMethod("a",Class.forName("axu",true,loader)).invoke(game,pause);System.out.println("WORLD_FIXTURE RENDER_COUNTS "+LegacyTrace.metrics());System.out.println("WORLD_FIXTURE GL_ERROR "+org.lwjgl.opengl.GL11.glGetError());System.out.println("WORLD_FIXTURE SAVE_QUIT_BEGIN entries="+entries);if(Boolean.getBoolean("reference.shutdownRace"))RaceFixtureTransform.armed=true;click(loader,game,1);System.out.println("WORLD_FIXTURE SAVE_QUIT_RETURNED entries="+entries);}catch(Throwable e){throw new RuntimeException(e);}});}
            if(step==3&&isMenu&&world==null){System.out.println("WORLD_FIXTURE SAVED_TO_TITLE");step=4;queue(minecraft,game,()->{try{click(loader,game,11);}catch(Throwable e){throw new RuntimeException(e);}});}
            if(step==6&&isMenu&&world==null){quitRequested=true;System.out.println("WORLD_FIXTURE TWO_WORLD_ENTRIES_SAVE_QUIT_PASS");minecraft.getMethod("m").invoke(game);return;}

        }}catch(Throwable failure){observerFailure.set(failure);failure.printStackTrace();}
    }
}
