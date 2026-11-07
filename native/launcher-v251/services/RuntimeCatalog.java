package org.ps4java.services;

import java.io.IOException;
import java.util.*;

/** AliLauncher — created and maintained by AliHashemYT.
 * Reports native runtime support honestly; a desktop Java download is never installed as Orbis Java. */
final class RuntimeCatalog {
    static final String ABI="alilauncher-orbis-static-jni17-c1";
    static Object handle(LauncherServicesWorker w,Map<String,Object>q,String action)throws Exception{
        if(action.equals("runtime.install"))return NativeRuntimeInstaller.install(w,Json.text(q,"runtimeId",""));
        if(!action.equals("runtime.catalog")&&!action.equals("runtime.inspect"))throw new IOException("Unknown native runtime action");
        if(action.equals("runtime.inspect")&&!Json.text(q,"runtimeId","java17").equals("java17")){
            Map<String,Object>a=NativeRuntimeInstaller.artifact(Json.text(q,"runtimeId",""));String id=Json.text(a,"id","");
            return Json.map("rows",List.of(Json.map("id","install:"+id,"title","Install / verify native Java "+Json.number(a,"version",0),"ps4Compatibility","Download only; game activation unverified","description","Cyrene OpenJDK Orbis, pinned SHA-256. Does not replace the working Java17 runtime or alter any instance.")),"message","Select Install to download a genuine Orbis runtime. Desktop Java is rejected. Installation does not enable it for gameplay.");
        }
        List<Object> rows=new ArrayList<>();
        rows.add(Json.map("id","java17","title","Java17 — bundled native C1 runtime","version","17","ps4Compatibility","Existing verified game runtime","description","Used by the preserved Minecraft1.8.9/1.20.1 path. Statically linked JNI/GPU bindings; no runtime download required.","downloadable",false,"installed",true));
        for(Object value:Json.array(NativeRuntimeInstaller.manifest().get("artifacts"))){Map<String,Object>a=Json.object(value);boolean installed=NativeRuntimeInstaller.installed(w,a);
            rows.add(Json.map("id",Json.text(a,"id",""),"title","Java"+Json.number(a,"version",0)+" — native Orbis download","version",Long.toString(Json.number(a,"version",0)),"ps4Compatibility",installed?"Installed; activation unverified":"Download available; activation unverified","description","Pinned Cyrene OpenJDK native archive. Shared cache, verified extraction, no automatic runtime switch.","downloadable",true,"installed",installed));
        }
        if(java.nio.file.Files.isRegularFile(java.nio.file.Path.of("/app0/runtime-c2/ready.ini")))rows.add(Json.map("id","c2-test","title","C2 + Parallel GC — isolated native validation","ps4Compatibility","Experimental; not enabled in Minecraft","description","Explicitly starts a fresh test process. Checks arithmetic, exceptions, objects, threads and GC; no worlds or accounts are opened.","downloadable",false,"installed",true));
        return Json.map("rows",rows,"message","Native runtime downloads are separate from game activation. Existing games keep the proven runtime; new native loader integration still requires PS4 validation.","runtimeAbi",ABI,"downloadInstallerReady",true,"requiresNativeLoaderIntegration",true,"desktopRuntimeAccepted",false,"externalRuntimeSource","CyreneLauncher/orbis-openjdk pinned source and archive hashes","physicalPS4TestedInThisRevision",false);
    }
}
