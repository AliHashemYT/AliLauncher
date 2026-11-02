package org.ps4java.forge189;

import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import org.ps4java.services.Json;

/** Runs upstream loader initialization in its own host process, never Minecraft.main. */
public final class Forge189Preflight {
    static void stage(String value){System.out.println("FORGE189_PREFLIGHT "+value);System.out.flush();}
    public static void main(String[] args)throws Exception{
        if(args.length!=2)throw new IllegalArgumentException("content-root launch-plan");
        Path root=Path.of(args[0]).toAbsolutePath().normalize(),planFile=Path.of(args[1]);
        Map<String,Object> plan=Json.object(Json.parse(Files.readString(planFile)));
        if(!"1.8.9".equals(Json.text(plan,"minecraft",Json.text(plan,"version","")))||!"forge".equals(Json.text(plan,"loader","")))throw new IOException("Not reviewed 1.8.9 Forge plan");
        List<URL> urls=new ArrayList<>();for(Object raw:Json.array(plan.get("classpath"))){Path p=Forge189Content.relative(root,String.valueOf(raw));if(!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Missing reviewed classpath file "+p.getFileName());urls.add(p.toUri().toURL());}
        urls.add(Forge189Preflight.class.getProtectionDomain().getCodeSource().getLocation());
        stage("ISOLATED_URLCLASSLOADER_BEGIN");
        // An AppClassLoader parent would leak modern Minecraft/LWJGL/ASM into the legacy engine.
        // The production native bridge may be shared by an explicit allowlist, never all app classes.
        // Retain the loader until this reference process exits. Forge/Log4j has shutdown hooks
        // which still need its resources; prematurely closing it fabricates shutdown errors.
        try{
            final ClassLoader bridge=Forge189Preflight.class.getClassLoader();
            URLClassLoader loader=new URLClassLoader(urls.toArray(new URL[0]),ClassLoader.getPlatformClassLoader()){
                protected Class<?> loadClass(String name,boolean resolve)throws ClassNotFoundException{if(name.startsWith("org.ps4java.legacy."))return bridge.loadClass(name);return super.loadClass(name,resolve);}
            };
            Thread.currentThread().setContextClassLoader(loader);
            Class<?> launch=Class.forName("net.minecraft.launchwrapper.Launch",true,loader);
            Path game=Files.createTempDirectory("orbiscraft-forge189-preflight-");
            // These are parser-only placeholders: this reference neither authenticates nor launches game code.
            // Never write production tokens, worlds, saves or account material into this fixture.
            String[] parseOnly={"--username","LegacyPreflight","--uuid","00000000000000000000000000000000","--accessToken","not-an-account-token","--userProperties","{}","--userType","mojang","--version","1.8.9-forge-preflight","--gameDir",game.toString(),"--assetsDir",root.resolve("shared/assets").toString(),"--tweakClass","org.ps4java.forge189.Forge189StopTweaker","--tweakClass","net.minecraftforge.fml.common.launcher.FMLTweaker"};
            stage("UPSTREAM_FULL_TWEAKER_LOOP_BEGIN");
            launch.getMethod("main",String[].class).invoke(null,(Object)parseOnly);
        }catch(InvocationTargetException e){Throwable t=e.getCause();stage("FAILED "+t.getClass().getName()+": "+String.valueOf(t.getMessage()));t.printStackTrace();throw e;}
    }
}
