package org.ps4java.services;

// AliLauncher — created and maintained by AliHashemYT. Native archives only.
// Download/install never switches the proven game runtime or mutates instances.
import java.io.*;
import java.nio.file.*;
import java.util.*;
import org.tukaani.xz.XZInputStream;
import static org.ps4java.services.LauncherServicesWorker.*;

final class NativeRuntimeInstaller {
    static Map<String,Object> manifest()throws IOException{
        try(InputStream in=NativeRuntimeInstaller.class.getResourceAsStream("native-runtimes.json")){
            if(in==null)throw new IOException("Native runtime catalog is missing from this package");
            return Json.object(Json.parse(new String(ContentLibrary.limited(in,32768),java.nio.charset.StandardCharsets.UTF_8)));
        }
    }
    static Map<String,Object> artifact(String id)throws IOException{
        for(Object v:Json.array(manifest().get("artifacts"))){Map<String,Object>a=Json.object(v);if(Json.text(a,"id","").equals(id))return a;}
        throw new IOException("No pinned Orbis artifact for this runtime");
    }
    static Path directory(LauncherServicesWorker w,Map<String,Object>a)throws IOException{
        return checked(w.rootDirectory(),w.rootDirectory().resolve("runtimes").resolve(Json.text(a,"id","")+"-"+Json.text(a,"sha256","").substring(0,16)));
    }
    static boolean installed(LauncherServicesWorker w,Map<String,Object>a)throws IOException{
        Path p=directory(w,a);if(!Files.exists(p,LinkOption.NOFOLLOW_LINKS))return false;
        requireDirectory(p);
        return true;
    }
    static boolean intact(LauncherServicesWorker w,Map<String,Object>a)throws Exception{
        Path base=directory(w,a);
        String id=Json.text(a,"id","");
        Map<String,Object> index;
        try(InputStream in=NativeRuntimeInstaller.class.getResourceAsStream(id+"-files.json")){
            if(in==null)throw new IOException("Missing packaged runtime inventory for "+id);
            index=Json.object(Json.parse(new String(ContentLibrary.limited(in,1024*1024),java.nio.charset.StandardCharsets.UTF_8)));
        }
        if(!Json.text(index,"archiveSha256","").equals(Json.text(a,"sha256","")))
            throw new IOException("Runtime inventory and catalog disagree");
        Path marker=base.resolve("install.json");
        if(!Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS))return false;
        try{
            var receipt=Json.object(Json.parse(readText(marker,1024*1024)));
            if(!Json.text(receipt,"archiveSha256","").equals(Json.text(a,"sha256","")))return false;
        }catch(IOException malformed){return false;}
        Set<Path> expected=new HashSet<>();
        expected.add(marker);
        for(Object entry:Json.array(index.get("files"))){
            w.control();
            var file=Json.object(entry);
            Path path=relative(base,Json.text(file,"path",""));
            if(!expected.add(path)||!Files.isRegularFile(path,LinkOption.NOFOLLOW_LINKS)
                    ||Files.size(path)!=Json.number(file,"bytes",-1)
                    ||!hash(path,"SHA-256").equals(Json.text(file,"sha256","")))return false;
        }
        try(var walk=Files.walk(base)){
            var paths=walk.iterator();
            while(paths.hasNext()){
                w.control();
                Path path=paths.next();
                if(!Files.isDirectory(path,LinkOption.NOFOLLOW_LINKS)&&!expected.contains(path))return false;
            }
        }
        return true;
    }
    static Object install(LauncherServicesWorker w,String id)throws Exception{
        Map<String,Object>a=artifact(id);Path destination=directory(w,a);boolean present=installed(w,a),already=present&&intact(w,a);Path backup=null;
        if(!already){
            if(Files.exists(w.rootDirectory().resolve("active.lock"),LinkOption.NOFOLLOW_LINKS))throw new IOException("Close Minecraft before installing a runtime");
            Path object=w.download(Json.text(a,"url",""),Json.text(a,"sha256",""),"SHA-256",Json.number(a,"bytes",-1));
            Path base=w.rootDirectory().resolve("runtimes");w.mkdir(base);
            // Each retry uses a new staging directory. No incomplete directory
            // is marked installed, nor is a previous runtime replaced.
            Path stage=base.resolve(".stage-"+UUID.randomUUID());Files.createDirectory(stage);boolean committed=false;
            try{
                Map<String,Object> receipt;
                // Published native archives use a 64MiB dictionary plus XZ
                // decoder overhead. Bound total decoder memory to 80MiB.
                try(InputStream file=Files.newInputStream(object,LinkOption.NOFOLLOW_LINKS);XZInputStream xz=new XZInputStream(file,81920)){
                    receipt=SafeRuntimeTar.extract(xz,stage,Json.text(a,"root",""),()->w.control());
                }
                Path jre=stage.resolve(Json.text(a,"root",""));
                for(String file:List.of("release","build-provenance.json","lib/modules","lib/orbis-capabilities.json","lib/server/libjvm.prx")){
                    Path p=checked(stage,jre.resolve(file));if(!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Incomplete native runtime: "+file);
                }
                byte[] magic;try(InputStream in=Files.newInputStream(jre.resolve("lib/server/libjvm.prx"))){magic=in.readNBytes(4);}
                if(!Arrays.equals(magic,new byte[]{0x4f,0x15,0x3d,0x1d}))throw new IOException("Runtime JVM is not an Orbis SELF module");
                receipt.put("archiveSha256",Json.text(a,"sha256",""));receipt.put("sourceCommit",Json.text(manifest(),"sourceCommit",""));receipt.put("active",false);receipt.put("physicalPS4ActivationVerified",false);
                atomic(stage.resolve("install.json"),Json.encode(receipt));w.control();
                if(present){backup=base.resolve(id+"-repair-backup-"+UUID.randomUUID());moveNew(destination,backup);}
                try{moveNew(stage,destination);committed=true;}catch(Exception failed){if(backup!=null&&!Files.exists(destination,LinkOption.NOFOLLOW_LINKS))moveNew(backup,destination);throw failed;}
            }finally{if(!committed)removeStage(stage);}
        }
        return Json.map("rows",List.of(Json.map("id",id,"title","Native Java "+Json.number(a,"version",0)+" installed","ps4Compatibility","Installed; activation unverified","description","Archive hash and extracted Orbis files verified. Current games still use their proven runtime.")),"message","Native runtime installed in shared storage. Game activation requires a separately validated native loader; it was NOT switched automatically.","installed",true,"alreadyInstalled",already,"repaired",backup!=null,"backupPath",backup==null?"":backup.toString(),"runtimeActivated",false,"physicalPS4Tested",false);
    }
    static void removeStage(Path stage)throws IOException{
        if(!stage.getFileName().toString().startsWith(".stage-"))throw new IOException("Invalid runtime staging directory");
        try(java.util.stream.Stream<Path>walk=Files.walk(stage)){for(Path p:walk.sorted(Comparator.reverseOrder()).toList())Files.delete(p);}
    }
}
