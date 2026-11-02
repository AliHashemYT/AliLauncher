/* AliLauncher — created and maintained by AliHashemYT.
 * Authentic26.3 installation after real launcher ownership verification. */
package org.ps4java.services;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import org.ps4java.auth.*;

public final class Official263Install {
    private static final String VERSION="26.3",META="5df1795e16eea19d75b923d66ecca9ce183353c5";
    private Official263Install(){}
    public static void ensure(String directory,AccountSession.Ui ui)throws Exception {
        if(!LauncherAccount.ready())throw new IOException("Verified Minecraft ownership required before26.3 download");
        Path root=Path.of(directory),content=Path.of("/data/ps4java/port263/content");
        Path ready=content.resolve("installed.json");
        if(Files.isRegularFile(ready,LinkOption.NOFOLLOW_LINKS)&&!Files.isSymbolicLink(ready)){
            Map<String,Object> previous=Json.object(Json.parse(LauncherServicesWorker.readText(ready,4096)));
            if(VERSION.equals(Json.text(previous,"version",""))&&META.equals(Json.text(previous,"metadataSha1",""))&&Json.number(previous,"assets",0)==5147&&OfficialGameInstall.valid(content.resolve("versions/26.3/client.jar"),"e877b6a07acd633fb3bb475002175cec036e7b87",41483720)&&OfficialGameInstall.valid(content.resolve("assets/indexes/34.json"),"917ff6d74b9f635c46bac0d28857206bbcc1ffe4",597035))return;
        }
        Path jobs=root.resolve("jobs");Files.createDirectories(jobs);
        Path job=Files.createDirectory(jobs.resolve("install263-"+Long.toHexString(System.nanoTime())));
        LauncherServicesWorker w=new LauncherServicesWorker(root,job,new LauncherServicesWorker.Https());
        final long[] shown={0};w.observer=(phase,current,total)->{if(ui.pollCancel())throw new IOException("26.3 install cancelled; verified cache and saves retained");long now=System.nanoTime();if(now-shown[0]>1000000000L){shown[0]=now;ui.stage("Experimental26.3: "+phase+" "+current+(total>0?" / "+total:""));}};
        Map<String,Object> official=Json.object(w.versionMetadata(Json.map("version",VERSION)));
        if(!META.equals(Json.text(official,"verifiedSha1","")))throw new IOException("26.3 metadata changed; explicit runtime revalidation required");
        Map<String,Object> metadata=Json.object(official.get("metadata"));
        if(!"net.minecraft.client.main.Main".equals(Json.text(metadata,"mainClass",""))||Json.number(Json.object(metadata.get("javaVersion")),"majorVersion",0)!=25)throw new IOException("Unexpected26.3 entry/runtime metadata");
        Files.createDirectories(content.resolve("versions/26.3"));
        OfficialGameInstall.materialize(w,Json.object(Json.object(metadata.get("downloads")).get("client")),content.resolve("versions/26.3/client.jar"));
        int count=0;
        for(Object item:Json.array(metadata.get("libraries"))){
            Map<String,Object> lib=Json.object(item),downloads=Json.object(lib.get("downloads"));String name=Json.text(lib,"name","");
            if(name.split(":").length!=3||name.startsWith("ca.weblite:")||!downloads.containsKey("artifact"))continue;
            Map<String,Object> file=Json.object(downloads.get("artifact"));Path target=LauncherServicesWorker.relative(content.resolve("libraries"),Json.text(file,"path",""));Files.createDirectories(target.getParent());
            OfficialGameInstall.materialize(w,file,target);w.progress("libraries",++count,0,"Verified platform-neutral libraries; desktop native classifiers excluded");
        }
        Map<String,Object> indexInfo=Json.object(metadata.get("assetIndex"));if(!"34".equals(Json.text(indexInfo,"id","")))throw new IOException("Unexpected26.3 asset index");
        Path index=content.resolve("assets/indexes/34.json");Files.createDirectories(index.getParent());OfficialGameInstall.materialize(w,indexInfo,index);
        Map<String,Object> objects=Json.object(Json.object(Json.parse(LauncherServicesWorker.readText(index,16*1024*1024))).get("objects"));Set<String> seen=new HashSet<>();int complete=0;
        for(Object value:objects.values()){
            Map<String,Object> asset=Json.object(value);String hash=Json.text(asset,"hash","");long size=Json.number(asset,"size",-1);
            if(!hash.matches("[0-9a-f]{40}")||size<0||size>LauncherServicesWorker.MAX_FILE)throw new IOException("Invalid26.3 asset descriptor");
            if(!seen.add(hash))continue;String relative=hash.substring(0,2)+"/"+hash;Path path=content.resolve("assets/objects/"+relative);Files.createDirectories(path.getParent());
            OfficialGameInstall.materialize(w,Json.map("url","https://resources.download.minecraft.net/"+relative,"sha1",hash,"size",size),path);
            w.progress("assets",++complete,objects.size(),"Official Mojang resources; no world migration");
        }
        LauncherServicesWorker.atomic(content.resolve("installed.json"),Json.encode(Json.map("version",VERSION,"metadataSha1",META,"libraries",count,"assets",complete,"ownershipChecked",true,"worldsModified",false)));
        ui.stage("Authentic26.3 files verified. Native runtime is EXPERIMENTAL; existing worlds remain isolated.");
    }
}
