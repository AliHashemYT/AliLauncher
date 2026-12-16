/* AliLauncher, created and maintained by AliHashemYT.
 * 2.63: version-generic install for the Java 25 + SDL3 game route (game25.bin).
 * 2.71: also installs versions that came out after this AliLauncher (installOne), after Game25Admission agreed.
 *
 * The package lists the reviewed versions in /app0/game25/versions.ini; ensure() installs those at sign-in. For each
 * version this downloads the official client, libraries and asset index (TLS + Mojang sha1, through
 * LauncherServicesWorker) and writes game25-receipt.ini: the classpath and the sha256 of every Mojang file.
 * game25.bin hashes every receipt input again before Java starts. The receipt is written last, so a version without one
 * is not launchable. 26.3 and its own content tree are not touched; only content-addressed asset objects are shared
 * with /data/ps4java/port263/content/assets. Never migrates or opens a world. */
package org.ps4java.services;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.regex.Pattern;
import org.ps4java.auth.*;

public final class Official25Install {
    static final String RECEIPT="game25-receipt.ini";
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
            if(!Places.valid25(line))throw new IOException("Invalid game25 version list entry");
            if(!out.contains(line))out.add(line);
        }
        return out;
    }

    /** Sign-in: only the reviewed versions, as before. Newer ones are downloaded when the player asks for them. */
    public static void ensure(String directory,AccountSession.Ui ui)throws Exception{
        List<String> versions=listed(Places.APP.resolve("game25/versions.ini"));if(versions.isEmpty())return;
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
    static boolean installed(String version){return installed(version,false);}
    static boolean installed(String version,boolean content){
        try{
            Path receipt=Places.version25(version).resolve(RECEIPT);
            if(!Files.isRegularFile(receipt,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(receipt))return false;
            Map<String,String> keys=new HashMap<>();List<String[]> inputs=new ArrayList<>();
            for(String line:LauncherServicesWorker.readText(receipt,256*1024).split("\n")){
                int eq=line.indexOf('=');if(eq<1)continue;String k=line.substring(0,eq),v=line.substring(eq+1);
                if(k.equals("input"))inputs.add(v.split(":",3));else keys.put(k,v);
            }
            if(!"1".equals(keys.get("schema"))||!version.equals(keys.get("version"))||inputs.isEmpty())return false;
            for(String[] in:inputs){Path p=Path.of(in[2]);if(!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)||Files.size(p)!=Long.parseLong(in[0])||content&&!LauncherServicesWorker.hash(p,"SHA-256").equals(in[1]))return false;}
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

    /** One class path entry: an official file to download, or (file == null) one of the packaged Orbis LWJGL jars. */
    static final class Item{final String path;final Map<String,Object>file;Item(String path,Map<String,Object>file){this.path=path;this.file=file;}}
    static final class Plan{final List<Item>items=new ArrayList<>();String index;Map<String,Object>indexFile;}
    /** What an installed version consists of, in class path order; the client comes first. */
    static Plan plan(String version,Map<String,Object> metadata)throws IOException{
        Plan plan=new Plan();plan.items.add(new Item(Places.version25(version).resolve("client.jar").toString(),Json.object(Json.object(metadata.get("downloads")).get("client"))));
        for(Object item:Json.array(metadata.get("libraries"))){
            Map<String,Object> lib=Json.object(item),downloads=Json.object(lib.get("downloads"));String[] p=Json.text(lib,"name","").split(":");
            if(p.length!=3||!downloads.containsKey("artifact")||!allowed(lib))continue;
            if(p[0].equals("org.lwjgl")&&ORBIS.containsKey(p[1])){plan.items.add(new Item(ORBIS.get(p[1]),null));continue;}
            Map<String,Object> file=Json.object(downloads.get("artifact"));
            plan.items.add(new Item(LauncherServicesWorker.relative(Places.PORT25.resolve("libraries"),Json.text(file,"path","")).toString(),file));
        }
        plan.indexFile=Json.object(metadata.get("assetIndex"));plan.index=Json.text(plan.indexFile,"id","");return plan;
    }

    static String sha256(Path p)throws Exception{return LauncherServicesWorker.hash(p,"SHA-256");}

    static void install(String directory,String version,AccountSession.Ui ui)throws Exception{
        Path root=Path.of(directory),jobs=root.resolve("jobs");Files.createDirectories(jobs);
        Path job=Files.createDirectory(jobs.resolve("install25-"+Long.toHexString(System.nanoTime())));
        install(new LauncherServicesWorker(root,job,new LauncherServicesWorker.Https()),version,ui);
    }

    /** A reviewed version, at sign-in. */
    static void install(LauncherServicesWorker w,String version,AccountSession.Ui ui)throws Exception{
        final long[] shown={0};
        w.observer=(phase,current,total)->{if(ui.pollCancel())throw new IOException(version+" install cancelled; verified downloads retained");long now=System.nanoTime();if(now-shown[0]>1000000000L){shown[0]=now;ui.stage("Minecraft "+version+": "+(phase.equals("download")?current/1048576+(total>0?" of "+(total+1048575)/1048576:"")+" MB":"checking"));}};
        Map<String,Object> official=Json.object(w.versionMetadata(Json.map("version",version)));
        Map<String,Object> metadata=Json.object(official.get("metadata"));
        compatible(version,metadata);
        Path versionDir=Places.version25(version);Files.createDirectories(versionDir);
        Files.deleteIfExists(versionDir.resolve(RECEIPT));Files.deleteIfExists(versionDir.resolve(RECEIPT+".pending"));
        content(w,version,metadata,Json.text(official,"verifiedSha1",""),null);
        ui.stage("Minecraft "+version+" is ready.");
    }

    /** Runs after the client is there and before the rest is downloaded. It throws when the version cannot start here. */
    interface Gate{void client(Path client)throws Exception;}

    /** game.install: any version of this family. Reviewed ones need no admission; every other one needs stage A and B. */
    static void installOne(LauncherServicesWorker w,String version)throws Exception{
        boolean listed=Places.listed25().contains(version);Game25Admission.Contract contract=Game25Admission.contract();
        if(!Places.valid25(version)||!listed&&contract==null)throw new IOException("This version needs a newer AliLauncher.");
        Game25Admission.Verdict known=listed?null:Game25Admission.read(contract,version,"");
        if(installed(version,true)&&(listed||known!=null&&known.same))return;
        w.progress("game-check",0,1,"");
        Map<String,Object> official=Json.object(w.versionMetadata(Json.map("version",version))),metadata=Json.object(official.get("metadata"));
        String sha1=Json.text(official,"verifiedSha1","");
        if(listed){compatible(version,metadata);content(w,version,metadata,sha1,null);return;}
        judgeA(contract,w.rootDirectory(),version,sha1,metadata);
        content(w,version,metadata,sha1,client->judgeB(w,contract,version,sha1,client));
    }
    /** Throws the reason when the answer is no. The reason is kept, so the list shows it without asking again. */
    static void judgeA(Game25Admission.Contract contract,Path root,String version,String sha1,Map<String,Object> metadata)throws IOException{
        String reason=Game25Admission.stageA(contract,version,metadata);
        if(!reason.isEmpty()){if(Places.valid25(version))Game25Admission.write(contract,version,sha1,false,reason);throw new Refused(reason);}
        Game25Admission.passA(contract,root,version,sha1);
    }
    static void judgeB(LauncherServicesWorker w,Game25Admission.Contract contract,String version,String sha1,Path client)throws IOException{
        String reason=Game25Admission.stageB(contract,version,client,(done,all)->w.progress("game-check",done,all,""));
        Game25Admission.write(contract,version,sha1,reason.isEmpty(),reason.isEmpty()?"Same parts as "+contract.baselineId+". Not tested on PS4 yet.":reason);
        if(reason.isEmpty())return;
        // This file can never be played with this AliLauncher; a version that worked before keeps its files.
        if(!Files.exists(Places.version25(version).resolve(RECEIPT),LinkOption.NOFOLLOW_LINKS))Files.deleteIfExists(client);
        throw new Refused(reason);
    }
    /** A version that cannot work here. Not a problem with the internet, so trying again does not help. */
    static final class Refused extends IOException{private static final long serialVersionUID=1;Refused(String reason){super("This version can not start here. "+reason);}}

    private static void content(LauncherServicesWorker w,String version,Map<String,Object> metadata,String metadataSha1,Gate gate)throws Exception{
        Path versionDir=Places.version25(version),receipt=versionDir.resolve(RECEIPT);Files.createDirectories(versionDir);Plan plan=plan(version,metadata);
        StringBuilder inputs=new StringBuilder(),classpath=new StringBuilder();boolean first=true;long all=OfficialAssets.size(plan.indexFile);for(Item i:plan.items)if(i.file!=null)all+=Json.number(i.file,"size",0);w.whole(all);
        for(Item i:plan.items){
            classpath.append("classpath=").append(i.path).append('\n');if(i.file==null)continue;
            Path target=Path.of(i.path);Files.createDirectories(target.getParent());
            OfficialGameInstall.materialize(w,i.file,target);
            if(first&&gate!=null)gate.client(target);first=false;
            inputs.append("input=").append(Files.size(target)).append(':').append(sha256(target)).append(':').append(i.path).append('\n');
            w.did(Files.size(target));
        }
        Path index=Places.ASSETS25.resolve("indexes/"+plan.index+".json");Files.createDirectories(index.getParent());
        OfficialGameInstall.materialize(w,plan.indexFile,index);
        inputs.append("input=").append(Files.size(index)).append(':').append(sha256(index)).append(':').append(index).append('\n');
        OfficialAssets.install(w,index,Places.ASSETS25.resolve("objects"),w.rootDirectory().resolve("shared/assets/objects"));
        w.control();w.whole(0);
        String type=Json.text(metadata,"type","release").equals("snapshot")?"snapshot":"release";
        LauncherServicesWorker.atomic(receipt,"schema=1\nversion="+version+"\nmetadataSha1="+metadataSha1+"\nversionType="+type+"\nassetIndex="+plan.index
            +"\nassetsDir="+Places.ASSETS25+"\n"+inputs+classpath);
    }
}
