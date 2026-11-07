package org.ps4java.services;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import static org.ps4java.services.LauncherServicesWorker.*;

/** AliLauncher by AliHashemYT. Actual downloader with an injected HTTP boundary. */
public final class DownloadRecoveryReference {
    static int checks;
    static void check(boolean b)throws IOException{checks++;if(!b)throw new IOException("Download recovery check "+checks);}
    static final class Fake implements Transport {
        byte[] bytes;int requests,status=200;long offset=-1;
        Fake(byte[] value){bytes=value;}
        public Reply open(String url,long from,String etag)throws Exception{
            requests++;offset=from;
            Map<String,List<String>> headers=new LinkedHashMap<>();headers.put("ETag",List.of("fixture-1"));
            int response=status;
            if(from>0&&status==200){response=206;headers.put("Content-Range",List.of("bytes "+from+"-"+(bytes.length-1)+"/"+bytes.length));}
            return new Reply(response,headers,new ByteArrayInputStream(Arrays.copyOfRange(bytes,(int)from,bytes.length)));
        }
    }
    public static void main(String[]args)throws Exception {
        Path root=Path.of(args[0]).toAbsolutePath(),job=root.resolve("jobs/reference");Files.createDirectories(job);
        byte[] bytes="AliLauncher verified fixture content".getBytes(java.nio.charset.StandardCharsets.UTF_8);
        Path original=root.resolve("fixture.bin");Files.write(original,bytes);String sha=hash(original,"SHA-256");
        String url="https://cdn.modrinth.com/data/fixture/download.jar";Fake fake=new Fake(bytes);
        LauncherServicesWorker worker=new LauncherServicesWorker(root,job,fake);
        Path file=worker.download(url,sha,"SHA-256",bytes.length);check(fake.requests==1);check(Arrays.equals(bytes,Files.readAllBytes(file)));
        worker.download(url,sha,"SHA-256",bytes.length);check(fake.requests==1);
        Files.writeString(file,"corrupt cache");worker.download(url,sha,"SHA-256",bytes.length);check(fake.requests==2);check(hash(file,"SHA-256").equals(sha));
        Files.delete(file);Path partial=file.resolveSibling(file.getFileName()+".part"),meta=partial.resolveSibling(partial.getFileName()+".json");
        Files.write(partial,bytes);atomic(meta,Json.encode(Json.map("url",url,"etag","fixture-1","hash",sha,"size",bytes.length)));
        worker.download(url,sha,"SHA-256",bytes.length);check(fake.requests==2);check(!Files.exists(partial)&&!Files.exists(meta));check(Arrays.equals(bytes,Files.readAllBytes(file)));
        Files.delete(file);Files.write(partial,Arrays.copyOf(bytes,7));atomic(meta,Json.encode(Json.map("url",url,"etag","fixture-1")));
        worker.download(url,sha,"SHA-256",bytes.length);check(fake.offset==7);check(Arrays.equals(bytes,Files.readAllBytes(file)));
        Files.delete(file);fake.status=503;
        try{worker.download(url,sha,"SHA-256",bytes.length);throw new IllegalStateException("HTTP failure accepted");}catch(IOException expected){checks++;}
        check(!Files.exists(file));fake.status=200;
        byte[] wrong="wrong-content".getBytes(java.nio.charset.StandardCharsets.UTF_8);fake.bytes=wrong;
        try{worker.download(url,sha,"SHA-256",wrong.length);throw new IllegalStateException("Hash failure accepted");}catch(IOException expected){checks++;}
        check(!Files.exists(file));check(Arrays.equals(bytes,Files.readAllBytes(original)));
        System.out.println(Json.encode(Json.map("status","PC_download_recovery_passed_not_PS4","checks",checks,"realHttpUsed",false,"originalPreserved",true)));
    }
}
