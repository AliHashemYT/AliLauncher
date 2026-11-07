package org.ps4java.services;

import java.io.IOException;
import java.util.*;

/** AliLauncher — created and maintained by AliHashemYT.
 * Reports native runtime support honestly; a desktop Java download is never installed as Orbis Java. */
final class RuntimeCatalog {
    static final String ABI="alilauncher-orbis-static-jni17-c1";
    static Object handle(LauncherServicesWorker w,Map<String,Object>q,String action)throws Exception{
        if(!action.equals("runtime.catalog")&&!action.equals("runtime.inspect"))throw new IOException("Runtime download unavailable: no approved compatible native runtime artifact is configured");
        List<Object> rows=new ArrayList<>();
        rows.add(Json.map("id","java17","title","Java17 — bundled native C1 runtime","version","17","ps4Compatibility","Existing verified game runtime","description","Used by the preserved Minecraft1.8.9/1.20.1 path. Statically linked JNI/GPU bindings; no runtime download required.","downloadable",false,"installed",true));
        rows.add(Json.map("id","java21","title","Java21 — native integration required","version","21","ps4Compatibility","Not implemented","description","Desktop Java archives and another launcher's PRX exports are not ABI-compatible substitutes.","downloadable",false,"installed",false));
        rows.add(Json.map("id","java25","title","Java25 — isolated experimental port","version","25","ps4Compatibility","Separate development application","description","Java25/C1/Vulkan port checks exist separately. This stable Java17 launcher cannot activate a downloaded Java25 JVM.","downloadable",false,"installed",false));
        return Json.map("rows",rows,"message","Native runtime inventory. On-demand Java21/25 remains blocked by compatible native loader/ABI and approved artifacts.","runtimeAbi",ABI,"downloadInstallerReady",false,"requiresNativeLoaderIntegration",true,"desktopRuntimeAccepted",false,"externalRuntimeSource","none configured","physicalPS4TestedInThisRevision",false);
    }
}
