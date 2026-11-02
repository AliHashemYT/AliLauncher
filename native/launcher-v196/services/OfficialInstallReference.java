package org.ps4java.services;
import java.io.*;
import java.nio.file.*;
import java.util.*;
/** Package-private installer exercised with legitimately retained PC files. Not an ownership or PS4 pass. */
public final class OfficialInstallReference {
 public static void main(String[]args)throws Exception{
  Path root=Path.of(args[0]);Files.createDirectories(root.resolve("jobs/install-reference"));Files.createDirectories(root.resolve("instances/preserved/game/saves"));
  Path sentinel=root.resolve("instances/preserved/game/saves/original.txt");Files.writeString(sentinel,"preserved-world-marker");
  Path client=Path.of(args[1]),assetRoot=Path.of(args[2]),libraries=Path.of(args[3]);
  Map<String,Path> names=new HashMap<>();try(var files=Files.walk(libraries)){files.filter(p->p.toString().endsWith(".jar")).forEach(p->names.put(p.getFileName().toString(),p));}
  LauncherServicesWorker.Https live=new LauncherServicesWorker.Https();int[] imports={0},requests={0};
  LauncherServicesWorker.Transport retained=(url,offset,etag)->{
   java.net.URI uri=java.net.URI.create(url);Path local=null;
   if(uri.getHost().equals("resources.download.minecraft.net"))local=assetRoot.resolve("objects").resolve(uri.getPath().substring(1));
   else if(uri.getPath().endsWith("/client.jar"))local=client;
   else if(uri.getPath().endsWith(".jar"))local=names.get(Path.of(uri.getPath()).getFileName().toString());
   if(local==null||!Files.isRegularFile(local)){requests[0]++;return live.open(url,offset,etag);}
   imports[0]++;InputStream input=Files.newInputStream(local);input.skipNBytes(offset);
   Map<String,List<String>>headers=new HashMap<>();headers.put("ETag",List.of("retained-exact-file"));if(offset>0)headers.put("Content-Range",List.of("bytes "+offset+"-"+(Files.size(local)-1)+"/"+Files.size(local)));
   return new LauncherServicesWorker.Reply(offset>0?206:200,headers,input);
  };
  LauncherServicesWorker worker=new LauncherServicesWorker(root,root.resolve("jobs/install-reference"),retained);
  try{worker.dispatch(Json.map("action","minecraft.repair"));throw new AssertionError("Repair authorization gate bypassed");}catch(IOException expected){}
  try{OfficialGameInstall.ensure(root.toString(),new org.ps4java.auth.AccountSession.Ui(){public void display(String c,String u,String m){}public boolean pollCancel(){return false;}});throw new AssertionError("First-install ownership gate bypassed");}catch(IOException expected){}
  long begin=System.nanoTime();Object installed=OfficialGameInstall.install(worker,false);OfficialGameInstall.verify(root);
  Properties configuration=new Properties();try(var in=Files.newBufferedReader(OfficialGameInstall.configuration(root))){configuration.load(in);}
  if(!configuration.getProperty("client").equals(root.resolve("shared/1.20.1/client.jar").toString()))throw new AssertionError("Client configuration binding");
  Path copied=Path.of(configuration.getProperty("client"));byte[] before=Files.readAllBytes(copied);before[200]^=1;Files.write(copied,before);
  try{OfficialGameInstall.verify(root);throw new AssertionError("Corrupt client accepted");}catch(IOException expected){}
  Object repaired=OfficialGameInstall.install(worker,true);OfficialGameInstall.verify(root);
  if(!Files.readString(sentinel).equals("preserved-world-marker"))throw new AssertionError("World altered");
  Map<String,Object>result=Json.map("status","PC_only_exact_installer_pass","install",installed,"repair",repaired,"elapsedMs",(System.nanoTime()-begin)/1000000L,"retainedFileReads",imports[0],"publicHttpsRequests",requests[0],"ownershipGatesRejectUnauthenticatedCalls",true,"signedOriginalPreparedLocally",true,"corruptionDetectedAndRepaired",true,"existingWorldMarkerPreserved",true,"physicalPs4",false,"authenticationPerformed",false,"gameStarted",false);
  Files.writeString(root.resolve("reference-result.json"),Json.encode(result));System.out.println(Json.encode(result));
 }
}
