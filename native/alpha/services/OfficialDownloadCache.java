package org.ps4java.services;

import java.nio.file.*;
import java.util.Set;

/** AliLauncher — created and maintained by AliHashemYT.
 * Reuses the verified/resumable downloader for legacy official content.
 * No credentials are needed by these official public download endpoints.
 */
public final class OfficialDownloadCache {
    public interface Progress { void update(String stage,long completed,long total)throws java.io.IOException; }
    private static final Set<String> HOSTS=Set.of("piston-meta.mojang.com","piston-data.mojang.com",
        "launchermeta.mojang.com","launcher.mojang.com","libraries.minecraft.net","resources.download.minecraft.net");
    private final LauncherServicesWorker worker;
    public OfficialDownloadCache(Path root,Progress progress)throws Exception {
        root=root.toAbsolutePath().normalize();
        Path jobs=root.resolve("jobs");LauncherServicesWorker.checked(root,jobs);
        Files.createDirectories(jobs);LauncherServicesWorker.requireDirectory(jobs);
        Path job=Files.createTempDirectory(jobs,"official189-");
        worker=new LauncherServicesWorker(root,job,new LauncherServicesWorker.Https());
        worker.observer=(phase,current,total)->{if(progress!=null)progress.update(phase,current,total);};
    }
    public Path fetch(String url,String sha1,long bytes)throws Exception {
        java.net.URI uri=LauncherServicesWorker.uri(url);
        if(!HOSTS.contains(uri.getHost()))throw new java.io.IOException("Unapproved official content host");
        return worker.download(url,sha1,"SHA-1",bytes);
    }
}
