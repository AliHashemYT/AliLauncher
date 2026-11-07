package org.ps4java.services;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/** AliLauncher — created and maintained by AliHashemYT. Host fixtures are not PS4 evidence. */
public final class RuntimeRecoveryReference {
    static int checks;
    static void check(boolean value,String label){if(!value)throw new AssertionError(label);checks++;}
    interface Operation {void run()throws Exception;}
    static void reject(Operation operation,String label)throws Exception{try{operation.run();throw new AssertionError("Accepted "+label);}catch(IOException expected){checks++;}}
    static Map<String,Object> request(String content){return Json.map("instanceId","i-test","contentId",content);}
    public static void main(String[]args)throws Exception{
        Path top=Path.of(args[0]).toAbsolutePath().normalize(),root=top.resolve("launcher"),job=root.resolve("jobs/j-test"),instance=root.resolve("instances/i-test"),game=instance.resolve("game"),logs=game.resolve("logs");
        Files.createDirectories(job);Files.createDirectories(logs);Files.createDirectories(game.resolve("crash-reports"));Files.writeString(instance.resolve("instance.ini"),"schema=2\nid=i-test\nminecraft=1.20.1\nloader=vanilla\nheapMiB=1536\n");
        LauncherServicesWorker worker=new LauncherServicesWorker(root,job,(url,offset,etag)->{throw new IOException("Host fixture forbids network");});CrashPreview preview=new CrashPreview(worker);
        Path log=logs.resolve("latest.log");String jwt="eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJwc" + "ml2YXRlIn0.aVeryLongSignatureValue";
        String sensitive="access_token=private-access-value\nRefreshToken: private-refresh-value\nAuthorization: Bearer private-auth-value\n<PrivatePlayer> private chat words\nUUID of player PrivatePlayer is 12345678-1234-1234-1234-123456789abc\nemail private@example.invalid address192.168.1.15:25565\nIPv6 2001:db8::1\nPath /data/ps4java/launcher/v1/accounts/private.json\nUnlabelled "+jwt+"\njava.lang.OutOfMemoryError: Java heap space\n\tat net.minecraft.client.Main.run(Main.java:123)\n";
        Files.writeString(log,sensitive);Map<String,Object> q=request("logs/latest.log");Map<String,Object> result=Json.object(preview.handle(q,"logs.sanitizedPreview"));String rendered=Json.encode(result);
        for(String privateValue:new String[]{"private-access-value","private-refresh-value","private-auth-value","PrivatePlayer","private chat words","private@example.invalid","192.168.1.15","2001:db8::1","/data/ps4java",jwt})check(!rendered.contains(privateValue),"redacted "+privateValue);
        check(rendered.contains("OutOfMemoryError")&&rendered.contains("Main.run"),"useful exception retained");check(!Json.flag(result,"uploaded",true),"no automatic upload");
        String digest=Json.text(result,"reviewSha256","");check(digest.matches("[a-f0-9]{64}"),"preview digest");
        reject(()->preview.handle(q,"logs.sanitizedExport"),"unconfirmed export");q.put("confirmSanitizedExport",true);q.put("reviewSha256","a".repeat(64));reject(()->preview.handle(q,"logs.sanitizedExport"),"unreviewed export");q.put("reviewSha256",digest);
        Map<String,Object> exported=Json.object(preview.handle(q,"logs.sanitizedExport"));Path report=Path.of(Json.text(exported,"path",""));check(report.startsWith(root.resolve("shared-reports"))&&Files.isRegularFile(report),"local report written");String reportText=Files.readString(report);check(!reportText.contains("private-access-value")&&reportText.contains("OutOfMemoryError"),"export is sanitized");check(Files.readString(log).equals(sensitive),"original log unchanged");
        preview.handle(q,"logs.sanitizedExport");check(Files.readString(report).equals(reportText),"repeat identical export idempotent");
        Files.writeString(log,"changed report\n");reject(()->preview.handle(q,"logs.sanitizedExport"),"changed source review");check(Files.readString(report).equals(reportText),"previous report preserved");
        reject(()->preview.handle(request("../accounts/secrets.txt"),"logs.sanitizedPreview"),"outside log root");reject(()->preview.handle(request("config/account.txt"),"logs.sanitizedPreview"),"non-log category");
        Files.writeString(log,"x".repeat(CrashPreview.MAX_LINE+1));Map<String,Object> longLine=Json.object(preview.handle(request("logs/latest.log"),"logs.sanitizedPreview"));check(Json.encode(longLine).contains("overlong log line omitted"),"long line bounded");
        try(OutputStream out=Files.newOutputStream(log)){byte[] b="ordinary line\n".getBytes(StandardCharsets.UTF_8);for(int i=0;i<12000;i++)out.write(b);}
        result=Json.object(preview.handle(request("logs/latest.log"),"logs.sanitizedPreview"));check(Json.flag(result,"tailOnly",false),"tail bounded");check(Json.array(result.get("rows")).size()<=201,"line bound");
        Path crash=game.resolve("crash-reports/crash-test.txt");Files.writeString(crash,"FIRST_REAL_FAILURE\n");check(Json.encode(preview.handle(request(""),"logs.sanitizedPreview")).contains("FIRST_REAL_FAILURE"),"prefer crash report");
        boolean symlinks=false;try{Path link=logs.resolve("linked.txt");Files.createSymbolicLink(link,crash);symlinks=true;reject(()->preview.handle(request("logs/linked.txt"),"logs.sanitizedPreview"),"linked log");}catch(UnsupportedOperationException|FileSystemException noPrivilege){}
        Map<String,Object> runtimes=Json.object(RuntimeCatalog.handle(worker,new LinkedHashMap<>(),"runtime.catalog"));check(Json.flag(runtimes,"downloadInstallerReady",false),"native download implementation");check(Json.flag(runtimes,"requiresNativeLoaderIntegration",false),"download not activation");check(!Json.flag(runtimes,"desktopRuntimeAccepted",true),"desktop binaries rejected");check(Json.array(runtimes.get("rows")).size()==3,"runtime support rows");
        reject(()->RuntimeCatalog.handle(worker,new LinkedHashMap<>(),"runtime.install"),"unverified runtime install");
        System.out.println(Json.encode(Json.map("status","PC_REFERENCE_PASSED_NOT_PS4","checks",checks,"symlinkFixtureExecuted",symlinks,"networkRequests",0,"originalLogPreserved",true,"automaticSharing",false,"runtimeInstallerReady",Json.flag(runtimes,"downloadInstallerReady",false))));
    }
}
