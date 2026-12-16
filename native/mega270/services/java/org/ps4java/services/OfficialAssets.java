package org.ps4java.services;

import java.io.*;
import java.nio.file.*;
import java.util.*;

/** AliLauncher, created and maintained by AliHashemYT.
 * 2.70: sounds, languages and pictures of one Minecraft version. Every file is named by its own checksum, so a file that
 * another version already brought is copied instead of downloaded again. */
final class OfficialAssets {
    private OfficialAssets(){}
    /** Bytes to download at most, for "120 of 629 MB". */
    static long size(Map<String,Object> indexFile)throws IOException{return Json.number(indexFile,"size",0)+Math.max(0,Math.min(1L<<32,Json.number(indexFile,"totalSize",0)));}
    static int install(LauncherServicesWorker w,Path index,Path objects,Path sibling)throws Exception{
        Map<String,Object> all=Json.object(Json.object(Json.parse(LauncherServicesWorker.readText(index,16*1024*1024))).get("objects"));
        Map<String,Long> files=new LinkedHashMap<>();
        for(Object value:all.values()){
            Map<String,Object> asset=Json.object(value);String hash=Json.text(asset,"hash","");long size=Json.number(asset,"size",-1);
            if(!hash.matches("[0-9a-f]{40}")||size<0||size>LauncherServicesWorker.MAX_FILE)throw new IOException("The list of sounds and pictures is damaged. Try again.");
            files.put(hash,size);
        }
        Set<Path>made=new HashSet<>();
        for(Map.Entry<String,Long> f:files.entrySet()){
            String name=f.getKey().substring(0,2)+"/"+f.getKey();Path target=objects.resolve(name);if(made.add(target.getParent()))Files.createDirectories(target.getParent());
            if(!OfficialGameInstall.valid(target,f.getKey(),f.getValue())&&!copied(sibling.resolve(name),target,f.getKey(),f.getValue()))
                OfficialGameInstall.materialize(w,Json.map("url","https://resources.download.minecraft.net/"+name,"sha1",f.getKey(),"size",f.getValue()),target);
            w.did(f.getValue());
        }
        return files.size();
    }
    private static boolean copied(Path from,Path to,String sha1,long size)throws IOException{
        if(!OfficialGameInstall.valid(from,sha1,size))return false;Path part=to.resolveSibling(to.getFileName()+".installing");Files.deleteIfExists(part);
        LauncherServicesWorker.streamCopy(from,part);if(!OfficialGameInstall.valid(part,sha1,size)){Files.delete(part);return false;}
        Files.move(part,to,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);return true;
    }
}
