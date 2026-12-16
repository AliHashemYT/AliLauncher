package org.ps4java.services;

import java.nio.file.*;
import java.util.*;

/** AliLauncher, created and maintained by AliHashemYT. PC only: the launcher's own mod picker (AutoMods of the packaged
 * launch jar) with the real Modrinth. Arguments: the extracted package, the launcher folder, the game's id. */
public final class PickMods {
    public static void main(String[]a)throws Exception{
        Places.APP=Path.of(a[0]);System.setProperty("ps4java.trustStore",a[0]+"/runtime/lib/security/cacerts");Path root=Path.of(a[1]),job=root.resolve("jobs/pick");Files.createDirectories(job);
        Object o=new LauncherServicesWorker(root,job,new LauncherServicesWorker.Https()).dispatch(Json.map("action","mods.auto","instanceId",a[2],"quiet",false));
        System.out.println("PICKED "+Json.text(Json.object(o),"message",""));
    }
}
