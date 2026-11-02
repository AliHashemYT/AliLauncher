package org.ps4java.services;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import org.ps4java.auth.*;

/** AliLauncher — created and maintained by AliHashemYT.
 * Official first-install/repair transaction. No development-console fallback paths. */
public final class OfficialGameInstall {
    static final String VERSION="1.20.1";
    private OfficialGameInstall(){}
    public static Path configuration(Path root){return root.resolve("shared/1.20.1/launch.properties");}
    public static void ensure(String directory,AccountSession.Ui ui)throws Exception {
        if(!LauncherAccount.ready())throw new IOException("Verified ownership is required before downloading Minecraft");
        Path root=Path.of(directory),shared=root.resolve("shared/1.20.1");
        boolean repair=false;
        if(Files.isRegularFile(shared.resolve("installed.json"),LinkOption.NOFOLLOW_LINKS)&&Files.isRegularFile(configuration(root),LinkOption.NOFOLLOW_LINKS)){
            try{verify(root);return;}catch(IOException corrupt){repair=true;}
        }
        Path jobs=root.resolve("jobs");Files.createDirectories(jobs);Path job=Files.createDirectory(jobs.resolve("install-"+Long.toHexString(System.currentTimeMillis())));
        LauncherServicesWorker worker=new LauncherServicesWorker(root,job,new LauncherServicesWorker.Https());
        final long[] shown={0};worker.observer=(phase,current,total)->{
            if(ui.pollCancel())throw new IOException("Official installation cancelled; cached downloads retained for resume");
            long now=System.nanoTime();if(now-shown[0]>1000000000L){shown[0]=now;ui.stage("Installing official Minecraft: "+phase+" "+current+(total>0?" / "+total:""));}
        };
        ui.stage("Installing Minecraft 1.20.1 from official metadata. Existing saves stay untouched.");
        install(worker,repair);verify(root);
    }
    static Map<String,Object> install(LauncherServicesWorker w,boolean repair)throws Exception {
        Path root=w.rootDirectory(),shared=root.resolve("shared"),version=shared.resolve(VERSION),ready=version.resolve("installed.json");
        w.mkdir(shared);w.mkdir(version);
        if(!repair&&Files.exists(ready,LinkOption.NOFOLLOW_LINKS)){verify(root);return Json.map("installed",true,"reused",true);}
        Map<String,Object> official=Json.object(w.versionMetadata(Json.map("version",VERSION))),metadata=Json.object(official.get("metadata"));
        Map<String,Object> clientInfo=Json.object(Json.object(metadata.get("downloads")).get("client"));
        Path client=version.resolve("client.jar");List<Object> inventory=new ArrayList<>();
        materialize(w,clientInfo,client);record(root,client,inventory);
        List<String> libraries=new ArrayList<>();int number=0;
        for(Object entry:Json.array(metadata.get("libraries"))){
            Map<String,Object> lib=Json.object(entry),downloads=Json.object(lib.get("downloads"));String coordinate=Json.text(lib,"name","");
            if(!applicable(lib)||!downloads.containsKey("artifact"))continue;
            // Desktop JNI binaries and LWJGL classes are replaced by the existing Orbis bindings.
            if(coordinate.startsWith("org.lwjgl:"))continue;
            Map<String,Object> file=Json.object(downloads.get("artifact"));String relative=Json.text(file,"path","");
            Path target=LauncherServicesWorker.relative(shared.resolve("libraries"),relative);w.mkdir(target.getParent());
            materialize(w,file,target);
            libraries.add(target.toString());record(root,target,inventory);w.progress("libraries",++number,0,"Official platform-neutral libraries");
        }
        if(libraries.size()<20||libraries.size()>96)throw new IOException("Official library set outside native runtime bounds");
        Path assets=shared.resolve("assets"),indexes=assets.resolve("indexes"),objects=assets.resolve("objects");w.mkdir(indexes);w.mkdir(objects);
        Map<String,Object> indexInfo=Json.object(metadata.get("assetIndex"));String indexId=Json.text(indexInfo,"id","");if(!indexId.equals("5"))throw new IOException("Unverified 1.20.1 asset index");
        Path index=indexes.resolve(indexId+".json");materialize(w,indexInfo,index);record(root,index,inventory);
        Map<String,Object> assetEntries=Json.object(Json.object(Json.parse(LauncherServicesWorker.readText(index,16*1024*1024))).get("objects"));
        int complete=0;Set<String> seen=new HashSet<>();
        for(Object value:assetEntries.values()){
            Map<String,Object> a=Json.object(value);String sha=Json.text(a,"hash","");long size=Json.number(a,"size",-1);if(!sha.matches("[0-9a-f]{40}")||size<0||size>LauncherServicesWorker.MAX_FILE)throw new IOException("Official asset metadata bounds");
            if(!seen.add(sha))continue;String relative=sha.substring(0,2)+"/"+sha;Path destination=objects.resolve(relative);w.mkdir(destination.getParent());
            Map<String,Object> descriptor=Json.map("url","https://resources.download.minecraft.net/"+relative,"sha1",sha,"size",size);
            materialize(w,descriptor,destination);
            w.progress("assets",++complete,assetEntries.size(),"Shared verified official assets");
        }
        Path derived=version.resolve("minecraft-1.20.1-orbis-official.jar");
        if(!Files.exists(derived,LinkOption.NOFOLLOW_LINKS)||repair){
            Path pending=version.resolve("minecraft-orbis-preparing.jar");if(Files.exists(pending,LinkOption.NOFOLLOW_LINKS))Files.delete(pending);
            // Apply the existing exact-hash compatibility hooks locally, retaining signed original content.
            String previous=System.getProperty("ps4java.chunk.profile","false");System.setProperty("ps4java.chunk.profile","false");
            try{org.ps4java.fabric.PreparePatchedClient.main(new String[]{client.toString(),pending.toString()});}
            finally{System.setProperty("ps4java.chunk.profile",previous);}
            force(pending);Files.move(pending,derived,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
        }
        record(root,derived,inventory);
        Path fallback=version.resolve("unused-game-directory");w.mkdir(fallback);
        StringBuilder p=new StringBuilder("mode=authenticated\nversion=1.20.1\nclient=").append(prop(client.toString())).append("\ngameDir=").append(prop(fallback.toString())).append("\nassetsDir=").append(prop(assets.toString())).append("\ndeadline.seconds=780\nlog4j.configuration=/app0/runtime/minecraft/game-log4j2.xml\nlibrary.count=").append(libraries.size()).append('\n');
        for(int n=0;n<libraries.size();n++)p.append("library.").append(n).append('=').append(prop(libraries.get(n))).append('\n');
        p.append("fabric.client=").append(prop(derived.toString())).append("\nfabric.client.sha256=").append(digest(derived,"SHA-256")).append('\n');
        LauncherServicesWorker.atomic(configuration(root),p.toString());
        record(root,configuration(root),inventory);
        LauncherServicesWorker.atomic(ready,Json.encode(Json.map("schema",1,"version",VERSION,"officialMetadataSha1",Json.text(official,"verifiedSha1",""),"assets",complete,"files",inventory,"proprietaryContentInPackage",false)));
        return Json.map("message","Official Minecraft 1.20.1 installed/repaired; saves untouched","installed",true,"version",VERSION,"libraries",libraries.size(),"assets",complete,"source","Official Mojang HTTPS metadata and downloads","worldsModified",false);
    }
    static boolean applicable(Map<String,Object> lib)throws IOException {
        if(!lib.containsKey("rules"))return true;boolean allowed=false;
        for(Object object:Json.array(lib.get("rules"))){Map<String,Object> rule=Json.object(object);if(rule.containsKey("features"))continue;
            if(rule.containsKey("os")){String name=Json.text(Json.object(rule.get("os")),"name","");if(!name.isEmpty()&&!name.equals("linux"))continue;}
            allowed=Json.text(rule,"action","").equals("allow");
        }return allowed;
    }
    static void materialize(LauncherServicesWorker w,Map<String,Object> file,Path destination)throws Exception {
        String sha=Json.text(file,"sha1","");long size=Json.number(file,"size",-1);if(!sha.matches("[a-f0-9]{40}")||size<0)throw new IOException("Official download integrity metadata missing");
        if(valid(destination,sha,size))return;
        Path source=w.download(Json.text(file,"url",""),sha,"SHA-1",size);
        // The downloader has already size/hash-verified and fsynced its cache blob.
        // Commit that exact inode instead of copying, hashing and fsyncing every asset a second time.
        if(source.toAbsolutePath().normalize().startsWith(w.rootDirectory().resolve("cache"))){
            Files.move(source,destination,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);return;
        }
        Path temporary=destination.resolveSibling(destination.getFileName()+".installing");if(Files.exists(temporary,LinkOption.NOFOLLOW_LINKS))Files.delete(temporary);
        LauncherServicesWorker.streamCopy(source,temporary);if(!valid(temporary,sha,size)){Files.delete(temporary);throw new IOException("Installed copy integrity failure");}
        // A failed transfer never replaces the previous good installation.
        Files.move(temporary,destination,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
    }
    static String digest(Path p,String algorithm)throws IOException {try{return LauncherServicesWorker.hash(p,algorithm);}catch(IOException e){throw e;}catch(Exception e){throw new IOException("Content digest unavailable");}}
    static boolean valid(Path p,String sha,long size)throws IOException {return !Files.isSymbolicLink(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)==size&&digest(p,"SHA-1").equals(sha);}
    static void force(Path p)throws IOException {try(var channel=java.nio.channels.FileChannel.open(p,StandardOpenOption.WRITE)){channel.force(true);}}
    static void record(Path root,Path file,List<Object> list)throws IOException {list.add(Json.map("path",root.relativize(file).toString().replace('\\','/'),"size",Files.size(file),"sha256",digest(file,"SHA-256")));}
    static String prop(String s){return s.replace("\\","\\\\").replace(":","\\:").replace("=","\\=");}
    public static void verify(Path root)throws IOException {
        Path directory=root.resolve("shared/1.20.1");Map<String,Object> installed=Json.object(Json.parse(LauncherServicesWorker.readText(directory.resolve("installed.json"),65536)));
        if(Json.number(installed,"schema",0)!=1||!VERSION.equals(Json.text(installed,"version","")))throw new IOException("Official installation receipt mismatch");
        for(Object entry:Json.array(installed.get("files"))){Map<String,Object> row=Json.object(entry);Path p=LauncherServicesWorker.relative(root,Json.text(row,"path",""));
            if(!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)||Files.size(p)!=Json.number(row,"size",-1)||!digest(p,"SHA-256").equals(Json.text(row,"sha256","")))throw new IOException("Minecraft content needs repair: "+p.getFileName());}
        // The stable receipt inventories the index but omitted its asset objects.
        // Verify those too before treating an installation as complete. A missing
        // object now takes the existing atomic repair path instead of failing in game.
        verifyAssets(root.resolve("shared/assets"),root.resolve("shared/assets/indexes/5.json"));
    }
    static void verifyAssets(Path assets,Path index)throws IOException {
        Map<String,Object> entries=Json.object(Json.object(Json.parse(LauncherServicesWorker.readText(index,8*1024*1024))).get("objects"));
        if(entries.isEmpty()||entries.size()>100000)throw new IOException("Official asset index outside bounds");
        Set<String> seen=new HashSet<>();
        for(Object value:entries.values()){
            Map<String,Object> row=Json.object(value);String sha=Json.text(row,"hash","");long size=Json.number(row,"size",-1);
            if(!sha.matches("[0-9a-f]{40}")||size<0||size>LauncherServicesWorker.MAX_FILE)throw new IOException("Invalid official asset descriptor");
            Path file=LauncherServicesWorker.relative(assets.resolve("objects"),sha.substring(0,2)+"/"+sha);
            if(seen.add(sha)&&!valid(file,sha,size))throw new IOException("Minecraft asset content needs repair");
        }
    }
}
