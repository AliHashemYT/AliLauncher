package org.ps4java.services;

import java.io.*;
import java.net.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.*;
import javax.net.ssl.HttpsURLConnection;

/** AliLauncher — created and maintained by AliHashemYT. Native Orbis worker. One JVM per service process; never links desktop WinHTTP. */
public final class LauncherServicesWorker {
    public static final String MANIFEST="https://piston-meta.mojang.com/mc/game/version_manifest_v2.json";
    static final String MODRINTH="https://api.modrinth.com/v2";
    static final long MAX_FILE=512L*1024*1024;
    static final String AGENT="AliLauncher/2.28 (+https://www.youtube.com/@AliHashemYT)";
    static final Set<String> HOSTS=new HashSet<>(Arrays.asList("piston-meta.mojang.com","piston-data.mojang.com","launchermeta.mojang.com","launcher.mojang.com","resources.download.minecraft.net","libraries.minecraft.net","api.modrinth.com","cdn.modrinth.com","meta.fabricmc.net","maven.fabricmc.net","github.com","release-assets.githubusercontent.com","objects.githubusercontent.com"));
    private final Path root,job;
    private final Transport transport;
    private long lastProgress;
    interface Progress {void update(String phase,long current,long total)throws IOException;}
    Progress observer;

    /** Transport may be injected only by the host reference test; production uses validated HTTPS. */
    interface Transport { Reply open(String url,long offset,String etag)throws Exception; }
    static final class Reply implements AutoCloseable {
        final int status;final Map<String,List<String>>headers;final InputStream body;
        Reply(int status,Map<String,List<String>>headers,InputStream body){this.status=status;this.headers=headers;this.body=body;}
        String header(String key){for(Map.Entry<String,List<String>>e:headers.entrySet())if(e.getKey()!=null&&e.getKey().equalsIgnoreCase(key)&&!e.getValue().isEmpty())return e.getValue().get(0);return "";}
        public void close()throws IOException{body.close();}
    }
    static final class Https implements Transport {
        Https()throws Exception{TrustedHttps.configure();}
        public Reply open(String location,long offset,String etag)throws Exception{
            String url=location;
            for(int redirect=0;redirect<=5;redirect++){
                URI uri=uri(url);HttpsURLConnection c=(HttpsURLConnection)uri.toURL().openConnection();
                c.setInstanceFollowRedirects(false);c.setConnectTimeout(15000);c.setReadTimeout(20000);
                c.setRequestProperty("User-Agent",AGENT);c.setRequestProperty("Accept","application/json, application/octet-stream");c.setRequestProperty("Accept-Encoding","identity");
                if(offset>0){c.setRequestProperty("Range","bytes="+offset+"-");if(!etag.isEmpty())c.setRequestProperty("If-Range",etag);}
                // Do not replace the default trust manager or hostname verifier. Both are mandatory.
                final int status;
                try{status=c.getResponseCode();}catch(Exception failure){c.disconnect();throw new NetworkProblem(uri.getHost(),0,TrustedHttps.reason(failure));}
                if(status==301||status==302||status==303||status==307||status==308){String next=c.getHeaderField("Location");c.disconnect();if(next==null)throw new IOException("Redirect missing destination");url=uri.resolve(next).toString();continue;}
                InputStream in=status>=400?c.getErrorStream():c.getInputStream();if(in==null)in=new ByteArrayInputStream(new byte[0]);
                final HttpsURLConnection owner=c;InputStream owned=new FilterInputStream(in){public void close()throws IOException{try{super.close();}finally{owner.disconnect();}}};
                return new Reply(status,c.getHeaderFields(),owned);
            }
            throw new IOException("Too many HTTPS redirects");
        }
    }
    static final class NetworkProblem extends IOException {
        final String host,reason;final int status;
        NetworkProblem(String host,int status,String reason){super("Host "+host+"; HTTP "+status+"; "+reason);this.host=host;this.status=status;this.reason=reason;}
    }
    static final class Stopped extends IOException {final String code;Stopped(String code){super(code.equals("paused")?"Download paused; retry this job to resume":"Job cancelled; original data is unchanged");this.code=code;}}
    LauncherServicesWorker(Path root,Path job,Transport transport)throws IOException{
        this.root=root.toAbsolutePath().normalize();this.job=job.toAbsolutePath().normalize();this.transport=transport;
        requireDirectory(this.root);checked(this.root,this.job);requireDirectory(this.job);
    }
    Path rootDirectory(){return root;}
    /** JNI entry point: response is durable JSON and never contains access tokens. */
    public static int run(String root,String request,String response){
        Path r=Path.of(root).toAbsolutePath().normalize(),q=Path.of(request).toAbsolutePath().normalize(),p=Path.of(response).toAbsolutePath().normalize();
        Map<String,Object>result;int code=0;
        try{
            checked(r,q);checked(r,p);if(!q.getParent().equals(p.getParent())||!q.getParent().getParent().equals(r.resolve("jobs")))throw new IOException("Service job path");
            LauncherServicesWorker worker=new LauncherServicesWorker(r,q.getParent(),new Https());
            Map<String,Object>requestBody=Json.object(Json.parse(readText(q,65536)));if(Json.number(requestBody,"schema",0)!=1)throw new IOException("Request schema");
            Path lock=r.resolve("service.lock");
            boolean locked=false;try{
                try(FileChannel ignored=FileChannel.open(lock,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){
                    locked=true;Object value=worker.dispatch(requestBody);result=Json.map("schema",1,"ok",true,"result",value);worker.display(value);
                }
            }finally{if(locked)Files.deleteIfExists(lock);}
        }catch(Throwable failure){
            code=1;String kind=failure instanceof Stopped?((Stopped)failure).code:failure instanceof FileAlreadyExistsException?"busy":"service_error";
            // Provider response bodies and request URLs are deliberately excluded from errors.
            String message=failure instanceof IOException||failure instanceof IllegalArgumentException?failure.getMessage():failure.getClass().getSimpleName();
            if(message==null||message.length()>240)message="Service operation failed";
            result=Json.map("schema",1,"ok",false,"error",Json.map("code",kind,"message",message));
            try{atomic(p.getParent().resolve("display.ini"),"schema=1\ntitle=Operation failed\nmessage="+flat(message,240)+"\ncount=0\n");}catch(IOException displayFailure){}
        }
        try{checked(r,p);atomic(p,Json.encode(result));}catch(Throwable failure){return 2;}return code;
    }
    public static void main(String[]args){if(args.length!=3)throw new IllegalArgumentException("root request response");int c=run(args[0],args[1],args[2]);if(c!=0)System.exit(c);}
    Object dispatch(Map<String,Object>q)throws Exception{
        String action=Json.text(q,"action","");control();
        if(action.startsWith("usb."))return new UsbContent(this).handle(q,action);
        if(action.startsWith("fm."))return new FileManager(this).handle(q,action);
        if(action.startsWith("runtime."))return RuntimeCatalog.handle(this,q,action);
        if(action.startsWith("logs.sanitized"))return new CrashPreview(this).handle(q,action);
        if(action.startsWith("content.")||action.startsWith("appearance.")||action.equals("instance.trashList")||action.equals("instance.restore"))return new ContentLibrary(this).handle(q,action);
        if(action.equals("network.probe"))return NetworkDiagnostics.run(this);
        if(action.equals("catalog"))return catalog(q);
        if(action.equals("catalog.metadata"))return versionMetadata(q);
        if(action.equals("minecraft.repair")){if(!org.ps4java.auth.LauncherAccount.ready())throw new IOException("Verified Java ownership is required before official installation");return OfficialGameInstall.install(this,true);}
        if(action.equals("modrinth.search"))return search(q);
        if(action.equals("modrinth.versions"))return versions(q);
        if(action.equals("modrinth.details"))return get(MODRINTH+"/project/"+identifier(Json.text(q,"projectId","")));
        if(action.equals("mods.install"))return install(q);
        if(action.equals("mods.installRecommended")||action.equals("pack.installRecommended"))return installRecommended(q,action);
        if(action.equals("mods.update")){
            if(Json.text(q,"projectId","").startsWith("local"))throw new IOException("Local and bundled controller mods update through their source or an OrbisCraft update");
            if(!q.containsKey("versionId")){List<Object>candidates=Json.array(versions(Json.map("projectId",Json.text(q,"projectId",""),"version","1.20.1")));if(candidates.isEmpty())throw new IOException("No compatible update found");Map<String,Object>chosen=Json.object(candidates.get(0));for(Object v:candidates)if(Json.text(Json.object(v),"version_type","").equals("release")){chosen=Json.object(v);break;}q.put("versionId",Json.text(chosen,"id",""));}return install(q);
        }
        if(action.equals("mods.list"))return listMods(q);
        if(action.equals("mods.toggle")||action.equals("mods.uninstall"))return changeMod(q,action);
        if(action.equals("pack.import")||action.equals("pack.install"))return pack(q,action);
        if(action.equals("imports.list"))return imports();
        if(action.equals("instance.export")||action.equals("instance.backup"))return exportInstance(q);
        if(action.equals("instance.import"))return importInstance(q);
        throw new IOException("Unknown launcher service action");
    }
    /** Bounded, non-secret native UI projection. JSON remains the authoritative result. */
    void display(Object result)throws IOException{
        List<Object>rows=new ArrayList<>();Map<String,Object>m=result instanceof Map?Json.object(result):new LinkedHashMap<>();
        if(m.containsKey("body")&&m.containsKey("id"))rows.add(Json.map("id",Json.text(m,"id",""),"title","View compatible Fabric versions","description",Json.text(m,"description",""),"ps4Compatibility","Repository metadata; PS4 validation is separate"));
        else if(m.get("rows") instanceof List)rows=Json.array(m.get("rows"));
        else if(m.get("versions") instanceof List)rows=Json.array(m.get("versions"));
        else if(m.get("hits") instanceof List)rows=Json.array(m.get("hits"));
        else if(m.get("installed") instanceof Map){for(Map.Entry<String,Object>e:Json.object(m.get("installed")).entrySet()){Map<String,Object>v=new LinkedHashMap<>(Json.object(e.getValue()));v.put("id",e.getKey());rows.add(v);}}
        else if(result instanceof List)rows=Json.array(result);
        String message=Json.text(m,"message","");if(message.isEmpty())message=Json.flag(m,"stale",false)?"Cached catalog - network refresh failed":m.containsKey("body")?Json.text(m,"title","")+": "+Json.text(m,"description",""):Json.flag(m,"installedContent",false)?"Modpack installed into separate instance "+Json.text(m,"instanceId",""):m.containsKey("changed")?"Mod transaction committed; installed list refreshed":"Repository results - PS4 compatibility is separate";
        StringBuilder out=new StringBuilder("schema=1\ntitle=AliLauncher by AliHashemYT\nmessage="+flat(message,240)+"\ncount="+Math.min(2048,rows.size())+"\ntotal="+Json.number(m,"total",Json.number(m,"total_hits",rows.size()))+"\noffset="+Json.number(m,"offset",0)+"\n");if(m.get("counts") instanceof List){List<Object>counts=Json.array(m.get("counts"));for(int n=0;n<Math.min(7,counts.size());n++)out.append("count.").append(n).append('=').append(counts.get(n)).append('\n');}int index=0;
        if(m.get("fm") instanceof Map){Map<String,Object> fm=Json.object(m.get("fm"));for(String key:Arrays.asList("usbPath","instancePath","instanceRoot"))out.append("fm.").append(key).append('=').append(machine(Json.text(fm,key,""),400)).append('\n');for(String key:Arrays.asList("usbFreeBytes","usbTotalBytes","instanceFreeBytes","instanceTotalBytes"))out.append("fm.").append(key).append('=').append(Json.number(fm,key,-1)).append('\n');}
        for(Object r:rows){if(index>=2048)break;Map<String,Object>v=Json.object(r);String id=Json.text(v,"id",Json.text(v,"versionId",Json.text(v,"project_id","")));String title=Json.text(v,"title",Json.text(v,"name",Json.text(v,"id",Json.text(v,"version_number",""))));
            String prefix="row."+index+".";out.append(prefix).append("id=").append(machine(id,400)).append('\n');out.append(prefix).append("title=").append(flat(title,120)).append('\n');out.append(prefix).append("description=").append(flat(Json.text(v,"description",""),240)).append('\n');out.append(prefix).append("version=").append(flat(Json.text(v,"version_number",Json.text(v,"version",Json.text(v,"type",""))),96)).append('\n');out.append(prefix).append("status=").append(flat(Json.text(v,"ps4Compatibility","Experimental"),96)).append('\n');out.append(prefix).append("enabled=").append(Json.flag(v,"enabled",true)?1:0).append('\n');out.append(prefix).append("actionId=").append(machine(id,400)).append('\n');for(String key:Arrays.asList("author","filename","path"))out.append(prefix).append(key).append('=').append(key.equals("author")?flat(Json.text(v,key,""),400):machine(Json.text(v,key,""),400)).append('\n');out.append(prefix).append("icon=").append(machine(Json.text(v,"iconPath",""),400)).append('\n');out.append(prefix).append("update=").append(Json.flag(v,"updateAvailable",false)?1:0).append('\n');index++;}
        atomic(job.resolve("display.ini"),out.toString());
    }
    static String machine(String text,int max)throws IOException{if(text.getBytes(StandardCharsets.UTF_8).length>max||text.chars().anyMatch(c->c<32||c==127))throw new IOException("File or identifier cannot be safely displayed; use a shorter filename without control characters");return text;}
    static String flat(String text,int max){StringBuilder b=new StringBuilder();for(int i=0;i<text.length()&&b.length()<max;i++){char c=text.charAt(i);b.append(c>=32&&c<127&&c!='='?c:' ');}return b.toString();}
    static URI uri(String url)throws IOException{
        final URI u;try{u=URI.create(url);}catch(IllegalArgumentException e){throw new IOException("Invalid HTTPS URL");}
        if(!"https".equals(u.getScheme())||u.getUserInfo()!=null||u.getFragment()!=null||u.getPort()!=-1&&u.getPort()!=443||u.getHost()==null||!HOSTS.contains(u.getHost().toLowerCase(Locale.ROOT)))throw new IOException("Download host is not in the approved repository list");return u;
    }
    static String enc(String s){return URLEncoder.encode(s,StandardCharsets.UTF_8).replace("+","%20");}
    static String identifier(String value)throws IOException{if(!value.matches("[A-Za-z0-9_-]{1,64}"))throw new IOException("Invalid repository identifier");return value;}
    static String instanceId(String value)throws IOException{if(!value.matches("i-[a-z0-9-]{1,45}"))throw new IOException("Invalid instance identity");return value;}
    static void requireDirectory(Path p)throws IOException{if(!Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(p))throw new IOException("Expected a regular directory");}
    static Path checked(Path base,Path candidate)throws IOException{
        Path b=base.toAbsolutePath().normalize(),p=candidate.toAbsolutePath().normalize();if(!p.startsWith(b))throw new IOException("Path escapes launcher storage");
        Path walk=b.getRoot();for(Path part:p){walk=walk.resolve(part);if(Files.exists(walk,LinkOption.NOFOLLOW_LINKS)&&Files.isSymbolicLink(walk))throw new IOException("Symbolic links are not allowed");}return p;
    }
    static Path relative(Path base,String name)throws IOException{
        if(name.isEmpty()||name.length()>512||name.startsWith("/")||name.indexOf('\\')>=0||name.indexOf(':')>=0||name.indexOf('\0')>=0)throw new IOException("Unsafe relative path");
        for(String part:name.split("/",-1)){String l=part.toLowerCase(Locale.ROOT);if(part.isEmpty()||part.equals(".")||part.equals("..")||part.endsWith(".")||part.endsWith(" ")||part.chars().anyMatch(c->c<32)||l.matches("(con|prn|aux|nul|com[1-9]|lpt[1-9])(\\..*)?"))throw new IOException("Unsafe archive path");}
        return checked(base,base.resolve(name));
    }
    static String readText(Path p,int max)throws IOException{
        if(!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(p)||Files.size(p)>max)throw new IOException("Invalid or oversized metadata file");return Files.readString(p,StandardCharsets.UTF_8);
    }
    static void atomic(Path p,String text)throws IOException{
        Path t=p.resolveSibling(p.getFileName()+".pending");if(Files.exists(t,LinkOption.NOFOLLOW_LINKS))throw new IOException("Incomplete metadata write requires recovery");
        byte[]data=text.getBytes(StandardCharsets.UTF_8);try(FileChannel c=FileChannel.open(t,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){java.nio.ByteBuffer b=java.nio.ByteBuffer.wrap(data);while(b.hasRemaining())c.write(b);c.force(true);}
        try{Files.move(t,p,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}catch(AtomicMoveNotSupportedException e){Files.move(t,p,StandardCopyOption.REPLACE_EXISTING);}
    }
    void mkdir(Path p)throws IOException{checked(root,p);Files.createDirectories(p);requireDirectory(p);}
    void control()throws IOException{
        if(Files.exists(job.resolve("cancel.flag"),LinkOption.NOFOLLOW_LINKS))throw new Stopped("cancelled");if(Files.exists(job.resolve("pause.flag"),LinkOption.NOFOLLOW_LINKS))throw new Stopped("paused");
    }
    void progress(String phase,long current,long total,String message)throws IOException{
        control();long now=System.nanoTime();if(now-lastProgress<500_000_000L)return;lastProgress=now;if(observer!=null)observer.update(phase,current,total);
        atomic(job.resolve("progress.json"),Json.encode(Json.map("schema",1,"phase",phase,"current",current,"total",total,"message",message,"updatedEpochMs",System.currentTimeMillis())));
    }
    Object get(String url)throws Exception{
        uri(url);for(int attempt=0;attempt<3;attempt++)try(Reply response=transport.open(url,0,"")){
            if(response.status==429&&attempt<2){rateWait(response);continue;}
            if(response.status!=200)throw new NetworkProblem(URI.create(url).getHost(),response.status,"repository_request_rejected");ByteArrayOutputStream b=new ByteArrayOutputStream();copy(response.body,b,8*1024*1024);return Json.parse(b.toString(StandardCharsets.UTF_8));}
        throw new NetworkProblem(URI.create(url).getHost(),429,"repository_rate_limit");
    }
    void rateWait(Reply response)throws Exception{
        long seconds=5;try{seconds=Long.parseLong(response.header("Retry-After"));}catch(NumberFormatException absent){}
        if(seconds<1||seconds>60)throw new IOException("Repository rate limit; retry after the server's requested delay");
        long deadline=System.nanoTime()+seconds*1000000000L;while(System.nanoTime()<deadline){control();Thread.sleep(100);}
    }
    long copy(InputStream in,OutputStream out,long max)throws IOException{
        byte[]buffer=new byte[65536];long count=0;for(int n;(n=in.read(buffer))!=-1;){control();if(n==0)continue;if(count+n>max)throw new IOException("Download exceeds size limit");out.write(buffer,0,n);count+=n;}return count;
    }
    String metadataIcon(String url)throws Exception{
        uri(url);Path dir=root.resolve("cache/artwork");mkdir(dir);Path target=dir.resolve(ContentLibrary.digest(url)+".png");if(Files.isRegularFile(target,LinkOption.NOFOLLOW_LINKS))return target.toString();
        try(Reply reply=transport.open(url,0,"")){if(reply.status!=200)throw new NetworkProblem(java.net.URI.create(url).getHost(),reply.status,"artwork_unavailable");byte[] data=ContentLibrary.limited(reply.body,2*1024*1024);Path stage=target.resolveSibling(target.getFileName()+".pending");Files.write(stage,data,StandardOpenOption.CREATE_NEW,LinkOption.NOFOLLOW_LINKS);try{moveNew(stage,target);}finally{Files.deleteIfExists(stage);}}return target.toString();
    }
    Object catalog(Map<String,Object>q)throws Exception{
        mkdir(root.resolve("catalog"));Path cache=root.resolve("catalog/mojang-manifest-v2.json");Object raw;boolean stale=false;
        try{raw=get(MANIFEST);Map<String,Object>m=Json.object(raw);Json.array(m.get("versions"));atomic(cache,Json.encode(m));}
        catch(Exception e){if(!Files.isRegularFile(cache,LinkOption.NOFOLLOW_LINKS)||Json.flag(q,"requireRefresh",false))throw e;raw=Json.parse(readText(cache,8*1024*1024));stale=true;}
        String query=Json.text(q,"query","").toLowerCase(Locale.ROOT),filter=Json.text(q,"type","all"),sort=Json.text(q,"sort","newest");if(filter.isEmpty())filter="all";List<Object>all=Json.array(Json.object(raw).get("versions")),found=new ArrayList<>();
        for(Object value:all){Map<String,Object>v=Json.object(value);String id=Json.text(v,"id",""),type=Json.text(v,"type","");if(!id.toLowerCase(Locale.ROOT).contains(query)||!filter.equals("all")&&!type.equals(filter))continue;String state=(id.equals("1.20.1")||id.equals("1.8.9"))?"Verified playable on PS4":"Unsupported native runtime";
            found.add(Json.map("id",id,"type",type,"releaseTime",Json.text(v,"releaseTime",""),"metadataUrl",Json.text(v,"url",""),"sha1",Json.text(v,"sha1",""),"ps4Compatibility",state,"canLaunch",id.equals("1.20.1")||id.equals("1.8.9"),"loaders",id.equals("1.20.1")?Arrays.asList("vanilla","fabric-experimental"):Collections.emptyList()));}
        if(sort.equals("oldest"))Collections.reverse(found);else if(sort.equals("name"))found.sort((a,b)->{try{return Json.text(Json.object(a),"id","").compareToIgnoreCase(Json.text(Json.object(b),"id",""));}catch(IOException e){throw new IllegalArgumentException(e);}});else if(!sort.equals("newest"))throw new IOException("Unknown catalog sort");
        long offset=Math.max(0,Math.min(100000,Json.number(q,"offset",0))),limit=Math.max(1,Math.min(2048,Json.number(q,"limit",2048)));int start=(int)Math.min(offset,found.size()),end=(int)Math.min(offset+limit,found.size());
        return Json.map("source",MANIFEST,"stale",stale,"catalogTotal",all.size(),"total",found.size(),"offset",start,"versions",new ArrayList<>(found.subList(start,end)),"latest",Json.object(raw).get("latest"),"runtimeSupport","Native 1.20.1 and 1.8.9 profiles are verified; other catalog entries require separate native validation.");
    }
    Object versionMetadata(Map<String,Object>q)throws Exception{
        String id=Json.text(q,"version","");if(id.length()>64)throw new IOException("Version identifier too long");Map<String,Object>manifest=Json.object(get(MANIFEST));Map<String,Object>entry=null;
        for(Object v:Json.array(manifest.get("versions")))if(Json.text(Json.object(v),"id","").equals(id)){entry=Json.object(v);break;}if(entry==null)throw new IOException("Official version not found");
        String url=Json.text(entry,"url",""),sha=Json.text(entry,"sha1","");Path metadata=download(url,sha,"SHA-1",-1);Map<String,Object>m=Json.object(Json.parse(readText(metadata,8*1024*1024)));
        if(!id.equals(Json.text(m,"id","")))throw new IOException("Version metadata identity mismatch");return Json.map("version",id,"metadata",m,"verifiedSha1",sha,"ps4Playable",id.equals("1.20.1"));
    }
    Object search(Map<String,Object>q)throws Exception{
        String type=Json.text(q,"type","mod"),version=Json.text(q,"version","1.20.1"),query=Json.text(q,"query","");if(!type.equals("mod")&&!type.equals("modpack"))throw new IOException("Unsupported project type");if(query.length()>160||version.length()>64)throw new IOException("Search text too long");
        List<Object>facets=new ArrayList<>();facets.add(Arrays.asList("project_type:"+type));facets.add(Arrays.asList("versions:"+version));facets.add(Arrays.asList("categories:fabric"));String category=Json.text(q,"category","");if(!category.isEmpty()){identifier(category);facets.add(Arrays.asList("categories:"+category));}
        String sort=Json.text(q,"sort","relevance");if(!Arrays.asList("relevance","downloads","follows","newest","updated").contains(sort))throw new IOException("Unsupported search sort");
        long offset=Math.max(0,Math.min(100000,Json.number(q,"offset",0))),limit=Math.max(1,Math.min(50,Json.number(q,"limit",20)));Map<String,Object>data=Json.object(get(MODRINTH+"/search?query="+enc(query)+"&facets="+enc(Json.encode(facets))+"&index="+sort+"&offset="+offset+"&limit="+limit));
        for(Object v:Json.array(data.get("hits"))){Map<String,Object>hit=Json.object(v);hit.put("repositoryCompatible",true);hit.put("ps4Compatibility",version.equals("1.20.1")?"Experimental":"Unsupported");hit.put("physicallyVerified",false);String icon=Json.text(hit,"icon_url","");if(!icon.isEmpty())try{hit.put("iconPath",metadataIcon(icon));}catch(Exception unavailable){hit.put("iconUnavailable",true);}}return data;
    }
    Object installRecommended(Map<String,Object>q,String action)throws Exception {
        String project=identifier(Json.text(q,"projectId","")),mc="1.20.1";
        if(action.equals("mods.installRecommended")){
            Path selected=instance(q);Properties p=properties(selected.resolve("instance.ini"));
            if(!"fabric".equals(p.getProperty("loader")))throw new IOException("Select a Fabric instance before installing mods");
            mc=p.getProperty("minecraft","");
        }
        if(!mc.equals("1.20.1"))throw new IOException("Native installation is currently restricted to 1.20.1");
        List<Object> candidates=Json.array(versions(Json.map("projectId",project,"version",mc)));
        Map<String,Object> chosen=null;
        for(Object item:candidates){Map<String,Object>v=Json.object(item);compatible(v,mc);
            if(!project.equals(Json.text(v,"project_id","")))throw new IOException("Repository project identity mismatch");
            if(chosen==null)chosen=v;if(Json.text(v,"version_type","").equals("release")){chosen=v;break;}
        }
        if(chosen==null)throw new IOException("No Fabric release is available for this Minecraft version");
        Map<String,Object>request=new LinkedHashMap<>(q);request.put("versionId",identifier(Json.text(chosen,"id","")));
        return action.equals("mods.installRecommended")?install(request):pack(request,"pack.install");
    }
    Object versions(Map<String,Object>q)throws Exception{
        String project=identifier(Json.text(q,"projectId","")),version=Json.text(q,"version","1.20.1");if(version.length()>64)throw new IOException("Version identifier too long");return get(MODRINTH+"/project/"+project+"/version?loaders="+enc("[\"fabric\"]")+"&game_versions="+enc(Json.encode(Arrays.asList(version))));
    }
    static String hash(Path path,String algorithm)throws Exception{
        MessageDigest d=MessageDigest.getInstance(algorithm);byte[]buffer=new byte[65536];try(InputStream in=Files.newInputStream(path,LinkOption.NOFOLLOW_LINKS)){for(int n;(n=in.read(buffer))!=-1;)if(n>0)d.update(buffer,0,n);}StringBuilder out=new StringBuilder();for(byte v:d.digest())out.append(String.format(Locale.ROOT,"%02x",v&255));return out.toString();
    }
    Path download(String url,String expected,String algorithm,long size)throws Exception{
        uri(url);int chars=algorithm.equals("SHA-512")?128:algorithm.equals("SHA-1")?40:64;if(!expected.matches("[a-fA-F0-9]{"+chars+"}")||size>MAX_FILE||size< -1)throw new IOException("Invalid download integrity metadata");expected=expected.toLowerCase(Locale.ROOT);
        Path cache=root.resolve("cache/objects");mkdir(cache);Path target=cache.resolve(algorithm.replace("-","").toLowerCase(Locale.ROOT)+"-"+expected);
        if(Files.exists(target,LinkOption.NOFOLLOW_LINKS)){checked(root,target);if(!Files.isRegularFile(target,LinkOption.NOFOLLOW_LINKS))throw new IOException("Unsafe cached object");if((size<0||Files.size(target)==size)&&hash(target,algorithm).equals(expected))return target;Files.delete(target);}
        Path part=target.resolveSibling(target.getFileName()+".part"),meta=part.resolveSibling(part.getFileName()+".json");checked(root,part);String etag="";long offset=0;
        if(Files.isRegularFile(part,LinkOption.NOFOLLOW_LINKS)&&Files.isRegularFile(meta,LinkOption.NOFOLLOW_LINKS)){Map<String,Object>m=Json.object(Json.parse(readText(meta,8192)));if(url.equals(Json.text(m,"url",""))){offset=Files.size(part);etag=Json.text(m,"etag","");}else throw new IOException("Partial download source mismatch");}
        if(offset>MAX_FILE||size>=0&&offset>size)throw new IOException("Invalid partial download size");
        // A process can stop after the last byte but before its final commit.
        // Commit a fully verified partial locally instead of requesting bytes=size-
        // forever and failing with HTTP 416 on every subsequent retry.
        if(size>=0&&offset==size&&Files.isRegularFile(part,LinkOption.NOFOLLOW_LINKS)){
            if(hash(part,algorithm).equals(expected)){
                try(FileChannel c=FileChannel.open(part,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){c.force(true);}
                moveNew(part,target);Files.deleteIfExists(meta);return target;
            }
            Files.delete(part);Files.deleteIfExists(meta);offset=0;etag="";
        }
        try(Reply r=transport.open(url,offset,etag)){
            if(r.status!=200&&r.status!=206)throw new IOException("Download failed (HTTP "+r.status+")");
            if(r.status==206){String range=r.header("Content-Range");if(offset==0||!range.startsWith("bytes "+offset+"-"))throw new IOException("Invalid resumed Content-Range");}else offset=0;
            String encoding=r.header("Content-Encoding");if(!encoding.isEmpty()&&!encoding.equalsIgnoreCase("identity"))throw new IOException("Unexpected content encoding");
            atomic(meta,Json.encode(Json.map("url",url,"etag",r.header("ETag"),"hash",expected,"size",size)));
            OpenOption[]opts=offset>0?new OpenOption[]{StandardOpenOption.WRITE,StandardOpenOption.APPEND,LinkOption.NOFOLLOW_LINKS}:new OpenOption[]{StandardOpenOption.CREATE,StandardOpenOption.WRITE,StandardOpenOption.TRUNCATE_EXISTING,LinkOption.NOFOLLOW_LINKS};
            try(OutputStream out=Files.newOutputStream(part,opts)){byte[]buffer=new byte[65536];long count=offset;for(int n;(n=r.body.read(buffer))!=-1;){control();if(n==0)continue;if(count+n>MAX_FILE||size>=0&&count+n>size)throw new IOException("Download size mismatch");out.write(buffer,0,n);count+=n;progress("download",count,size,"Downloading verified repository file");}}
        }
        if(size>=0&&Files.size(part)!=size)throw new IOException("Incomplete download retained for retry");if(!hash(part,algorithm).equals(expected)){Files.delete(part);Files.deleteIfExists(meta);throw new IOException("Download hash mismatch; rejected");}
        try(FileChannel c=FileChannel.open(part,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){c.force(true);}moveNew(part,target);Files.deleteIfExists(meta);return target;
    }
    static void moveNew(Path from,Path to)throws IOException{if(Files.exists(to,LinkOption.NOFOLLOW_LINKS))throw new IOException("Destination already exists");try{Files.move(from,to,StandardCopyOption.ATOMIC_MOVE);}catch(AtomicMoveNotSupportedException e){Files.move(from,to);}}
    Path instance(Map<String,Object>q)throws IOException{
        if(Files.exists(root.resolve("active.lock"),LinkOption.NOFOLLOW_LINKS))throw new IOException("Close the game before changing instance content");String id=instanceId(Json.text(q,"instanceId",""));Path p=checked(root,root.resolve("instances").resolve(id));requireDirectory(p);requireDirectory(p.resolve("game"));return p;
    }
    static Properties properties(Path p)throws IOException{Properties result=new Properties();String text=readText(p,8192);for(String line:text.split("\\r?\\n")){if(line.isEmpty())continue;int eq=line.indexOf('=');if(eq<1||result.containsKey(line.substring(0,eq)))throw new IOException("Invalid instance metadata");result.setProperty(line.substring(0,eq),line.substring(eq+1));}return result;}
    Map<String,Object> installed(Path instance)throws IOException{
        Path p=instance.resolve("game/mods/.orbiscraft-installed.json");if(!Files.exists(p,LinkOption.NOFOLLOW_LINKS))return new LinkedHashMap<>();return Json.object(Json.parse(readText(p,2*1024*1024)));
    }
    Map<String,Object> observedMods(Path p)throws Exception{
        Map<String,Object>records=installed(p);Set<String>managed=new HashSet<>();for(Object v:records.values()){Map<String,Object>m=Json.object(v);managed.add(Json.text(m,"filename","")+(Json.flag(m,"enabled",true)?"":".disabled"));}
        try(DirectoryStream<Path>files=Files.newDirectoryStream(p.resolve("game/mods"))){int count=0;for(Path file:files){String name=file.getFileName().toString();if(!name.endsWith(".jar")&&!name.endsWith(".jar.disabled")||managed.contains(name))continue;if(++count>512)throw new IOException("Too many unmanaged mods to inspect");checked(root,file);if(!Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(file))throw new IOException("Linked or special mod file rejected");boolean enabled=name.endsWith(".jar");Map<String,Object>audit=inspectMod(file);String sha=hash(file,"SHA-512");records.put("local-"+sha.substring(0,24),Json.map("versionId","","version",Json.text(audit,"modVersion",""),"name",Json.text(audit,"modId",name),"filename",enabled?name:name.substring(0,name.length()-9),"sha512",sha,"dependencies",Collections.emptyList(),"enabled",enabled,"repositoryCompatible",false,"ps4Compatibility",Json.flag(audit,"hasDesktopNativePayload",false)?"Unsupported":"Experimental","physicallyVerified",false,"localFile",true,"audit",audit));}}
        return records;
    }
    Object listMods(Map<String,Object>q)throws Exception{Path p=instance(q);return Json.map("instanceId",p.getFileName().toString(),"installed",observedMods(p));}
    static boolean has(List<Object>a,String s){return a.contains(s);}
    static void compatible(Map<String,Object>v,String mc)throws IOException{if(!has(Json.array(v.get("game_versions")),mc)||!has(Json.array(v.get("loaders")),"fabric"))throw new IOException("Mod release is not compatible with the selected Minecraft/Fabric version");}
    void resolve(String versionId,String mc,Map<String,Map<String,Object>>graph,Set<String>visiting)throws Exception{
        identifier(versionId);if(visiting.contains(versionId))return;if(visiting.size()>128)throw new IOException("Dependency graph too large");visiting.add(versionId);Map<String,Object>v=Json.object(get(MODRINTH+"/version/"+versionId));compatible(v,mc);String project=identifier(Json.text(v,"project_id",""));Map<String,Object>old=graph.get(project);if(old!=null&&!versionId.equals(Json.text(old,"id","")))throw new IOException("Conflicting required versions of one mod");graph.put(project,v);
        for(Object dep:Json.array(v.get("dependencies"))){Map<String,Object>d=Json.object(dep);if(!Json.text(d,"dependency_type","").equals("required"))continue;String selected=Json.text(d,"version_id","");if(selected.isEmpty()){String id=identifier(Json.text(d,"project_id",""));List<Object>candidates=Json.array(versions(Json.map("projectId",id,"version",mc)));if(candidates.isEmpty())throw new IOException("No compatible required dependency");Map<String,Object>best=null;for(Object c:candidates){Map<String,Object>m=Json.object(c);if(best==null||Json.text(m,"version_type","").equals("release")){best=m;if(Json.text(m,"version_type","").equals("release"))break;}}selected=Json.text(best,"id","");}resolve(selected,mc,graph,visiting);}
    }
    static Map<String,Object>primary(Map<String,Object>v)throws IOException{
        List<Object>files=Json.array(v.get("files"));Map<String,Object>chosen=null;for(Object file:files){Map<String,Object>f=Json.object(file);if(chosen==null||Json.flag(f,"primary",false))chosen=f;if(Json.flag(f,"primary",false))break;}if(chosen==null)throw new IOException("Repository version contains no files");String name=Json.text(chosen,"filename","");if(!name.toLowerCase(Locale.ROOT).endsWith(".jar")||name.indexOf('/')>=0||name.indexOf('\\')>=0)throw new IOException("Mod download must be a JAR filename");relative(Path.of("."),name);return chosen;
    }
    static void validateGraph(Map<String,Object>result)throws IOException{
        for(Object value:result.values()){Map<String,Object>v=Json.object(value);if(!Json.flag(v,"enabled",true))continue;Object deps=v.get("dependencies");if(deps==null)continue;for(Object dependency:Json.array(deps)){Map<String,Object>d=Json.object(dependency);String type=Json.text(d,"dependency_type","");if(!type.equals("required")&&!type.equals("incompatible"))continue;String project=Json.text(d,"project_id",""),version=Json.text(d,"version_id","");boolean present=false;
                for(Map.Entry<String,Object>other:result.entrySet()){Map<String,Object>m=Json.object(other.getValue());if(!Json.flag(m,"enabled",true))continue;if(!version.isEmpty()?version.equals(Json.text(m,"versionId","")):project.equals(other.getKey())){present=true;break;}}
                if(type.equals("required")&&!present)throw new IOException("This change would disable or remove a required mod dependency");if(type.equals("incompatible")&&present)throw new IOException("Installed mods declare an incompatible dependency");}}
    }
    static void streamCopy(Path source,Path target)throws IOException{
        // Orbis does not implement the desktop kernel fast-copy primitive used by Files.copy.
        // Preserve no-follow checks and exclusive creation while using ordinary read/write.
        if(Files.isSymbolicLink(source)||!Files.isRegularFile(source,LinkOption.NOFOLLOW_LINKS))throw new IOException("Unsafe transaction source");
        try(InputStream in=Files.newInputStream(source,LinkOption.NOFOLLOW_LINKS);FileChannel out=FileChannel.open(target,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){
            byte[] block=new byte[65536];for(int n;(n=in.read(block))!=-1;){java.nio.ByteBuffer data=java.nio.ByteBuffer.wrap(block,0,n);while(data.hasRemaining())out.write(data);}out.force(true);
        }
        if(Files.size(source)!=Files.size(target))throw new IOException("Transaction copy size changed");
    }
    static void copyTree(Path from,Path to)throws IOException{
        requireDirectory(from);if(Files.exists(to,LinkOption.NOFOLLOW_LINKS))throw new IOException("Transaction stage exists");Files.createDirectory(to);try(java.util.stream.Stream<Path>walk=Files.walk(from)){Iterator<Path>it=walk.iterator();long total=0;int count=0;while(it.hasNext()){Path p=it.next();if(p.equals(from))continue;Path dest=checked(to,to.resolve(from.relativize(p)));if(Files.isSymbolicLink(p))throw new IOException("Links rejected in instance content");if(++count>30000)throw new IOException("Instance file count limit");if(Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS))Files.createDirectory(dest);else if(Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)){total+=Files.size(p);if(total>4L*1024*1024*1024)throw new IOException("Mod directory size limit");streamCopy(p,dest);}else throw new IOException("Special file rejected");}}
    }
    static void removeTree(Path p)throws IOException{
        if(!Files.exists(p,LinkOption.NOFOLLOW_LINKS))return;if(Files.isSymbolicLink(p))throw new IOException("Refusing to remove a linked transaction");try(java.util.stream.Stream<Path>s=Files.walk(p)){List<Path>all=new ArrayList<>();s.forEach(all::add);Collections.reverse(all);for(Path v:all){if(Files.isSymbolicLink(v))throw new IOException("Refusing linked transaction content");Files.delete(v);}}
    }
    final class ModsTransaction implements AutoCloseable{
        final Path instance,live,stage,previous,journal;boolean committed;
        ModsTransaction(Path instance)throws IOException{
            this.instance=instance;live=instance.resolve("game/mods");stage=instance.resolve("game/mods.staging");previous=instance.resolve("game/mods.previous");journal=instance.resolve("mods-transaction.json");checked(root,live);checked(root,stage);checked(root,previous);recover();
            if(Files.exists(previous,LinkOption.NOFOLLOW_LINKS))removeTree(previous);if(Files.exists(stage,LinkOption.NOFOLLOW_LINKS))removeTree(stage);if(!Files.exists(live,LinkOption.NOFOLLOW_LINKS))Files.createDirectory(live);copyTree(live,stage);atomic(journal,Json.encode(Json.map("schema",1,"phase","staged")));
        }
        void recover()throws IOException{
            if(!Files.exists(journal,LinkOption.NOFOLLOW_LINKS))return;
            Map<String,Object>m=Json.object(Json.parse(readText(journal,8192)));String phase=Json.text(m,"phase","");
            if(!Files.exists(live,LinkOption.NOFOLLOW_LINKS)&&Files.isDirectory(previous,LinkOption.NOFOLLOW_LINKS))moveNew(previous,live);
            if(!Files.isDirectory(live,LinkOption.NOFOLLOW_LINKS))throw new IOException("Mod transaction recovery needs attention");
            if(!phase.equals("staged")&&!phase.equals("committing")&&!phase.equals("committed"))throw new IOException("Unknown mod transaction state");
            Files.delete(journal);
        }
        void commit()throws IOException{
            control();atomic(journal,Json.encode(Json.map("schema",1,"phase","committing")));moveNew(live,previous);
            try{moveNew(stage,live);}catch(IOException e){if(!Files.exists(live,LinkOption.NOFOLLOW_LINKS))moveNew(previous,live);throw e;}
            atomic(journal,Json.encode(Json.map("schema",1,"phase","committed")));committed=true;Files.delete(journal);
        }
        public void close()throws IOException{if(!committed&&Files.exists(stage,LinkOption.NOFOLLOW_LINKS))removeTree(stage);if(!committed&&Files.exists(journal,LinkOption.NOFOLLOW_LINKS)&&Files.isDirectory(live,LinkOption.NOFOLLOW_LINKS))Files.delete(journal);}
    }
    Object install(Map<String,Object>q)throws Exception{
        Path instance=instance(q);Properties p=properties(instance.resolve("instance.ini"));if(!"fabric".equals(p.getProperty("loader")))throw new IOException("Select a real Fabric instance before installing Fabric mods");String mc=p.getProperty("minecraft","");if(!mc.equals("1.20.1"))throw new IOException("Native Fabric installation is currently restricted to 1.20.1");
        Map<String,Map<String,Object>>graph=new LinkedHashMap<>();resolve(Json.text(q,"versionId",""),mc,graph,new HashSet<>());Map<String,Object>records=observedMods(instance);int done=0;
        try(ModsTransaction tx=new ModsTransaction(instance)){
            for(Map.Entry<String,Map<String,Object>>e:graph.entrySet()){
                control();Map<String,Object>v=e.getValue(),file=primary(v);String filename=Json.text(file,"filename",""),digest=Json.text(Json.object(file.get("hashes")),"sha512","");Path object=download(Json.text(file,"url",""),digest,"SHA-512",Json.number(file,"size",-1));
                Map<String,Object>audit=inspectMod(object);boolean unsupported=Json.flag(audit,"hasDesktopNativePayload",false);boolean enabled=!unsupported;
                String destination=filename+(enabled?"":".disabled");
                // Adopt an identical bundled/local upstream JAR instead of installing
                // a duplicate mod ID. A different local version requires an explicit
                // disable/uninstall through Installed Mods; never replace it silently.
                List<String>adopt=new ArrayList<>();
                for(Map.Entry<String,Object>other:records.entrySet())if(!other.getKey().equals(e.getKey())){
                    Map<String,Object>old=Json.object(other.getValue());String oldName=Json.text(old,"filename","");
                    Object oldAudit=old.get("audit");if(!(oldAudit instanceof Map)){Path oldFile=relative(tx.stage,oldName+(Json.flag(old,"enabled",true)?"":".disabled"));oldAudit=inspectMod(oldFile);old.put("audit",oldAudit);}
                    boolean sameName=oldName.equals(filename),sameId=Json.text(Json.object(oldAudit),"modId","").equals(Json.text(audit,"modId",""));
                    if(sameName||sameId&&Json.flag(old,"enabled",true)){
                        if(sameName&&Json.flag(old,"enabled",true)==enabled&&digest.equals(Json.text(old,"sha512",""))&&Json.flag(old,"localFile",false))adopt.add(other.getKey());
                        else throw new IOException("Another installed version of "+Json.text(audit,"modId",filename)+" exists. Disable or uninstall it in Installed Mods first.");
                    }
                }
                for(String key:adopt)records.remove(key);
                if(records.containsKey(e.getKey())){Map<String,Object>old=Json.object(records.get(e.getKey()));String oldName=Json.text(old,"filename","")+(Json.flag(old,"enabled",true)?"":".disabled");Files.deleteIfExists(relative(tx.stage,oldName));}
                Path target=relative(tx.stage,destination);if(Files.exists(target,LinkOption.NOFOLLOW_LINKS)){if(adopt.isEmpty()||!hash(target,"SHA-512").equals(digest))throw new IOException("Unmanaged mod filename collision; original preserved");}else streamCopy(object,target);
                records.put(e.getKey(),Json.map("versionId",Json.text(v,"id",""),"version",Json.text(v,"version_number",""),"name",Json.text(v,"name",filename),"filename",filename,"sha512",digest,"dependencies",v.get("dependencies"),"enabled",enabled,"repositoryCompatible",true,"ps4Compatibility",unsupported?"Unsupported":"Experimental","physicallyVerified",false,"audit",audit));progress("install-mods",++done,graph.size(),"Staging mods and required dependencies");
            }
            validateGraph(records);atomic(tx.stage.resolve(".orbiscraft-installed.json"),Json.encode(records));tx.commit();
        }
        return Json.map("instanceId",instance.getFileName().toString(),"installed",records,"changed",done,"ps4Verified",false);
    }
    Object changeMod(Map<String,Object>q,String action)throws Exception{
        Path p=instance(q);String project=Json.text(q,"projectId","");if(!project.matches("local:[a-z0-9_-]{1,64}"))identifier(project);Map<String,Object>records=observedMods(p);if(!records.containsKey(project))throw new IOException("Mod is not managed by this instance");Map<String,Object>v=Json.object(records.get(project));
        try(ModsTransaction tx=new ModsTransaction(p)){
            String filename=Json.text(v,"filename","");boolean before=Json.flag(v,"enabled",true);Path old=relative(tx.stage,filename+(before?"":".disabled"));if(!Files.isRegularFile(old,LinkOption.NOFOLLOW_LINKS))throw new IOException("Managed mod file is missing");
            if(action.equals("mods.uninstall")){Files.delete(old);records.remove(project);}else{boolean enabled=Json.flag(q,"enabled",!before);if(enabled&&Json.text(v,"ps4Compatibility","").equals("Unsupported"))throw new IOException("This mod contains an unsupported desktop native payload");if(enabled!=before)moveNew(old,relative(tx.stage,filename+(enabled?"":".disabled")));v.put("enabled",enabled);}
            validateGraph(records);atomic(tx.stage.resolve(".orbiscraft-installed.json"),Json.encode(records));tx.commit();
        }return Json.map("instanceId",p.getFileName().toString(),"installed",records);
    }
    static Map<String,Object>inspectMod(Path path)throws Exception{
        List<ZipEntry>entries=validatedZip(path,20000,1024L*1024*1024);boolean nativeFile=false;List<String>nativeNames=new ArrayList<>();Map<String,Object>metadata=null;
        try(ZipFile zip=new ZipFile(path.toFile())){for(ZipEntry e:entries){String n=e.getName().toLowerCase(Locale.ROOT);if(n.endsWith(".dll")||n.endsWith(".so")||n.endsWith(".dylib")||n.endsWith(".prx")||n.endsWith(".sprx")){nativeFile=true;if(nativeNames.size()<12)nativeNames.add(e.getName());}if(e.getName().equals("fabric.mod.json")){if(e.getSize()>1024*1024)throw new IOException("Fabric metadata too large");try(InputStream in=zip.getInputStream(zip.getEntry(e.getName()))){metadata=Json.object(Json.parse(new String(in.readNBytes(1024*1024+1),StandardCharsets.UTF_8)));}}}}
        if(metadata==null){
            try(ZipFile zip=new ZipFile(path.toFile())){ZipEntry e=zip.getEntry("mcmod.info");if(e==null||e.getSize()>1024*1024)throw new IOException("Mod has neither Fabric nor legacy Forge metadata");try(InputStream in=zip.getInputStream(e)){Object value=Json.parse(new String(ContentLibrary.limited(in,1024*1024),StandardCharsets.UTF_8));if(value instanceof List){List<Object> mods=Json.array(value);if(mods.isEmpty())throw new IOException("Empty Forge metadata");metadata=Json.object(mods.get(0));}else metadata=Json.object(value);}}
            String id=Json.text(metadata,"modid","");if(!id.matches("[A-Za-z][A-Za-z0-9_-]{1,63}"))throw new IOException("Invalid Forge mod identity");
            return Json.map("modId",id,"modVersion",Json.text(metadata,"version",""),"loader","forge","minecraft",Json.text(metadata,"mcversion",""),"hasDesktopNativePayload",nativeFile,"nativePayloads",nativeNames,"dynamicNativeDownloadsNotProvenSafe",true,"ps4RuntimeTested",false);
        }
        String id=Json.text(metadata,"id","");if(!id.matches("[a-z][a-z0-9_-]{1,63}"))throw new IOException("Invalid Fabric mod identity");
        return Json.map("modId",id,"modVersion",Json.text(metadata,"version",""),"loader","fabric","minecraft",metadata.get("depends") instanceof Map&&Json.object(metadata.get("depends")).get("minecraft") instanceof String?Json.text(Json.object(metadata.get("depends")),"minecraft",""):"","hasDesktopNativePayload",nativeFile,"nativePayloads",nativeNames,"dynamicNativeDownloadsNotProvenSafe",true,"ps4RuntimeTested",false,"environment",Json.text(metadata,"environment","*"));
    }
    /** Validate central directory attributes before ZipFile extraction; reject links and bombs. */
    static List<ZipEntry>validatedZip(Path file,int maxEntries,long maxExpanded)throws IOException{
        if(!Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(file)||Files.size(file)>MAX_FILE)throw new IOException("Invalid archive file");
        try(RandomAccessFile raw=new RandomAccessFile(file.toFile(),"r")){
            long length=raw.length();int tail=(int)Math.min(length,65557);byte[]end=new byte[tail];raw.seek(length-tail);raw.readFully(end);int eocd=-1;
            for(int i=end.length-22;i>=0;i--)if(u32(end,i)==0x06054b50L&&i+22+u16(end,i+20)==end.length){eocd=i;break;}if(eocd<0)throw new IOException("ZIP end record missing");
            int count=u16(end,eocd+10);long bytes=u32(end,eocd+12),offset=u32(end,eocd+16);if(u16(end,eocd+4)!=0||u16(end,eocd+6)!=0||u16(end,eocd+8)!=count||count==65535||count>maxEntries||offset+bytes>length-tail+eocd)throw new IOException("Unsupported split/ZIP64 archive");
            raw.seek(offset);for(int n=0;n<count;n++){byte[]h=new byte[46];raw.readFully(h);if(u32(h,0)!=0x02014b50L||(u16(h,8)&1)!=0)throw new IOException("Encrypted or malformed ZIP rejected");int made=u16(h,4)>>8,mode=(int)(u32(h,38)>>16)&0xf000;if(made==3&&mode!=0&&mode!=0x8000&&mode!=0x4000)throw new IOException("ZIP symbolic or special file rejected");if((u32(h,38)&0x400)!=0)throw new IOException("ZIP reparse point rejected");raw.skipBytes(u16(h,28)+u16(h,30)+u16(h,32));}
        }
        List<ZipEntry>result=new ArrayList<>();Set<String>names=new HashSet<>();long total=0;
        try(ZipFile zip=new ZipFile(file.toFile())){Enumeration<? extends ZipEntry>items=zip.entries();while(items.hasMoreElements()){ZipEntry e=items.nextElement();String name=e.getName();if(e.isDirectory()&&name.endsWith("/"))name=name.substring(0,name.length()-1);relative(Path.of("."),name);if(!names.add(name.toLowerCase(Locale.ROOT)))throw new IOException("Duplicate case-insensitive archive path");if(result.size()>=maxEntries||e.getSize()<0||e.getSize()>MAX_FILE||e.getCompressedSize()<0)throw new IOException("Archive bounds exceeded");total+=e.getSize();if(total>maxExpanded||e.getSize()>1024*1024&&e.getCompressedSize()>0&&e.getSize()/e.getCompressedSize()>250)throw new IOException("Archive expansion limit");result.add(new ZipEntry(e));}}return result;
    }
    static int u16(byte[]b,int p){return(b[p]&255)|((b[p+1]&255)<<8);}static long u32(byte[]b,int p){return((long)u16(b,p))|((long)u16(b,p+2)<<16);}
    Object pack(Map<String,Object>q,String action)throws Exception{
        if(Files.exists(root.resolve("active.lock"),LinkOption.NOFOLLOW_LINKS))throw new IOException("Close the game before installing a modpack");String id=instanceId(Json.text(q,"instanceId","")),name=Json.text(q,"name","Imported Modpack");if(!name.matches("[A-Za-z0-9][A-Za-z0-9 ._-]{0,47}"))throw new IOException("Invalid new instance name");
        Path destination=root.resolve("instances").resolve(id);checked(root,destination);if(Files.exists(destination,LinkOption.NOFOLLOW_LINKS))throw new IOException("Modpacks always install into a new instance; existing data is preserved");Path archive;String packArtwork="";
        if(action.equals("pack.install")){String vid=identifier(Json.text(q,"versionId",""));Map<String,Object>v=Json.object(get(MODRINTH+"/version/"+vid));compatible(v,"1.20.1");try{Map<String,Object>project=Json.object(get(MODRINTH+"/project/"+identifier(Json.text(v,"project_id",""))));String icon=Json.text(project,"icon_url","");if(!icon.isEmpty())packArtwork=metadataIcon(icon);}catch(Exception unavailable){packArtwork="";}Map<String,Object>file=null;for(Object f:Json.array(v.get("files"))){Map<String,Object>m=Json.object(f);if(Json.text(m,"filename","").endsWith(".mrpack")&&(file==null||Json.flag(m,"primary",false)))file=m;}if(file==null)throw new IOException("Selected version has no Modrinth pack file");archive=download(Json.text(file,"url",""),Json.text(Json.object(file.get("hashes")),"sha512",""),"SHA-512",Json.number(file,"size",-1));}
        else{archive=Path.of(Json.text(q,"archivePath","")).toAbsolutePath().normalize();trustedImport(archive);if(!archive.getFileName().toString().toLowerCase(Locale.ROOT).endsWith(".mrpack"))throw new IOException("Select a .mrpack archive from launcher imports");}
        List<ZipEntry>entries=validatedZip(archive,20000,2L*1024*1024*1024);Map<String,Object>index;
        try(ZipFile zip=new ZipFile(archive.toFile())){ZipEntry e=zip.getEntry("modrinth.index.json");if(e==null||e.getSize()>2*1024*1024)throw new IOException("Modpack index missing or too large");try(InputStream in=zip.getInputStream(e)){index=Json.object(Json.parse(new String(in.readNBytes(2*1024*1024+1),StandardCharsets.UTF_8)));}}
        if(Json.number(index,"formatVersion",0)!=1||!Json.text(index,"game","").equals("minecraft"))throw new IOException("Unsupported modpack index format");Map<String,Object>deps=Json.object(index.get("dependencies"));if(!Json.text(deps,"minecraft","").equals("1.20.1")||!deps.containsKey("fabric-loader")||deps.size()!=2)throw new IOException("This native runtime supports Minecraft1.20.1/Fabric packs only");String loader=Json.text(deps,"fabric-loader","");if(!loader.matches("[0-9]+\\.[0-9]+\\.[0-9]+"))throw new IOException("Invalid Fabric loader pin");
        List<Object>files=Json.array(index.get("files"));if(files.size()>2000)throw new IOException("Modpack file count limit");Set<String>paths=new HashSet<>();long total=0;
        for(Object v:files){Map<String,Object>f=Json.object(v);String path=Json.text(f,"path","");packPath(Path.of("."),path);if(!paths.add(path.toLowerCase(Locale.ROOT)))throw new IOException("Duplicate pack destination");Map<String,Object>hashes=Json.object(f.get("hashes"));if(!Json.text(hashes,"sha512","").matches("[a-fA-F0-9]{128}")||!Json.text(hashes,"sha1","").matches("[a-fA-F0-9]{40}"))throw new IOException("Pack file requires SHA-512 and SHA-1");long size=Json.number(f,"fileSize",-1);if(size<0||size>MAX_FILE||(total+=size)>4L*1024*1024*1024)throw new IOException("Pack download size limit");String env=client(f);if(!Arrays.asList("required","optional","unsupported").contains(env))throw new IOException("Invalid client environment");for(Object u:Json.array(f.get("downloads")))uri(Json.string(u));}
        Path stage=destination.resolveSibling(id+".pack-staging");checked(root,stage);if(Files.exists(stage,LinkOption.NOFOLLOW_LINKS))throw new IOException("Incomplete pack stage exists; recovery will not overwrite it");mkdir(stage);mkdir(stage.resolve("game"));List<Object>warnings=new ArrayList<>();int completed=0;boolean committed=false;
        try{
            for(String dir:new String[]{"saves","mods","config","resourcepacks","shaderpacks","screenshots","logs"})mkdir(stage.resolve("game").resolve(dir));
            for(Object v:files){Map<String,Object>f=Json.object(v);if(client(f).equals("unsupported"))continue;String path=Json.text(f,"path","");Path object=null;Exception last=null;for(Object u:Json.array(f.get("downloads")))try{Map<String,Object>h=Json.object(f.get("hashes"));object=download(Json.string(u),Json.text(h,"sha512",""),"SHA-512",Json.number(f,"fileSize",-1));if(!hash(object,"SHA-1").equalsIgnoreCase(Json.text(h,"sha1","")))throw new IOException("Pack secondary hash mismatch");break;}catch(Stopped e){throw e;}catch(Exception e){last=e;}
                if(object==null)throw new IOException("No verified download for a pack file",last);Path target=packPath(stage.resolve("game"),path);mkdir(target.getParent());streamCopy(object,target);if(path.startsWith("mods/")&&path.endsWith(".jar")){Map<String,Object>audit=inspectMod(target);if(Json.flag(audit,"hasDesktopNativePayload",false)){moveNew(target,target.resolveSibling(target.getFileName()+".disabled"));warnings.add(Json.map("path",path,"reason","Desktop native payload; installed disabled","audit",audit));}}
                progress("pack-files",++completed,files.size(),"Installing isolated pack content");}
            try(ZipFile zip=new ZipFile(archive.toFile())){for(String prefix:new String[]{"overrides/","client-overrides/"})for(ZipEntry e:entries){if(e.isDirectory()||!e.getName().startsWith(prefix))continue;String rel=e.getName().substring(prefix.length());Path target=packPath(stage.resolve("game"),rel);mkdir(target.getParent());try(InputStream in=zip.getInputStream(zip.getEntry(e.getName()));OutputStream out=Files.newOutputStream(target,StandardOpenOption.CREATE,StandardOpenOption.TRUNCATE_EXISTING,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){long n=copy(in,out,e.getSize());if(n!=e.getSize())throw new IOException("Truncated pack override");}}}
            // Audit overrides too: a native JAR must not replace a previously disabled file unnoticed.
            try(DirectoryStream<Path>mods=Files.newDirectoryStream(stage.resolve("game/mods"),"*.jar")){for(Path mod:mods){Map<String,Object>audit=inspectMod(mod);if(Json.flag(audit,"hasDesktopNativePayload",false)){Path disabled=mod.resolveSibling(mod.getFileName()+".disabled");if(Files.exists(disabled))Files.delete(disabled);moveNew(mod,disabled);warnings.add(Json.map("path","mods/"+mod.getFileName(),"reason","Desktop native payload; installed disabled","audit",audit));}}}
            String metadata="schema=2\nid="+id+"\nname="+name+"\nminecraft=1.20.1\nloader=fabric\nfabricLoader="+loader+"\nheapMiB=2048\nlastPlayed=0\ntemplate=modpack\ngameMode=auto\ncompatibility=experimental\n";atomic(stage.resolve("instance.ini"),metadata);atomic(stage.resolve("modpack.json"),Json.encode(index));atomic(stage.resolve("compatibility.json"),Json.encode(Json.map("ps4Compatibility","Experimental","physicallyVerified",false,"warnings",warnings,"memoryWarning","2048MiB is the highest tested baseline; pack workload and native GPU headroom remain unverified.","fabricLoaderPrepared",false)));
            if(!packArtwork.isEmpty()){Path cover=Path.of(packArtwork);String nameOnDisk="cover-"+hash(cover,"SHA-256").substring(0,16)+".png";streamCopy(cover,stage.resolve(nameOnDisk));atomic(stage.resolve("appearance.ini"),"schema=1\ncover="+nameOnDisk+"\n");}
            control();moveNew(stage,destination);committed=true;
        }finally{if(!committed&&Files.exists(stage,LinkOption.NOFOLLOW_LINKS))removeTree(stage);}
        return Json.map("instanceId",id,"name",name,"files",completed,"warnings",warnings,"loaderVersion",loader,"requiresLoaderPreparation",true,"ps4Verified",false,"installedContent",true,"readyToLaunch",false);
    }
    static String client(Map<String,Object>f)throws IOException{return f.get("env")==null?"required":Json.text(Json.object(f.get("env")),"client","required");}
    static Path packPath(Path base,String relative)throws IOException{
        Path p=relative(base,relative);for(String part:relative.split("/"))if(part.toLowerCase(Locale.ROOT).startsWith(".orbiscraft"))throw new IOException("Pack cannot replace launcher-managed metadata");String first=relative.split("/",2)[0].toLowerCase(Locale.ROOT);if(!Arrays.asList("mods","config","resourcepacks","shaderpacks","options.txt").contains(first))throw new IOException("Modpack path is outside profile content (worlds and executable runtime are protected)");if(first.equals("options.txt")&&!relative.equals("options.txt"))throw new IOException("Invalid options path");return p;
    }
    Path trustedImport(Path file)throws IOException{
        file=file.toAbsolutePath().normalize();for(Path base:Arrays.asList(root.resolve("imports"),root.resolve("exports"),Paths.get("/mnt/usb0"),Paths.get("/mnt/usb1")))if(file.getParent().equals(base.toAbsolutePath().normalize()))return checked(base.toAbsolutePath().normalize(),file);throw new IOException("Choose a file from Imports, Exports or USB root");
    }
    Object imports()throws IOException{
        Path imports=root.resolve("imports");mkdir(imports);List<Object>rows=new ArrayList<>();for(Path base:Arrays.asList(imports,root.resolve("exports"),Paths.get("/mnt/usb0"),Paths.get("/mnt/usb1"))){if(!Files.isDirectory(base,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(base))continue;try(DirectoryStream<Path>files=Files.newDirectoryStream(base)){for(Path p:files){if(rows.size()>=128)break;String n=p.getFileName().toString().toLowerCase(Locale.ROOT);if(Files.isSymbolicLink(p)||!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)||Files.size(p)>MAX_FILE||!(n.endsWith(".mrpack")||n.endsWith(".ocinstance.zip")))continue;trustedImport(p);rows.add(Json.map("id",p.toString(),"title",p.getFileName().toString(),"description",Files.size(p)+" bytes / new isolated instance","ps4Compatibility","Requires matching native runtime","path",p.toString()));}}}
        return Json.map("hits",rows,"total",rows.size(),"directory",imports.toString(),"message","Import .mrpack or .ocinstance.zip from USB, Imports or Exports");
    }

    Object exportInstance(Map<String,Object>q)throws Exception{
        Path instance=instance(q),game=instance.resolve("game");Properties metadata=properties(instance.resolve("instance.ini"));Path exports=root.resolve("exports");mkdir(exports);String filename=instance.getFileName()+"-"+job.getFileName()+".ocinstance.zip";Path target=relative(exports,filename),partial=target.resolveSibling(filename+".partial");if(Files.exists(target,LinkOption.NOFOLLOW_LINKS)||Files.exists(partial,LinkOption.NOFOLLOW_LINKS))throw new IOException("Export already exists; choose a new job");long bytes=0;int files=0;boolean complete=false;
        try{
            try(OutputStream out=Files.newOutputStream(partial,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);ZipOutputStream zip=new ZipOutputStream(new FilterOutputStream(out){long written;public void write(int b)throws IOException{if(++written>MAX_FILE)throw new IOException("Export compressed size exceeds 512MiB limit");out.write(b);}public void write(byte[]b,int o,int n)throws IOException{if((written+=n)>MAX_FILE)throw new IOException("Export compressed size exceeds 512MiB limit");out.write(b,o,n);}})){
                Map<String,Object>info=new LinkedHashMap<>();for(String key:metadata.stringPropertyNames())info.put(key,metadata.getProperty(key));zip.putNextEntry(new ZipEntry("orbiscraft-instance.json"));zip.write(Json.encode(Json.map("format",1,"metadata",info)).getBytes(StandardCharsets.UTF_8));zip.closeEntry();
                Path appearance=instance.resolve("appearance.ini");if(Files.isRegularFile(appearance,LinkOption.NOFOLLOW_LINKS)){Properties art=properties(appearance);List<String>names=new ArrayList<>();names.add("appearance.ini");String cover=art.getProperty("cover","");if(cover.matches("cover-[a-f0-9]{16}\\.(png|jpg)"))names.add(cover);for(String name:names){Path artFile=checked(root,instance.resolve(name));if(!Files.isRegularFile(artFile,LinkOption.NOFOLLOW_LINKS)||Files.size(artFile)>16*1024*1024)throw new IOException("Invalid cover sidecar");zip.putNextEntry(new ZipEntry("appearance/"+name));try(InputStream in=Files.newInputStream(artFile)){copy(in,zip,16*1024*1024);}zip.closeEntry();}}
                try(java.util.stream.Stream<Path>walk=Files.walk(game)){Iterator<Path>items=walk.iterator();while(items.hasNext()){Path p=items.next();if(p.equals(game)||Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS))continue;checked(root,p);if(Files.isSymbolicLink(p)||!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("Export rejects linked or special files");String rel=game.relativize(p).toString().replace('\\','/');String first=rel.split("/",2)[0];if(!Arrays.asList("saves","mods","config","resourcepacks","shaderpacks","screenshots","logs","options.txt","optionsof.txt","servers.dat","servers.dat_old").contains(first))continue;if(rel.endsWith("session.lock"))continue;relative(game,rel);long size=Files.size(p);if(size>MAX_FILE||(bytes+=size)>4L*1024*1024*1024||++files>30000)throw new IOException("Instance export size limit");zip.putNextEntry(new ZipEntry("game/"+rel));try(InputStream in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){if(copy(in,zip,size)!=size)throw new IOException("Instance changed during export");}zip.closeEntry();progress("instance-export",files,-1,"Backing up isolated instance content");}}
            }
            try(FileChannel channel=FileChannel.open(partial,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){channel.force(true);}moveNew(partial,target);complete=true;
        }finally{if(!complete)Files.deleteIfExists(partial);}
        return Json.map("path",target.toString(),"files",files,"uncompressedBytes",bytes,"sha512",hash(target,"SHA-512"),"worldFilesIncluded",true,"originalUnchanged",true);
    }
    Object importInstance(Map<String,Object>q)throws Exception{
        if(Files.exists(root.resolve("active.lock"),LinkOption.NOFOLLOW_LINKS))throw new IOException("Close the game before importing an instance");String id=instanceId(Json.text(q,"instanceId","")),name=Json.text(q,"name","Imported Instance");if(!name.matches("[A-Za-z0-9][A-Za-z0-9 ._-]{0,47}"))throw new IOException("Invalid instance name");Path archive=Path.of(Json.text(q,"archivePath","")).toAbsolutePath().normalize();trustedImport(archive);if(!archive.getFileName().toString().endsWith(".ocinstance.zip"))throw new IOException("Select an OrbisCraft instance export");List<ZipEntry>entries=validatedZip(archive,30000,4L*1024*1024*1024);
        Path destination=root.resolve("instances").resolve(id),stage=destination.resolveSibling(id+".instance-staging");checked(root,destination);checked(root,stage);if(Files.exists(destination,LinkOption.NOFOLLOW_LINKS)||Files.exists(stage,LinkOption.NOFOLLOW_LINKS))throw new IOException("Imported instance identity already exists");Map<String,Object>metadata;
        try(ZipFile zip=new ZipFile(archive.toFile())){ZipEntry e=zip.getEntry("orbiscraft-instance.json");if(e==null||e.getSize()>8192)throw new IOException("Instance export descriptor missing");Map<String,Object>descriptor;try(InputStream in=zip.getInputStream(e)){descriptor=Json.object(Json.parse(new String(in.readNBytes(8193),StandardCharsets.UTF_8)));}if(Json.number(descriptor,"format",0)!=1)throw new IOException("Unsupported instance export format");metadata=Json.object(descriptor.get("metadata"));}
        String mc=Json.text(metadata,"minecraft",""),loader=Json.text(metadata,"loader",""),loaderVersion=Json.text(metadata,"fabricLoader","");if(!mc.matches("[A-Za-z0-9_. -]{1,64}")||!loader.equals("vanilla")&&!loader.equals("fabric")&&!loader.equals("forge")||!loaderVersion.isEmpty()&&!loaderVersion.matches("[A-Za-z0-9_.-]{1,32}"))throw new IOException("Invalid imported instance runtime metadata");String heap=Json.text(metadata,"heapMiB","1536");if(!heap.equals("1536")&&!heap.equals("2048"))throw new IOException("Imported heap exceeds tested presets");boolean complete=false;
        try{
            mkdir(stage);mkdir(stage.resolve("game"));try(ZipFile zip=new ZipFile(archive.toFile())){int done=0;for(ZipEntry e:entries){if(e.isDirectory()||e.getName().equals("orbiscraft-instance.json"))continue;if(e.getName().startsWith("appearance/")){String artName=e.getName().substring(11);if(!artName.equals("appearance.ini")&&!artName.matches("cover-[a-f0-9]{16}\\.(png|jpg)"))throw new IOException("Invalid appearance import");if(e.getSize()>16*1024*1024)throw new IOException("Oversized cover import");Path target=relative(stage,artName);try(InputStream in=zip.getInputStream(zip.getEntry(e.getName()));OutputStream out=Files.newOutputStream(target,StandardOpenOption.CREATE_NEW,LinkOption.NOFOLLOW_LINKS)){copy(in,out,16*1024*1024);}continue;}if(!e.getName().startsWith("game/"))throw new IOException("Unexpected file outside imported game directory");String rel=e.getName().substring(5),first=rel.split("/",2)[0];if(!Arrays.asList("saves","mods","config","resourcepacks","shaderpacks","screenshots","logs","options.txt","optionsof.txt","servers.dat","servers.dat_old").contains(first))throw new IOException("Imported file is outside profile content");Path target=relative(stage.resolve("game"),rel);mkdir(target.getParent());try(InputStream in=zip.getInputStream(zip.getEntry(e.getName()));OutputStream out=Files.newOutputStream(target,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){if(copy(in,out,e.getSize())!=e.getSize())throw new IOException("Truncated instance export");}progress("instance-import",++done,entries.size(),"Importing into a new isolated instance");}}
            for(String dir:new String[]{"saves","mods","config","resourcepacks","shaderpacks","screenshots","logs"})mkdir(stage.resolve("game").resolve(dir));String info="schema=2\nid="+id+"\nname="+name+"\nminecraft="+mc+"\nloader="+loader+"\nfabricLoader="+loaderVersion+"\nheapMiB="+heap+"\nlastPlayed=0\ntemplate="+(loader.equals("fabric")?"custom":"vanilla")+"\ngameMode=auto\ncompatibility="+(mc.equals("1.20.1")?"experimental":"unsupported")+"\n";if(loader.equals("forge")){String forge=Json.text(metadata,"forgeLoader","");if(!mc.equals("1.8.9")||!forge.equals("11.15.1.2318"))throw new IOException("Unsupported imported Forge runtime");info+="forgeLoader="+forge+"\n";}atomic(stage.resolve("instance.ini"),info);control();moveNew(stage,destination);complete=true;
        }finally{if(!complete&&Files.exists(stage,LinkOption.NOFOLLOW_LINKS))removeTree(stage);}
        return Json.map("instanceId",id,"name",name,"minecraft",mc,"loader",loader,"originalUnchanged",true,"ps4Verified",false);
    }
}
