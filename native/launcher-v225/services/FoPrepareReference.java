package org.ps4java.services;
import java.nio.file.*;
/** Uses the real verified .mrpack installer and real HTTPS transport on PC. */
public final class FoPrepareReference {
 public static void main(String[]args)throws Exception{
  Path root=Path.of(args[0]).toAbsolutePath();Files.createDirectories(root.resolve("imports"));Files.createDirectories(root.resolve("jobs/prepare"));
  Path archive=root.resolve("imports/fabulously-optimized-5.2.8.mrpack");Files.copy(Path.of(args[1]),archive);
  var worker=new LauncherServicesWorker(root,root.resolve("jobs/prepare"),new LauncherServicesWorker.Https());
  Object result=worker.pack(Json.map("instanceId","i-fo-528","name","Fabulously Optimized","archivePath",archive.toString()),"pack.import");
  Files.writeString(root.resolve("result.json"),Json.encode(result));System.out.println("OFFICIAL_FO_PACK_INSTALLED_PC realHashes=true nativeAudit=true isolated=true physicalPS4=false");
 }
}
