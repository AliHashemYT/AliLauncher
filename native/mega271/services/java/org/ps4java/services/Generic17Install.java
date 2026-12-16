package org.ps4java.services;

import java.io.*;
import java.nio.file.*;
import java.util.*;

/** AliLauncher, created and maintained by AliHashemYT.
 * 2.71: downloads one Minecraft version of the Java 17 route (game-c2.bin). The package lists the versions in
 * /app0/runtime/generic17/versions.ini together with the checksum of Mojang's version file, so exactly the files that
 * were tested are installed. Result, below the launcher folder:
 *   shared/generic17/(version)/client.jar, version.json
 *   shared/generic17/(version)/installed.json  {schema:1, version, metadataSha1, mainClass, assetIndex,
 *        libraries:[path...] (class path order), files:[{path,size,sha1,sha256}...]}; paths start at the launcher folder
 *   shared/generic17/(version)/ready.ini       written last; without it the version is not playable
 *   shared/libraries/..., shared/assets/...    also used by 1.20.1; a good file is never replaced
 * LWJGL and desktop system libraries are left out: the PS4 build of LWJGL is part of game-c2.bin. */
final class Generic17Install {
    private Generic17Install(){}

    /** Fast: the receipt is there and every file has its size. The game program checks the content itself. */
    static boolean installed(Path root,String version){
        try{
            Path dir=Places.generic(root,version);if(!LauncherServicesWorker.readText(dir.resolve("ready.ini"),128).equals(ready(version)))return false;
            Places.Generic listed=Places.generic17().get(version);Map<String,Object>m=Json.object(Json.parse(LauncherServicesWorker.readText(dir.resolve("installed.json"),256*1024)));
            if(Json.number(m,"schema",0)!=1||!version.equals(Json.text(m,"version",""))||listed==null||!listed.index.equals(Json.text(m,"assetIndex",""))||Json.array(m.get("files")).isEmpty())return false;
            for(Object row:Json.array(m.get("files"))){Map<String,Object>f=Json.object(row);Path p=LauncherServicesWorker.relative(root,Json.text(f,"path",""));if(!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)||Files.size(p)!=Json.number(f,"size",-1))return false;}
            return true;
        }catch(Exception incomplete){return false;}
    }
    /** Slower: also the content of the game, its libraries and lists. "Make game" and "Fix game files" ask this. */
    static boolean intact(Path root,String version){
        try{
            if(!installed(root,version))return false;Path dir=Places.generic(root,version);Map<String,Object>m=Json.object(Json.parse(LauncherServicesWorker.readText(dir.resolve("installed.json"),256*1024)));
            if(!LauncherServicesWorker.hash(dir.resolve("version.json"),"SHA-1").equals(Places.generic17().get(version).sha1))return false;
            for(Object row:Json.array(m.get("files"))){Map<String,Object>f=Json.object(row);if(!LauncherServicesWorker.hash(LauncherServicesWorker.relative(root,Json.text(f,"path","")),"SHA-256").equals(Json.text(f,"sha256","")))return false;}
            return true;
        }catch(Exception damaged){return false;}
    }
    static String ready(String version){return "schema=1\nversion="+version+"\n";}

    /** Mojang's version file, asked for by the checksum of the tested copy, so this also works when Mojang has changed the
     * current one. The game program accepts only the tested copy, so another one is never saved. */
    static Path metadata(LauncherServicesWorker w,Places.Generic listed)throws Exception{
        try{return w.download("https://piston-meta.mojang.com/v1/packages/"+listed.sha1+"/"+listed.version+".json",listed.sha1,"SHA-1",-1);}
        catch(LauncherServicesWorker.Stopped|LauncherServicesWorker.NetworkProblem stop){throw stop;}
        catch(IOException gone){if(!String.valueOf(gone.getMessage()).startsWith("Download failed (HTTP 4"))throw gone;throw new IOException("Minecraft "+listed.version+" was changed by Mojang. It needs a newer AliLauncher.");}
    }

    static void install(LauncherServicesWorker w,String version)throws Exception{
        Path root=w.rootDirectory(),shared=root.resolve("shared"),dir=Places.generic(root,version),assets=shared.resolve("assets");
        Places.Generic listed=Places.generic17().get(version);if(listed==null)throw new IOException("This version needs a newer AliLauncher.");
        if(intact(root,version))return;
        w.progress("game-check",0,1,"");
        Path file=metadata(w,listed);Map<String,Object>m=Json.object(Json.parse(LauncherServicesWorker.readText(file,8*1024*1024)));String metadataSha1=LauncherServicesWorker.hash(file,"SHA-1");
        Map<String,Object>indexFile=Json.object(m.get("assetIndex"));String index=Json.text(indexFile,"id","");
        long java=m.get("javaVersion")==null?8:Json.number(Json.object(m.get("javaVersion")),"majorVersion",8);
        if(!version.equals(Json.text(m,"id",""))||!Json.text(m,"mainClass","").equals("net.minecraft.client.main.Main")||java>17||!index.equals(listed.index))throw new IOException("Minecraft "+version+" was changed by Mojang. It needs a newer AliLauncher.");
        Map<String,Object>client=Json.object(Json.object(m.get("downloads")).get("client"));Map<Path,Map<String,Object>>libraries=new LinkedHashMap<>();long all=OfficialAssets.size(indexFile)+Json.number(client,"size",0);
        for(Object item:Json.array(m.get("libraries"))){
            Map<String,Object>lib=Json.object(item);String name=Json.text(lib,"name","");if(lib.get("downloads")==null)continue;Map<String,Object>downloads=Json.object(lib.get("downloads"));
            if(!OfficialGameInstall.applicable(lib)||downloads.get("artifact")==null||name.startsWith("org.lwjgl:")||name.matches("[^:]+:[^:]+:[^:]+:natives-.*"))continue;
            Map<String,Object>artifact=Json.object(downloads.get("artifact"));if(libraries.putIfAbsent(LauncherServicesWorker.relative(shared.resolve("libraries"),Json.text(artifact,"path","")),artifact)==null)all+=Json.number(artifact,"size",0);
        }
        if(libraries.size()<15||libraries.size()>120)throw new IOException("Minecraft "+version+" has an unknown file list. It needs a newer AliLauncher.");
        w.mkdir(dir);w.mkdir(assets.resolve("indexes"));w.mkdir(assets.resolve("objects"));w.whole(all);
        // From here on the version counts as not installed until everything is checked again.
        Files.deleteIfExists(dir.resolve("ready.ini"));
        List<Object>files=new ArrayList<>(),classPath=new ArrayList<>();
        OfficialGameInstall.materialize(w,client,dir.resolve("client.jar"));record(root,dir.resolve("client.jar"),client,files);w.did(Json.number(client,"size",0));
        for(Map.Entry<Path,Map<String,Object>>lib:libraries.entrySet()){
            w.mkdir(lib.getKey().getParent());OfficialGameInstall.materialize(w,lib.getValue(),lib.getKey());record(root,lib.getKey(),lib.getValue(),files);
            classPath.add(name(root,lib.getKey()));w.did(Json.number(lib.getValue(),"size",0));
        }
        Path list=assets.resolve("indexes/"+index+".json");
        // 1.20.1 checks its own copy of list 5 at every sign-in, so that one always stays as it is.
        if(index.equals("5")&&Files.isRegularFile(list,LinkOption.NOFOLLOW_LINKS)&&Files.exists(shared.resolve("1.20.1/installed.json"),LinkOption.NOFOLLOW_LINKS))System.out.println("GENERIC17 asset list 5 of 1.20.1 is used");
        else OfficialGameInstall.materialize(w,indexFile,list);
        record(root,list,Json.map("sha1",LauncherServicesWorker.hash(list,"SHA-1")),files);w.did(Json.number(indexFile,"size",0));
        int count=OfficialAssets.install(w,list,assets.resolve("objects"),Places.ASSETS25.resolve("objects"));
        w.control();w.whole(0);
        Path json=dir.resolve("version.json");LauncherServicesWorker.atomic(json,LauncherServicesWorker.readText(file,8*1024*1024));if(!LauncherServicesWorker.hash(json,"SHA-1").equals(metadataSha1))throw new IOException("The game files could not be saved. Try again.");
        LauncherServicesWorker.atomic(dir.resolve("installed.json"),Json.encode(Json.map("schema",1,"version",version,"metadataSha1",metadataSha1,"mainClass",Json.text(m,"mainClass",""),"assetIndex",index,"assets",count,"libraries",classPath,"files",files)));
        LauncherServicesWorker.atomic(dir.resolve("ready.ini"),ready(version));
    }
    private static String name(Path root,Path file){return root.relativize(file).toString().replace('\\','/');}
    private static void record(Path root,Path file,Map<String,Object>official,List<Object>files)throws Exception{
        files.add(Json.map("path",name(root,file),"size",Files.size(file),"sha1",Json.text(official,"sha1",""),"sha256",LauncherServicesWorker.hash(file,"SHA-256")));
    }
}
