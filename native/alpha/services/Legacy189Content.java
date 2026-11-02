package org.ps4java.legacy189;

import java.io.*;
import java.net.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.regex.*;
import javax.net.ssl.HttpsURLConnection;
import org.ps4java.services.Json;
import org.ps4java.services.TrustedHttps;

/** AliLauncher — created and maintained by AliHashemYT.
 * Official 1.8.9 content and credential-free launch planning. No console launch is implied. */
public final class Legacy189Content {
    public static final String VERSION="1.8.9";
    public static final String MANIFEST="https://piston-meta.mojang.com/mc/game/version_manifest_v2.json";
    public static final String METADATA_SHA1="d546f1707a3f2b7d034eece5ea2e311eda875787";
    static final long MAX_FILE=512L*1024*1024;
    static final Set<String> HOSTS=Set.of("piston-meta.mojang.com","piston-data.mojang.com","launchermeta.mojang.com","launcher.mojang.com","libraries.minecraft.net","resources.download.minecraft.net");
    static final Set<String> TOKENS=Set.of("auth_player_name","version_name","game_directory","assets_root","assets_index_name","auth_uuid","auth_access_token","user_properties","user_type");
    /** Implement only with the launcher's already-verified, unexpired Minecraft account session. */
    public interface Ownership { boolean verifiedJavaOwnership(); }
    public interface Progress { void update(String stage,long completed,long total)throws IOException; }
    interface Transport { InputStream open(String url)throws Exception; }
    static final class Https implements Transport {
        Https()throws Exception {TrustedHttps.configure();}
        public InputStream open(String location)throws Exception {
            for(int redirects=0;redirects<6;redirects++){
                URI u=uri(location);HttpsURLConnection c=(HttpsURLConnection)u.toURL().openConnection();
                c.setConnectTimeout(15000);c.setReadTimeout(20000);c.setInstanceFollowRedirects(false);
                c.setRequestProperty("User-Agent","OrbisCraft-Legacy189/0.1 (native PS4 development)");c.setRequestProperty("Accept-Encoding","identity");
                int status;try{status=c.getResponseCode();}catch(Exception e){c.disconnect();throw new IOException("Official content host "+u.getHost()+"; "+TrustedHttps.reason(e));}
                if(Set.of(301,302,303,307,308).contains(status)){
                    String next=c.getHeaderField("Location");c.disconnect();if(next==null)throw new IOException("Official redirect missing location");location=u.resolve(next).toString();continue;
                }
                if(status!=200){c.disconnect();throw new IOException("Official content host "+u.getHost()+"; HTTP "+status);}
                return new FilterInputStream(c.getInputStream()){public void close()throws IOException{try{super.close();}finally{c.disconnect();}}};
            }throw new IOException("Official redirect limit");
        }
    }
    private final Path root;private final Transport transport;private final Progress progress;
    private org.ps4java.services.OfficialDownloadCache downloads;
    public Legacy189Content(Path root,Progress progress)throws Exception{this(root,new Https(),progress);downloads=new org.ps4java.services.OfficialDownloadCache(this.root,(phase,current,total)->this.progress.update(phase,current,total));}
    Legacy189Content(Path root,Transport transport,Progress progress)throws IOException{
        this.root=root.toAbsolutePath().normalize();this.transport=transport;this.progress=progress==null?(s,c,t)->{}:progress;
        mkdir(this.root);
    }
    static URI uri(String value)throws IOException{
        try{URI u=URI.create(value);if(!"https".equals(u.getScheme())||u.getHost()==null||!HOSTS.contains(u.getHost().toLowerCase(Locale.ROOT))||u.getUserInfo()!=null||u.getRawQuery()!=null||u.getFragment()!=null||u.getPort()!=-1&&u.getPort()!=443)throw new IOException("Unapproved official content URL");return u;}catch(IllegalArgumentException e){throw new IOException("Invalid official content URL");}
    }
    static Path relative(Path base,String name)throws IOException{
        if(name.isEmpty()||name.length()>512||name.startsWith("/")||name.indexOf('\\')>=0||name.indexOf(':')>=0||name.indexOf('\0')>=0)throw new IOException("Unsafe content path");
        for(String p:name.split("/",-1))if(p.isEmpty()||p.equals(".")||p.equals("..")||p.endsWith(".")||p.endsWith(" ")||p.chars().anyMatch(c->c<32)||p.toLowerCase(Locale.ROOT).matches("(con|prn|aux|nul|com[1-9]|lpt[1-9])(\\..*)?"))throw new IOException("Unsafe content path");
        Path result=base.resolve(name).toAbsolutePath().normalize();if(!result.startsWith(base.toAbsolutePath().normalize()))throw new IOException("Content escaped storage");checkLinks(result);return result;
    }
    static void checkLinks(Path path)throws IOException{Path p=path.toAbsolutePath().normalize().getRoot();for(Path part:path.toAbsolutePath().normalize()){p=p.resolve(part);if(Files.isSymbolicLink(p))throw new IOException("Content symlink refused");}}
    static void mkdir(Path p)throws IOException{checkLinks(p);Files.createDirectories(p);if(!Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Content directory unavailable");}
    static String hash(Path p,String algorithm)throws Exception{MessageDigest d=MessageDigest.getInstance(algorithm);try(InputStream in=Files.newInputStream(p)){byte[]b=new byte[65536];for(int n;(n=in.read(b))>=0;)if(n>0)d.update(b,0,n);}return HexFormat.of().formatHex(d.digest());}
    static boolean valid(Path p,String sha,long size)throws Exception{checkLinks(p);return Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)==size&&hash(p,"SHA-1").equals(sha);}
    static void atomic(Path p,byte[] data)throws IOException{
        checkLinks(p);mkdir(p.getParent());Path temporary=Files.createTempFile(p.getParent(),p.getFileName()+".",".pending");
        try{try(FileChannel c=FileChannel.open(temporary,StandardOpenOption.WRITE)){java.nio.ByteBuffer b=java.nio.ByteBuffer.wrap(data);while(b.hasRemaining())c.write(b);c.force(true);}Files.move(temporary,p,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}finally{Files.deleteIfExists(temporary);}
    }
    static void copyAtomic(Path source,Path destination)throws IOException{
        checkLinks(source);checkLinks(destination);mkdir(destination.getParent());Path temporary=Files.createTempFile(destination.getParent(),destination.getFileName()+".",".pending");
        try{try(InputStream in=Files.newInputStream(source);OutputStream out=Files.newOutputStream(temporary)){byte[] b=new byte[65536];for(int n;(n=in.read(b))>=0;)if(n>0)out.write(b,0,n);}try(FileChannel c=FileChannel.open(temporary,StandardOpenOption.WRITE)){c.force(true);}Files.move(temporary,destination,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}finally{Files.deleteIfExists(temporary);}
    }
    byte[] fetch(String url,long limit)throws Exception{uri(url);try(InputStream in=transport.open(url);ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] b=new byte[65536];for(int n;(n=in.read(b))>=0;){if(n==0)continue;if((long)out.size()+n>limit)throw new IOException("Official metadata size limit");out.write(b,0,n);}return out.toByteArray();}}
    Path materialize(Map<String,Object> file,Path destination)throws Exception{
        String url=Json.text(file,"url",""),sha=Json.text(file,"sha1","");long size=Json.number(file,"size",-1);
        uri(url);if(!sha.matches("[0-9a-f]{40}")||size<0||size>MAX_FILE)throw new IOException("Official hash/size metadata required");
        if(valid(destination,sha,size))return destination;mkdir(destination.getParent());
        if(downloads!=null){Path verified=downloads.fetch(url,sha,size);copyAtomic(verified,destination);return destination;}
        Path part=Files.createTempFile(destination.getParent(),destination.getFileName()+".",".download");
        try{
            MessageDigest digest=MessageDigest.getInstance("SHA-1");long total=0;
            try(InputStream in=transport.open(url);OutputStream out=Files.newOutputStream(part)){
                byte[] b=new byte[65536];for(int n;(n=in.read(b))>=0;){if(n==0)continue;if(total+n>size)throw new IOException("Official download exceeds expected size");out.write(b,0,n);digest.update(b,0,n);total+=n;}
            }
            if(total!=size||!HexFormat.of().formatHex(digest.digest()).equals(sha))throw new IOException("Official download integrity mismatch");
            try(FileChannel c=FileChannel.open(part,StandardOpenOption.WRITE)){c.force(true);}
            Files.move(part,destination,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);return destination;
        }finally{Files.deleteIfExists(part);}
    }
    /** Ordered Mojang rules, evaluated as Orbis; never pretend Linux/Windows JNI is usable. */
    static boolean applicable(Map<String,Object> library)throws IOException{
        if(!library.containsKey("rules"))return true;boolean allowed=false;
        for(Object raw:Json.array(library.get("rules"))){Map<String,Object> r=Json.object(raw);if(!Set.of("action","os","features").containsAll(r.keySet()))throw new IOException("Unknown library rule constraint");String action=Json.text(r,"action","");if(!action.equals("allow")&&!action.equals("disallow"))throw new IOException("Unknown library rule action");
            if(r.containsKey("features")&&!Json.object(r.get("features")).isEmpty())throw new IOException("Unsupported legacy feature rule");
            if(r.containsKey("os")){Map<String,Object> os=Json.object(r.get("os"));String name=Json.text(os,"name","");if(!name.isEmpty()&&!name.equals("orbis"))continue;if(os.containsKey("version")||os.containsKey("arch"))throw new IOException("Unverified Orbis OS rule constraint");}
            allowed=action.equals("allow");
        }return allowed;
    }
    static List<String> arguments(String value)throws IOException{
        // 1.8.9's authoritative template is whitespace-delimited; substitution occurs after tokenization.
        if(value.indexOf('"')>=0||value.indexOf('\'')>=0||value.indexOf('\n')>=0||value.indexOf('\r')>=0)throw new IOException("Unsupported legacy argument quoting");
        List<String> out=new ArrayList<>();for(String a:value.trim().split("\\s+")){if(a.isEmpty())continue;Matcher m=Pattern.compile("\\$\\{([^}]+)}").matcher(a);while(m.find())if(!TOKENS.contains(m.group(1)))throw new IOException("Unknown legacy launch placeholder");if(a.contains("${")&&!a.matches("\\$\\{[a-z_]+}"))throw new IOException("Malformed legacy launch placeholder");out.add(a);}return out;
    }
    Map<String,Object> pinnedMetadata()throws Exception{
        Map<String,Object> manifest=Json.object(Json.parse(new String(fetch(MANIFEST,8*1024*1024),StandardCharsets.UTF_8))),entry=null;
        for(Object row:Json.array(manifest.get("versions")))if(VERSION.equals(Json.text(Json.object(row),"id",""))){entry=Json.object(row);break;}
        if(entry==null||!METADATA_SHA1.equals(Json.text(entry,"sha1","")))throw new IOException("1.8.9 official metadata differs from reviewed pin");
        byte[] data=fetch(Json.text(entry,"url",""),8*1024*1024);if(!HexFormat.of().formatHex(MessageDigest.getInstance("SHA-1").digest(data)).equals(METADATA_SHA1))throw new IOException("Official version metadata hash mismatch");
        Map<String,Object> metadata=Json.object(Json.parse(new String(data,StandardCharsets.UTF_8)));if(!VERSION.equals(Json.text(metadata,"id","")))throw new IOException("Official version identity mismatch");
        atomic(root.resolve("metadata/1.8.9.json"),data);return metadata;
    }
    public Map<String,Object> prepare(Ownership account)throws Exception{
        if(account==null||!account.verifiedJavaOwnership())throw new IOException("Verified Minecraft Java ownership required");
        return prepareReviewedContent();
    }
    // Package-private PC reference prepares public files without authenticating or starting a game.
    Map<String,Object> prepareReviewedContent()throws Exception{
        Map<String,Object> metadata=pinnedMetadata();Path shared=root.resolve("shared/1.8.9");mkdir(shared);
        List<Object> inventory=new ArrayList<>(),classpath=new ArrayList<>(),deferred=new ArrayList<>();
        Path client=materialize(Json.object(Json.object(metadata.get("downloads")).get("client")),shared.resolve("client.jar"));record(client,inventory);
        int count=0;for(Object row:Json.array(metadata.get("libraries"))){Map<String,Object> lib=Json.object(row);if(!applicable(lib))continue;
            String name=Json.text(lib,"name","");Map<String,Object> downloads=Json.object(lib.get("downloads"));
            if(lib.containsKey("natives"))deferred.add(Json.map("coordinate",name,"reason","Desktop native classifiers excluded; Orbis implementation required","selectedNative",null));
            if(!downloads.containsKey("artifact"))continue;Map<String,Object> file=Json.object(downloads.get("artifact"));
            Path destination=relative(root.resolve("shared/libraries"),Json.text(file,"path",""));materialize(file,destination);record(destination,inventory);classpath.add(root.relativize(destination).toString().replace('\\','/'));progress.update("libraries",++count,0);
        }
        classpath.add(root.relativize(client).toString().replace('\\','/'));
        Map<String,Object> indexInfo=Json.object(metadata.get("assetIndex"));String indexId=Json.text(indexInfo,"id","");if(!indexId.equals("1.8"))throw new IOException("Unreviewed asset index");
        Path assets=root.resolve("shared/assets"),index=assets.resolve("indexes/"+indexId+".json");materialize(indexInfo,index);record(index,inventory);
        Map<String,Object> assetIndex=Json.object(Json.parse(Files.readString(index,StandardCharsets.UTF_8)));
        Map<String,Object> assetSummary=prepareAssets(assetIndex,assets,inventory,indexId);
        boolean virtual=(Boolean)assetSummary.get("virtual"),mapResources=(Boolean)assetSummary.get("mapToResources");
        Map<String,Object> logging=Json.object(Json.object(metadata.get("logging")).get("client")),logFile=Json.object(logging.get("file"));
        Path log=relative(root.resolve("shared/logging"),Json.text(logFile,"id",""));materialize(logFile,log);record(log,inventory);
        String loggingArgument=Json.text(logging,"argument","");if(!loggingArgument.equals("-Dlog4j.configurationFile=${path}"))throw new IOException("Unreviewed official logging argument");
        Map<String,Object> plan=Json.map("schema",1,"version",VERSION,"mainClass",Json.text(metadata,"mainClass",""),"expectedJavaMajor",Json.number(Json.object(metadata.get("javaVersion")),"majorVersion",0),
            "runtimeCandidate","Existing Orbis Java17 C1; Java8 legacy compatibility requires validation","metadataSha1",METADATA_SHA1,"classpath",classpath,"gameArgumentsTemplate",arguments(Json.text(metadata,"minecraftArguments","")),
            "jvmArgumentsTemplate",List.of("-Dlog4j.configurationFile=${official_logging_config}"),"officialLoggingConfiguration",root.relativize(log).toString().replace('\\','/'),
            "assetsRoot","shared/assets","assetIndex",indexId,"gameAssets",virtual?"shared/assets/virtual/"+indexId:"shared/assets","virtualAssets",virtual,"mapToResources",mapResources,
            "instanceDirectoryTemplate","instances/${validated_instance_id}/game","requiredOwnership","Verified Minecraft Java entitlement and unexpired launch session","authMaterialIncluded",false,
            "desktopNativeClassifiersSelected",0,"deferredNativeDependencies",deferred,"nativeLaunchEnabled",false,"physicalPs4Verified",false,
            "blockers",List.of("Orbis LWJGL2 display/input/fixed-function OpenGL and OpenAL integration not yet verified","Legacy JNA/JInput/Twitch desktop native behavior needs explicit Orbis adaptation","Java17 compatibility and official logging mitigation must be validated before multiplayer","Forge LaunchWrapper/ASM/Java compatibility and mods require separate validation"));
        if(!"net.minecraft.client.main.Main".equals(plan.get("mainClass"))||((Number)plan.get("expectedJavaMajor")).intValue()!=8)throw new IOException("Unreviewed legacy entry point/runtime");
        atomic(shared.resolve("launch-plan.json"),Json.encode(plan).getBytes(StandardCharsets.UTF_8));
        Map<String,Object> installed=Json.map("schema",1,"version",VERSION,"files",inventory,"planSha256",hash(shared.resolve("launch-plan.json"),"SHA-256"),"assets",assetSummary.get("assets"),"uniqueAssetObjects",assetSummary.get("uniqueAssets"),"libraries",count,"nativeLaunchEnabled",false,"gameFilesPackaged",false);
        atomic(shared.resolve("installed.json"),Json.encode(installed).getBytes(StandardCharsets.UTF_8));return installed;
    }
    Map<String,Object> prepareAssets(Map<String,Object> assetIndex,Path assets,List<Object> inventory,String indexId)throws Exception{
        if(!indexId.matches("[A-Za-z0-9._-]{1,64}")||indexId.contains(".."))throw new IOException("Unsafe asset index identifier");
        Map<String,Object> objects=Json.object(assetIndex.get("objects"));boolean virtual=Json.flag(assetIndex,"virtual",false),mapResources=Json.flag(assetIndex,"map_to_resources",false);
        if(mapResources)throw new IOException("Per-instance resources mapping requires a reviewed legacy game version");
        Set<String> unique=new HashSet<>();int completed=0;
        for(Map.Entry<String,Object> row:objects.entrySet()){
            Map<String,Object> item=Json.object(row.getValue());String sha=Json.text(item,"hash","");long size=Json.number(item,"size",-1);
            Path virtualPath=relative(assets.resolve("virtual/"+indexId),row.getKey());
            if(!sha.matches("[a-f0-9]{40}")||size<0||size>MAX_FILE)throw new IOException("Invalid asset descriptor");
            String suffix=sha.substring(0,2)+"/"+sha;Path object=assets.resolve("objects/"+suffix);
            if(unique.add(sha)){materialize(Json.map("url","https://resources.download.minecraft.net/"+suffix,"sha1",sha,"size",size),object);record(object,inventory);}
            if(virtual&&!valid(virtualPath,sha,size)){copyAtomic(object,virtualPath);record(virtualPath,inventory);}
            progress.update("assets",++completed,objects.size());
        }
        return Json.map("virtual",virtual,"mapToResources",mapResources,"assets",objects.size(),"uniqueAssets",unique.size());
    }
    public static Path configuration(Path root){return root.resolve("shared/1.8.9/launch-plan.json");}
    public static Path installedReceipt(Path root){return root.resolve("shared/1.8.9/installed.json");}
    void record(Path file,List<Object> inventory)throws Exception{inventory.add(Json.map("path",root.relativize(file).toString().replace('\\','/'),"size",Files.size(file),"sha256",hash(file,"SHA-256")));}
    public void verify()throws Exception{
        Path shared=root.resolve("shared/1.8.9"),ready=shared.resolve("installed.json");checkLinks(ready);checkLinks(configuration(root));if(!Files.isRegularFile(ready,LinkOption.NOFOLLOW_LINKS)||Files.size(ready)>8*1024*1024)throw new IOException("Installed legacy receipt missing or oversized");Map<String,Object> receipt=Json.object(Json.parse(Files.readString(ready,StandardCharsets.UTF_8)));
        if(Json.number(receipt,"schema",0)!=1||!VERSION.equals(Json.text(receipt,"version","")))throw new IOException("Installed legacy receipt mismatch");
        if(!hash(shared.resolve("launch-plan.json"),"SHA-256").equals(Json.text(receipt,"planSha256","")))throw new IOException("Legacy launch descriptor changed");
        for(Object value:Json.array(receipt.get("files"))){Map<String,Object> row=Json.object(value);Path file=relative(root,Json.text(row,"path",""));if(!Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)||Files.size(file)!=Json.number(row,"size",-1)||!hash(file,"SHA-256").equals(Json.text(row,"sha256","")))throw new IOException("Legacy installed content requires repair");}
    }
    /** Four honest profile targets; data is isolated even before native compatibility is established. */
    public static List<Object> profiles(){List<Object> out=new ArrayList<>();for(String kind:List.of("vanilla","forge","optimized","forge-custom"))out.add(Json.map("target",kind,"minecraft",VERSION,"loader",kind.startsWith("forge")?"forge":"vanilla","status","experimental-not-ps4-verified","nativeLaunchEnabled",false,"optionalUserOptiFine",kind.equals("optimized"),"modsIsolated",true));return out;}
}
