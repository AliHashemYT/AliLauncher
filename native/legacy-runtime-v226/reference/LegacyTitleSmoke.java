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
public final class LegacyTitleSmoke {
    private static volatile boolean finished,menuObserved,quitRequested;
    private static long menuStart,menuSwaps,started;private static boolean forge;
    private static final AtomicReference<Throwable> observerFailure=new AtomicReference<>();
    public static void main(String[] args)throws Throwable{
        if(args.length<6)throw new IllegalArgumentException("content-root game-dir plan platform-facade typed-facade supplement-facade [extra-child-jars]");
        Path root=Path.of(args[0]).toAbsolutePath().normalize(),game=Path.of(args[1]);Files.createDirectories(game);
        Map<String,Object> plan=Json.object(Json.parse(Files.readString(Path.of(args[2]))));
        List<URL> urls=new ArrayList<>();for(int i=3;i<args.length;i++)urls.add(Path.of(args[i]).toUri().toURL());
        for(Object raw:Json.array(plan.get("classpath"))){Path p=root.resolve(String.valueOf(raw)).normalize();if(!p.startsWith(root)||!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Unreviewed child path");urls.add(p.toUri().toURL());}
        LegacyLoader loader=new LegacyLoader(urls.toArray(new URL[0]),LegacyTitleSmoke.class.getClassLoader());
        Thread.currentThread().setContextClassLoader(loader);
        System.setProperty("java.awt.headless","true");System.setProperty("ps4java.legacy.hidden","true");System.setProperty("org.lwjgl.util.NoChecks","false");
        System.setProperty("log4j.configurationFile",root.resolve("shared/logging/client-1.7.xml").toString());
        // Test-local settings only. There are no user worlds, account sessions or online credentials here.
        Files.writeString(game.resolve("options.txt"),"renderDistance:2\nfancyGraphics:false\nmaxFps:30\nfullscreen:false\nshowDebugInfo:false\n");
        Files.createDirectories(game.resolve("config"));Files.writeString(game.resolve("config/splash.properties"),"enabled=false\n# Console backend has a single unshared OpenGL context.\n");
        Thread observer=new Thread(()->observe(loader),"Host-only real 1.8.9 title observer");observer.setDaemon(true);observer.start();
        started=System.nanoTime();String main=Json.text(plan,"mainClass","net.minecraft.client.main.Main");forge=main.equals("net.minecraft.launchwrapper.Launch");
        List<String> arguments=new ArrayList<>(Arrays.asList("--demo","--username","LegacyDemoSmoke","--uuid","00000000000000000000000000000000","--accessToken","0","--userProperties","{}","--userType","legacy","--version","1.8.9","--gameDir",game.toString(),"--assetsDir",root.resolve("shared/assets").toString(),"--assetIndex","1.8","--width","1280","--height","720"));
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
    static void observe(LegacyLoader loader){
        try{long next=0;while(!finished){Thread.sleep(100);long swaps=LegacyPlatform.presentedFrames();if(swaps<1)continue;
            ClassLoader gameLoader=loader;if(forge){Class<?> launch=Class.forName("net.minecraft.launchwrapper.Launch",false,loader);gameLoader=(ClassLoader)launch.getField("classLoader").get(null);if(gameLoader==null)continue;}
            Class<?> minecraft=Class.forName(forge?"net.minecraft.client.Minecraft":"ave",false,gameLoader);Field singleton=minecraft.getDeclaredField(forge?"field_71432_P":"S");singleton.setAccessible(true);Object game=singleton.get(null);if(game==null)continue;
            Object screen=minecraft.getField(forge?"field_71462_r":"m").get(game);String screenName=screen==null?"null":screen.getClass().getName();boolean isMenu=screenName.equals(forge?"net.minecraft.client.gui.GuiMainMenu":"aya");
            if(!menuObserved&&isMenu){menuObserved=true;menuStart=System.nanoTime();menuSwaps=swaps;System.out.println("LEGACY189_HOST_SMOKE REAL_GUI_MAIN_MENU class="+screenName+" swaps="+swaps+" elapsedMs="+((System.nanoTime()-started)/1000000L));}
            if(System.nanoTime()>=next){System.out.println("LEGACY189_HOST_SMOKE PROGRESS swaps="+swaps+" currentScreen="+screenName);next=System.nanoTime()+5_000_000_000L;}
            if(menuObserved&&isMenu&&swaps-menuSwaps>=30&&System.nanoTime()-menuStart>=3_000_000_000L){
                // This is the original Quit Game path (volatile running=false), never a production timer.
                quitRequested=true;System.out.println("LEGACY189_HOST_SMOKE FIXTURE_NORMAL_QUIT actualMenuStableFrames="+(swaps-menuSwaps));minecraft.getMethod(forge?"func_71400_g":"m").invoke(game);return;
            }
        }}catch(Throwable failure){observerFailure.set(failure);failure.printStackTrace();}
    }
}
