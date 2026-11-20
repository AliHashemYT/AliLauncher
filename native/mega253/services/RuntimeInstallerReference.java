package org.ps4java.services;
// AliLauncher — created and maintained by AliHashemYT. Host files, no PS4 pass.
import java.io.*;
import java.nio.file.*;
import java.util.*;
import static org.ps4java.services.LauncherServicesWorker.*;
public final class RuntimeInstallerReference {
    static int checks;
    interface Op{void run()throws Exception;}
    static void check(boolean v){if(!v)throw new AssertionError("Runtime installer check "+checks);checks++;}
    static void reject(Op op)throws Exception{try{op.run();throw new AssertionError("Accepted unsafe archive");}catch(IOException expected){checks++;}}
    static byte[] tar(String name,int type,byte[]data)throws Exception{
        byte[]h=new byte[512];byte[]n=name.getBytes(java.nio.charset.StandardCharsets.US_ASCII);System.arraycopy(n,0,h,0,n.length);
        byte[]size=String.format(Locale.ROOT,"%011o",data.length).getBytes();System.arraycopy(size,0,h,124,size.length);h[156]=(byte)type;Arrays.fill(h,148,156,(byte)' ');long checksum=0;for(byte b:h)checksum+=b&255;
        byte[]sum=String.format(Locale.ROOT,"%06o",checksum).getBytes();System.arraycopy(sum,0,h,148,sum.length);h[154]=0;h[155]=' ';
        ByteArrayOutputStream out=new ByteArrayOutputStream();out.write(h);out.write(data);out.write(new byte[(512-data.length%512)%512+1024]);return out.toByteArray();
    }
    public static void main(String[]args)throws Exception{
        Path fixture=Path.of(args[0]);Files.createDirectories(fixture);
        Path good=Files.createDirectory(fixture.resolve("good"));SafeRuntimeTar.extract(new ByteArrayInputStream(tar("jdk25/config/value.txt",'0',new byte[]{4,5,6})),good,"jdk25",()->{});check(Arrays.equals(Files.readAllBytes(good.resolve("jdk25/config/value.txt")),new byte[]{4,5,6}));
        int index=0;for(String path:List.of("../escape","jdk25/../../escape","/jdk25/absolute","other/value","jdk25/a\\b","jdk25/a/../b")){
            final Path stage=Files.createDirectory(fixture.resolve("bad"+(index++)));byte[]t=tar(path,'0',new byte[0]);reject(()->SafeRuntimeTar.extract(new ByteArrayInputStream(t),stage,"jdk25",()->{}));
        }
        for(int type:new int[]{'1','2','3','4','6','x','g','L'}){Path stage=Files.createDirectory(fixture.resolve("type"+type));reject(()->SafeRuntimeTar.extract(new ByteArrayInputStream(tar("jdk25/file",type,new byte[0])),stage,"jdk25",()->{}));}
        byte[]bad=tar("jdk25/a",'0',new byte[]{7});bad[2]^=1;Path checksum=Files.createDirectory(fixture.resolve("checksum"));reject(()->SafeRuntimeTar.extract(new ByteArrayInputStream(bad),checksum,"jdk25",()->{}));
        Path shortFile=Files.createDirectory(fixture.resolve("truncated"));reject(()->SafeRuntimeTar.extract(new ByteArrayInputStream(new byte[12]),shortFile,"jdk25",()->{}));
        Path cancelled=Files.createDirectory(fixture.resolve("cancelled"));reject(()->SafeRuntimeTar.extract(new ByteArrayInputStream(tar("jdk25/file",'0',new byte[0])),cancelled,"jdk25",()->{throw new IOException("Cancelled");}));
        Path root=fixture.resolve("launcher"),job=root.resolve("jobs/runtime-test");Files.createDirectories(job);final int[]calls={0};Path archive=Path.of(args[1]);String id=args[2];Map<String,Object>artifact=NativeRuntimeInstaller.artifact(id);String runtimeRoot=Json.text(artifact,"root","");
        LauncherServicesWorker w=new LauncherServicesWorker(root,job,(url,offset,etag)->{calls[0]++;check(offset==0&&url.equals(Json.text(artifact,"url","")));return new Reply(200,new LinkedHashMap<>(),Files.newInputStream(archive));});
        Map<String,Object>result=Json.object(NativeRuntimeInstaller.install(w,id));check(Json.flag(result,"installed",false)&&!Json.flag(result,"runtimeActivated",true)&&calls[0]==1);
        check(Json.flag(Json.object(NativeRuntimeInstaller.install(w,id)),"alreadyInstalled",false)&&calls[0]==1);
        Path installed=NativeRuntimeInstaller.directory(w,artifact);Path module=installed.resolve(runtimeRoot+"/lib/server/libjvm.prx");String original=hash(module,"SHA-256");Files.write(module,new byte[]{1,2,3});
        Map<String,Object>repaired=Json.object(NativeRuntimeInstaller.install(w,id));check(Json.flag(repaired,"repaired",false)&&hash(module,"SHA-256").equals(original)&&calls[0]==1);
        check(Arrays.equals(Files.readAllBytes(Path.of(Json.text(repaired,"backupPath","")).resolve(runtimeRoot+"/lib/server/libjvm.prx")),new byte[]{1,2,3}));
        check(!Files.exists(root.resolve("instances")));check(Files.list(root.resolve("runtimes")).noneMatch(p->p.getFileName().toString().startsWith(".stage-")));
        Files.writeString(installed.resolve("install.json"),"{");
        check(Json.flag(Json.object(NativeRuntimeInstaller.install(w,id)),"repaired",false));
        Files.writeString(installed.resolve("unexpected.jar"),"untracked");
        Map<String,Object> cleaned=Json.object(NativeRuntimeInstaller.install(w,id));
        check(!Files.exists(installed.resolve("unexpected.jar")) && Files.isRegularFile(Path.of(Json.text(cleaned,"backupPath","")).resolve("unexpected.jar")));
        reject(()->NativeRuntimeInstaller.install(w,"windows25"));
        System.out.println(Json.encode(Json.map("status","PC_NATIVE_ARCHIVE_INSTALL_PASSED_NOT_PS4","checks",checks,"realPinnedNativeArchiveInstalled",true,"version",Json.number(artifact,"version",0),"runtimeActivated",false,"networkRequests",0)));
    }
}
