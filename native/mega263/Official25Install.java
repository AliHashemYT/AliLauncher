/* AliLauncher — created and maintained by AliHashemYT.
 * 2.63: version-generic install for the Java 25 + SDL3 game route (game25.bin).
 *
 * The package lists the versions it supports in /app0/game25/versions.ini. For each one this
 * downloads the official client, libraries and asset index (TLS + Mojang sha1, through the
 * existing LauncherServicesWorker), checks that the version belongs to the runtime family
 * game25.bin was built for, and writes game25-receipt.ini: the classpath and the sha256 of
 * every Mojang file. game25.bin hashes every receipt input again before Java starts.
 * The receipt is written last, so a version without one is not launchable.
 * 26.3 and its own content tree are not touched; only content-addressed asset objects are
 * shared with /data/ps4java/port263/content/assets. Never migrates or opens a world. */
package org.ps4java.services;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.regex.Pattern;
import org.ps4java.auth.*;

public final class Official25Install {
    static final Path LIST=Path.of("/app0/game25/versions.ini");
    static final Path CONTENT=Path.of("/data/ps4java/port25/content");
    static final Path ASSETS=Path.of("/data/ps4java/port263/content/assets");
    static final String RECEIPT="game25-receipt.ini";
    static final Pattern VERSION=Pattern.compile("[0-9][A-Za-z0-9._-]{0,31}");
    static final Pattern INDEX=Pattern.compile("[A-Za-z0-9._-]{1,32}");
    /* LWJGL modules whose Orbis build is linked into game25.bin and shipped in /app0/game263. */
    static final Map<String,String> ORBIS=Map.of(
        "lwjgl","/app0/game263/lwjgl-orbis-game-3.4.3.jar",
        "lwjgl-openal","/app0/game263/lwjgl-openal-orbis-game-3.4.3.jar",
        "lwjgl-opengl","/app0/game263/lwjgl-opengl-orbis-game-3.4.3.jar",
        "lwjgl-vma","/app0/game263/lwjgl-vma-orbis-game-3.4.3.jar",
        "lwjgl-vulkan","/app0/game263/lwjgl-vulkan-orbis-3.4.3.jar");
    /* Mojang LWJGL modules game25.bin links natives for (the 26.3 SDL3 set). */
    static final Set<String> MODULES=Set.of("lwjgl","lwjgl-freetype","lwjgl-jemalloc","lwjgl-openal","lwjgl-opengl",
        "lwjgl-sdl","lwjgl-shaderc","lwjgl-spvc","lwjgl-stb","lwjgl-vma","lwjgl-vulkan");
    static final Pattern LWJGL_VERSION=Pattern.compile("3\\.4\\.3(-mojang(-[0-9.]+)?)?");
    private Official25Install(){}

    /** Versions the package supports, one per line; '#' starts a comment. */
    static List<String> listed(Path list)throws IOException{
        List<String> out=new ArrayList<>();
        if(!Files.isRegularFile(list,LinkOption.NOFOLLOW_LINKS))return out;
        for(String raw:LauncherServicesWorker.readText(list,4096).split("\n")){
            String line=raw.strip();if(line.isEmpty()||line.startsWith("#"))continue;
            if(!VERSION.matcher(line).matches()||line.contains(".."))throw new IOException("Invalid game25 version list entry");
            if(!out.contains(line))out.add(line);
        }
        return out;
    }

    public static void ensure(String directory,AccountSession.Ui ui)throws Exception{
        List<String> versions=listed(LIST);if(versions.isEmpty())return;
        Exception failure=null;
        for(String version:versions){
            if(installed(version))continue;
            if(!LauncherAccount.ready())throw new IOException("Verified Minecraft ownership required before "+version+" download");
            try{install(directory,version,ui);}
            catch(Exception e){failure=e;System.err.println("GAME25_INSTALL_INCOMPLETE version="+version+" type="+e.getClass().getName()+" message="+e.getMessage());}
        }
        if(failure!=null)throw failure;
    }

    /** Fast startup check: receipt present and every input still has its recorded size.
     *  game25.bin re-hashes every input before it starts Java. */
    static boolean installed(String version){
        try{
            Path receipt=CONTENT.resolve("versions/"+version+"/"+RECEIPT);
            if(!Files.isRegularFile(receipt,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(receipt))return false;
            Map<String,String> keys=new HashMap<>();List<String[]> inputs=new ArrayList<>();
            for(String line:LauncherServicesWorker.readText(receipt,256*1024).split("\n")){
                int eq=line.indexOf('=');if(eq<1)continue;String k=line.substring(0,eq),v=line.substring(eq+1);
                if(k.equals("input"))inputs.add(v.split(":",3));else keys.put(k,v);
            }
            if(!"1".equals(keys.get("schema"))||!version.equals(keys.get("version"))||inputs.isEmpty())return false;
            for(String[] in:inputs){Path p=Path.of(in[2]);if(!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)||Files.size(p)!=Long.parseLong(in[0]))return false;}
            return true;
        }catch(Exception e){return false;}
    }

    static boolean allowed(Map<String,Object> lib)throws IOException{
        if(!lib.containsKey("rules"))return true;
        boolean ok=false;
        for(Object item:Json.array(lib.get("rules"))){
            Map<String,Object> rule=Json.object(item);
            if(rule.containsKey("features"))continue;
            if(rule.containsKey("os")){Map<String,Object> os=Json.object(rule.get("os"));String name=Json.text(os,"name","");if(!name.isEmpty()&&!name.equals("linux"))continue;}
            ok=Json.text(rule,"action","").equals("allow");
        }
        return ok;
    }

    /** Checks the version belongs to the game25 runtime family before anything is downloaded. */
    static void compatible(String version,Map<String,Object> metadata)throws IOException{
        if(!version.equals(Json.text(metadata,"id","")))throw new IOException(version+": metadata identity mismatch");
        if(!"net.minecraft.client.main.Main".equals(Json.text(metadata,"mainClass","")))throw new IOException(version+": unexpected main class");
        if(Json.number(Json.object(metadata.get("javaVersion")),"majorVersion",0)!=25)throw new IOException(version+": needs a Java runtime other than 25");
        boolean sdl=false;
        for(Object item:Json.array(metadata.get("libraries"))){
            Map<String,Object> lib=Json.object(item);String[] p=Json.text(lib,"name","").split(":");
            if(p.length!=3||!p[0].equals("org.lwjgl"))continue;
            if(!MODULES.contains(p[1])||!LWJGL_VERSION.matcher(p[2]).matches())throw new IOException(version+": LWJGL "+p[1]+" "+p[2]+" is not linked into game25.bin");
            if(p[1].equals("lwjgl-sdl"))sdl=true;
        }
        if(!sdl)throw new IOException(version+": not an SDL3-era release");
        if(!INDEX.matcher(Json.text(Json.object(metadata.get("assetIndex")),"id","")).matches())throw new IOException(version+": invalid asset index id");
    }

    static String sha256(Path p)throws Exception{return LauncherServicesWorker.hash(p,"SHA-256");}

    static void install(String directory,String version,AccountSession.Ui ui)throws Exception{
        Path root=Path.of(directory),jobs=root.resolve("jobs");Files.createDirectories(jobs);
        Path job=Files.createDirectory(jobs.resolve("install25-"+Long.toHexString(System.nanoTime())));
        install(new LauncherServicesWorker(root,job,new LauncherServicesWorker.Https()),version,ui);
    }

    static void install(LauncherServicesWorker w,String version,AccountSession.Ui ui)throws Exception{
        final long[] shown={0};
        w.observer=(phase,current,total)->{if(ui.pollCancel())throw new IOException(version+" install cancelled; verified downloads retained");long now=System.nanoTime();if(now-shown[0]>1000000000L){shown[0]=now;ui.stage("Minecraft "+version+": "+phase+" "+current+(total>0?" / "+total:""));}};
        Map<String,Object> official=Json.object(w.versionMetadata(Json.map("version",version)));
        String metadataSha1=Json.text(official,"verifiedSha1","");
        Map<String,Object> metadata=Json.object(official.get("metadata"));
        compatible(version,metadata);

        Path versionDir=CONTENT.resolve("versions/"+version);Files.createDirectories(versionDir);
        Path receipt=versionDir.resolve(RECEIPT);Files.deleteIfExists(receipt);Files.deleteIfExists(versionDir.resolve(RECEIPT+".pending"));
        StringBuilder inputs=new StringBuilder(),classpath=new StringBuilder();

        Path client=versionDir.resolve("client.jar");
        OfficialGameInstall.materialize(w,Json.object(Json.object(metadata.get("downloads")).get("client")),client);
        inputs.append("input=").append(Files.size(client)).append(':').append(sha256(client)).append(':').append(client).append('\n');
        classpath.append("classpath=").append(client).append('\n');

        int count=0;
        for(Object item:Json.array(metadata.get("libraries"))){
            Map<String,Object> lib=Json.object(item),downloads=Json.object(lib.get("downloads"));String name=Json.text(lib,"name","");String[] p=name.split(":");
            if(p.length!=3||!downloads.containsKey("artifact")||!allowed(lib))continue;
            if(p[0].equals("org.lwjgl")&&ORBIS.containsKey(p[1])){classpath.append("classpath=").append(ORBIS.get(p[1])).append('\n');continue;}
            Map<String,Object> file=Json.object(downloads.get("artifact"));
            Path target=LauncherServicesWorker.relative(CONTENT.resolve("libraries"),Json.text(file,"path",""));Files.createDirectories(target.getParent());
            OfficialGameInstall.materialize(w,file,target);
            inputs.append("input=").append(Files.size(target)).append(':').append(sha256(target)).append(':').append(target).append('\n');
            classpath.append("classpath=").append(target).append('\n');
            w.progress("libraries",++count,0,"Verified platform-neutral libraries; desktop native classifiers excluded");
        }

        Map<String,Object> indexInfo=Json.object(metadata.get("assetIndex"));String indexId=Json.text(indexInfo,"id","");
        Path index=ASSETS.resolve("indexes/"+indexId+".json");Files.createDirectories(index.getParent());
        OfficialGameInstall.materialize(w,indexInfo,index);
        inputs.append("input=").append(Files.size(index)).append(':').append(sha256(index)).append(':').append(index).append('\n');
        Map<String,Object> objects=Json.object(Json.object(Json.parse(LauncherServicesWorker.readText(index,16*1024*1024))).get("objects"));
        Set<String> seen=new HashSet<>();int complete=0;
        for(Object value:objects.values()){
            Map<String,Object> asset=Json.object(value);String hash=Json.text(asset,"hash","");long size=Json.number(asset,"size",-1);
            if(!hash.matches("[0-9a-f]{40}")||size<0||size>LauncherServicesWorker.MAX_FILE)throw new IOException("Invalid "+version+" asset descriptor");
            if(!seen.add(hash))continue;String relative=hash.substring(0,2)+"/"+hash;Path path=ASSETS.resolve("objects/"+relative);Files.createDirectories(path.getParent());
            OfficialGameInstall.materialize(w,Json.map("url","https://resources.download.minecraft.net/"+relative,"sha1",hash,"size",size),path);
            w.progress("assets",++complete,objects.size(),"Official Mojang resources; no world migration");
        }

        String body="schema=1\nversion="+version+"\nmetadataSha1="+metadataSha1+"\nversionType=release\nassetIndex="+indexId
            +"\nassetsDir="+ASSETS+"\n"+inputs+classpath;
        LauncherServicesWorker.atomic(receipt,body);
        ui.stage("Minecraft "+version+" files verified. Native runtime is EXPERIMENTAL; its worlds stay in their own instance.");
    }
}
