package org.ps4java.forge189;

import java.io.*;
import java.net.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.*;
import javax.net.ssl.HttpsURLConnection;
import org.ps4java.services.Json;
import org.ps4java.services.TrustedHttps;

/** Reviewed legacy Forge content, isolated from the proven modern runtime and user saves. */
public final class Forge189Content {
    public static final String FORGE_VERSION="11.15.1.2318";
    public static final String FORGE_COORDINATE="net.minecraftforge:forge:1.8.9-11.15.1.2318-1.8.9";
    public static final String LOCK_SHA256="959e307dcb4697464387e0e828f1cb72fd05a2d611df7c2409807dc6436010f3";
    public static final String PLAN_PATH="shared/1.8.9/forge-11.15.1.2318/launch-plan.json";
    static final long MAX_FILE=64L*1024*1024;
    static final Set<String> HOSTS=Set.of("maven.minecraftforge.net","libraries.minecraft.net");
    public interface Ownership { boolean verifiedJavaOwnership(); }
    public interface Progress {void update(String stage,long completed,long total)throws IOException;}
    interface Transport {InputStream open(String url)throws Exception;}
    static final class Https implements Transport {
        Https()throws Exception{TrustedHttps.configure();}
        public InputStream open(String location)throws Exception{
            for(int redirects=0;redirects<6;redirects++){
                URI u=uri(location);HttpsURLConnection c=(HttpsURLConnection)u.toURL().openConnection();
                c.setConnectTimeout(15000);c.setReadTimeout(30000);c.setInstanceFollowRedirects(false);
                c.setRequestProperty("User-Agent","OrbisCraft-Legacy189/0.1 (native PS4 development)");
                c.setRequestProperty("Accept-Encoding","identity");
                int status;try{status=c.getResponseCode();}catch(Exception e){c.disconnect();throw new IOException("Forge content host "+u.getHost()+"; "+TrustedHttps.reason(e));}
                if(Set.of(301,302,303,307,308).contains(status)){String next=c.getHeaderField("Location");c.disconnect();if(next==null)throw new IOException("Forge redirect missing location");location=u.resolve(next).toString();continue;}
                if(status!=200){c.disconnect();throw new IOException("Forge content host "+u.getHost()+"; HTTP "+status);}
                return new FilterInputStream(c.getInputStream()){public void close()throws IOException{try{super.close();}finally{c.disconnect();}}};
            }throw new IOException("Forge redirect limit");
        }
    }
    private final Path root,adaptation;private final Map<String,Object> lock;private final Progress progress;private final Transport transport;
    public Forge189Content(Path root,Path reviewedLock,Path adaptation,Progress progress)throws Exception{this(root,reviewedLock,adaptation,progress,new Https());}
    Forge189Content(Path root,Path reviewedLock,Path adaptation,Progress progress,Transport transport)throws Exception{
        this.root=root.toAbsolutePath().normalize();this.adaptation=adaptation;this.progress=progress==null?(s,c,t)->{}:progress;this.transport=transport;
        if(Files.isSymbolicLink(reviewedLock)||!hash(reviewedLock,"SHA-256").equals(LOCK_SHA256))throw new IOException("Forge reviewed lock differs from compiled pin");
        lock=Json.object(Json.parse(Files.readString(reviewedLock,StandardCharsets.UTF_8)));
        if(!FORGE_COORDINATE.equals(Json.text(lock,"coordinate",""))||!"1.8.9".equals(Json.text(lock,"minecraft","")))throw new IOException("Forge lock identity mismatch");
        mkdir(this.root);
    }
    static URI uri(String location)throws IOException{
        try{URI u=URI.create(location);if(!"https".equals(u.getScheme())||u.getHost()==null||!HOSTS.contains(u.getHost().toLowerCase(Locale.ROOT))||u.getUserInfo()!=null||u.getRawQuery()!=null||u.getFragment()!=null||u.getPort()!=-1&&u.getPort()!=443)throw new IOException("Unapproved Forge content URL");return u;}catch(IllegalArgumentException e){throw new IOException("Invalid Forge content URL");}
    }
    static void checkLinks(Path path)throws IOException{Path p=path.toAbsolutePath().normalize().getRoot();for(Path part:path.toAbsolutePath().normalize()){p=p.resolve(part);if(Files.isSymbolicLink(p))throw new IOException("Forge content symlink refused");}}
    static Path relative(Path root,String value)throws IOException{
        if(value.isEmpty()||value.length()>512||value.startsWith("/")||value.indexOf('\\')>=0||value.indexOf(':')>=0||value.indexOf('\0')>=0)throw new IOException("Unsafe Forge content path");
        for(String part:value.split("/",-1))if(part.isEmpty()||part.equals(".")||part.equals("..")||part.endsWith(".")||part.endsWith(" ")||part.chars().anyMatch(c->c<32)||part.toLowerCase(Locale.ROOT).matches("(con|prn|aux|nul|com[1-9]|lpt[1-9])(\\..*)?"))throw new IOException("Unsafe Forge path component");
        Path p=root.resolve(value).toAbsolutePath().normalize();if(!p.startsWith(root.toAbsolutePath().normalize()))throw new IOException("Forge content escaped storage");checkLinks(p);return p;
    }
    static void mkdir(Path path)throws IOException{checkLinks(path);Files.createDirectories(path);if(!Files.isDirectory(path,LinkOption.NOFOLLOW_LINKS))throw new IOException("Forge directory unavailable");}
    static String hash(Path path,String algorithm)throws Exception{MessageDigest d=MessageDigest.getInstance(algorithm);try(InputStream in=Files.newInputStream(path)){byte[]b=new byte[65536];for(int n;(n=in.read(b))>=0;)if(n>0)d.update(b,0,n);}return HexFormat.of().formatHex(d.digest());}
    static void atomic(Path destination,byte[] data)throws IOException{
        checkLinks(destination);mkdir(destination.getParent());Path tmp=Files.createTempFile(destination.getParent(),destination.getFileName()+".",".pending");
        try{try(FileChannel c=FileChannel.open(tmp,StandardOpenOption.WRITE)){java.nio.ByteBuffer b=java.nio.ByteBuffer.wrap(data);while(b.hasRemaining())c.write(b);c.force(true);}Files.move(tmp,destination,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}finally{Files.deleteIfExists(tmp);}
    }
    boolean valid(Path path,Map<String,Object> descriptor)throws Exception{
        checkLinks(path);return Files.isRegularFile(path,LinkOption.NOFOLLOW_LINKS)&&Files.size(path)==Json.number(descriptor,"bytes",-1)&&hash(path,"SHA-256").equals(Json.text(descriptor,"sha256",""))&&hash(path,"SHA-1").equals(Json.text(descriptor,"sha1",""));
    }
    Path materialize(Path destination,Map<String,Object> descriptor)throws Exception{
        String url=Json.text(descriptor,"url","");uri(url);long size=Json.number(descriptor,"bytes",-1);String sha=Json.text(descriptor,"sha256","");
        if(size<0||size>MAX_FILE||!sha.matches("[a-f0-9]{64}")||!Json.text(descriptor,"sha1","").matches("[a-f0-9]{40}"))throw new IOException("Forge hash and size pin required");
        if(valid(destination,descriptor))return destination;mkdir(destination.getParent());Path part=Files.createTempFile(destination.getParent(),destination.getFileName()+".",".download");
        try{long total=0;try(InputStream in=transport.open(url);OutputStream out=Files.newOutputStream(part)){byte[]b=new byte[65536];for(int n;(n=in.read(b))>=0;){if(n==0)continue;if(total+n>size)throw new IOException("Forge download exceeds expected size");out.write(b,0,n);total+=n;}}
            if(total!=size||!valid(part,descriptor))throw new IOException("Forge download integrity mismatch");
            try(FileChannel c=FileChannel.open(part,StandardOpenOption.WRITE)){c.force(true);}Files.move(part,destination,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);return destination;
        }finally{Files.deleteIfExists(part);}
    }
    /** Production entry requires the launcher's already-verified account, never an offline ownership assertion. */
    public Map<String,Object> prepare(Ownership account)throws Exception{if(account==null||!account.verifiedJavaOwnership())throw new IOException("Verified Minecraft Java ownership required");return prepareReviewedContent();}
    Map<String,Object> prepareReviewedContent()throws Exception{
        Path vanilla=relative(root,"shared/1.8.9/launch-plan.json");
        if(!Files.isRegularFile(vanilla,LinkOption.NOFOLLOW_LINKS))throw new IOException("Prepare reviewed official Minecraft 1.8.9 content first");
        Map<String,Object> base=Json.object(Json.parse(Files.readString(vanilla,StandardCharsets.UTF_8)));
        if(!"1.8.9".equals(Json.text(base,"version",Json.text(base,"minecraft",""))))throw new IOException("Forge parent is not Minecraft 1.8.9");
        Path forgeDir=relative(root,"shared/1.8.9/forge-"+FORGE_VERSION);mkdir(forgeDir);
        Map<String,Object> adapterPin=Json.object(lock.get("java17Adaptation"));
        if(!valid(adaptation,adapterPin))throw new IOException("Forge Java17 adapter differs from reviewed pin");
        Path installer=materialize(forgeDir.resolve("installer.jar"),Json.object(lock.get("installer")));
        byte[] profileBytes;try(ZipFile zip=new ZipFile(installer.toFile())){ZipEntry e=zip.getEntry("install_profile.json");if(e==null||e.getSize()<0||e.getSize()>1024*1024)throw new IOException("Forge install profile missing or oversized");try(InputStream in=zip.getInputStream(e)){profileBytes=in.readNBytes(1024*1024+1);}if(profileBytes.length>1024*1024)throw new IOException("Forge profile too large");}
        Map<String,Object> profile=Json.object(Json.parse(new String(profileBytes,StandardCharsets.UTF_8))),version=Json.object(profile.get("versionInfo"));
        if(!FORGE_COORDINATE.equals(Json.text(Json.object(profile.get("install")),"path",""))||!"1.8.9".equals(Json.text(version,"inheritsFrom",""))||!"net.minecraft.launchwrapper.Launch".equals(Json.text(version,"mainClass","")))throw new IOException("Forge install profile identity mismatch");
        List<Object> pins=Json.array(lock.get("libraries")),declared=Json.array(version.get("libraries"));if(pins.size()!=declared.size())throw new IOException("Forge library declaration mismatch");
        List<Object> inventory=new ArrayList<>(),classpath=new ArrayList<>();Set<String> overrides=new HashSet<>();int completed=0;
        Path adapter=forgeDir.resolve("forge17-adaptation.jar");if(!valid(adapter,adapterPin))atomic(adapter,Files.readAllBytes(adaptation));
        classpath.add(root.relativize(adapter).toString().replace('\\','/'));
        inventory.add(Json.map("coordinate","orbiscraft:forge17-pack200-adaptation:1","path",classpath.get(0),"bytes",Files.size(adapter),"sha1",hash(adapter,"SHA-1"),"sha256",hash(adapter,"SHA-256")));
        for(int i=0;i<pins.size();i++){
            Map<String,Object> pin=Json.object(pins.get(i)),lib=Json.object(declared.get(i));String coordinate=Json.text(pin,"coordinate","");
            if(!coordinate.equals(Json.text(lib,"name","")))throw new IOException("Unreviewed Forge dependency");
            if(!Json.flag(pin,"clientRequired",true))continue;
            Path file=relative(root,"shared/libraries/"+Json.text(pin,"path",""));materialize(file,pin);
            if(lib.containsKey("checksums")&&!Json.array(lib.get("checksums")).contains(Json.text(pin,"sha1","")))throw new IOException("Forge library upstream checksum mismatch");
            classpath.add(root.relativize(file).toString().replace('\\','/'));inventory.add(Json.map("coordinate",coordinate,"path",classpath.get(classpath.size()-1),"bytes",Files.size(file),"sha1",hash(file,"SHA-1"),"sha256",hash(file,"SHA-256")));
            String[] c=coordinate.split(":");overrides.add("shared/libraries/"+c[0].replace('.','/')+"/"+c[1]+"/");progress.update("forge-libraries",++completed,pins.size()-1);
        }
        for(Object raw:Json.array(lock.get("java17SupportLibraries"))){Map<String,Object> pin=Json.object(raw);Path file=relative(root,"shared/libraries/"+Json.text(pin,"path",""));materialize(file,pin);String path=root.relativize(file).toString().replace('\\','/');classpath.add(path);inventory.add(Json.map("coordinate",Json.text(pin,"coordinate",""),"path",path,"bytes",Files.size(file),"sha1",hash(file,"SHA-1"),"sha256",hash(file,"SHA-256")));}
        for(Object raw:Json.array(base.get("classpath"))){String path=String.valueOf(raw);relative(root,path);boolean overridden=false;for(String prefix:overrides)if(path.startsWith(prefix)){overridden=true;break;}if(!overridden&&!classpath.contains(path))classpath.add(path);}
        String arguments=Json.text(version,"minecraftArguments","");if(arguments.indexOf('"')>=0||arguments.indexOf('\n')>=0)throw new IOException("Unsupported Forge argument quoting");
        List<Object> argv=new ArrayList<>(Arrays.asList(arguments.trim().split("\\s+")));
        if(!argv.contains("--tweakClass")||!argv.contains("net.minecraftforge.fml.common.launcher.FMLTweaker"))throw new IOException("Forge tweaker missing");
        Map<String,Object> plan=Json.map("schema",1,"version","1.8.9","minecraft","1.8.9","loader","forge","loaderVersion",FORGE_VERSION,"forgeCoordinate",FORGE_COORDINATE,"versionId",Json.text(version,"id",""),"mainClass","net.minecraft.launchwrapper.Launch","gameArgumentsTemplate",argv,"classpath",classpath,"assetsRoot",base.get("assetsRoot"),"assetIndex",base.get("assetIndex"),"gameAssets",base.get("gameAssets"),"officialLoggingConfiguration",base.get("officialLoggingConfiguration"),"parentPlan","shared/1.8.9/launch-plan.json","parentPlanSha256",hash(vanilla,"SHA-256"),"inventory",inventory,"reviewedLockSha256",LOCK_SHA256,"expectedUpstreamJavaMajor",8,"candidateRuntimeJavaMajor",17,"launchClassLoader","isolated java.net.URLClassLoader with platform parent; bridge explicitly shared only","moduleOpens",Collections.emptyList(),"modSpecificCompatibilityNote","Some legacy cascading coremods reflect URLClassLoader.addURL and require narrow java.net opens; not enabled without an actual mod failure","authMaterialIncluded",false,"nativeLaunchEnabled",false,"physicalPS4Verified",false,"optifineIncluded",false);
        atomic(forgeDir.resolve("install_profile.json"),profileBytes);atomic(relative(root,PLAN_PATH),(Json.encode(plan)+"\n").getBytes(StandardCharsets.UTF_8));return plan;
    }
}
