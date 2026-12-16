package org.ps4java.services;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
import static org.ps4java.services.LauncherServicesWorker.*;

/** AliLauncher, created and maintained by AliHashemYT. 2.71, on the PC: every version, checking and installing new ones,
 * and automatic mods, with made-up games and mods, a pretend server and a pretend package. Never uses the internet.
 * Arguments: an empty folder, the real version list of the package. */
public final class New271 {
    static int checks;static Path top,app,root;static final Map<String,byte[]>net=new HashMap<>();static final List<String>asked=new ArrayList<>();
    /** What the pretend server does before it answers: cut the power, press cancel... */
    static Hook hook=url->{};static boolean offline;static int jobs;
    interface Hook{void on(String url)throws Exception;}
    interface Task{void run()throws Exception;}
    static void check(boolean ok,String what){checks++;if(!ok)throw new AssertionError(what);}
    static void same(Object have,Object want,String what){checks++;if(!Objects.equals(have,want))throw new AssertionError(what+": "+have+" instead of "+want);}
    static String fails(Task t)throws Exception{checks++;try{t.run();}catch(IOException e){return String.valueOf(e.getMessage());}throw new AssertionError("accepted");}
    static byte[]utf(String s){return s.getBytes(StandardCharsets.UTF_8);}
    static String sha(byte[]b,String a)throws Exception{StringBuilder s=new StringBuilder();for(byte x:java.security.MessageDigest.getInstance(a).digest(b))s.append(String.format("%02x",x&255));return s.toString();}
    static byte[]zip(Object...files)throws Exception{ByteArrayOutputStream b=new ByteArrayOutputStream();try(ZipOutputStream z=new ZipOutputStream(b)){for(int i=0;i<files.length;i+=2){z.putNextEntry(new ZipEntry((String)files[i]));z.write((byte[])files[i+1]);z.closeEntry();}}return b.toByteArray();}
    static Map<String,Object>q(String action,Object...a){Map<String,Object>m=Json.map("action",action);for(int i=0;i<a.length;i+=2)m.put((String)a[i],a[i+1]);return m;}
    static Path job;
    /** A new worker each time, as on the PS4: nothing is remembered between two jobs except what is on the disk. */
    static Map<String,Object>run(Map<String,Object>q)throws Exception{
        job=root.resolve("jobs/n"+(++jobs));Files.createDirectories(job);Path mine=job;
        LauncherServicesWorker w=new LauncherServicesWorker(root,job,(u,offset,etag)->{asked.add(u);hook.on(u);if(offline)throw new NetworkProblem(uri(u).getHost(),0,"dns_resolution");byte[]b=net.get(u);if(b==null)return new Reply(404,new LinkedHashMap<>(),new ByteArrayInputStream(new byte[0]));
            Map<String,List<String>>h=new LinkedHashMap<>();if(offset>0){h.put("Content-Range",Arrays.asList("bytes "+offset+"-"+(b.length-1)+"/"+b.length));return new Reply(206,h,new ByteArrayInputStream(b,(int)offset,b.length-(int)offset));}return new Reply(200,h,new ByteArrayInputStream(b));});
        Object o=w.dispatch(q);w.display(o);check(Files.readString(mine.resolve("display.ini")).startsWith("schema=1\n"),"display");return Json.object(o);
    }
    static String say(Map<String,Object>q)throws Exception{return Json.text(run(q),"message","");}
    static void cancel()throws Exception{Files.writeString(job.resolve("cancel.flag"),"");}

    // The version list

    static Map<String,Object>manifest;
    static void list()throws Exception{net.put(MANIFEST,utf(Json.encode(manifest)));}
    static void version(String id,String type,String time,Map<String,Object>json)throws Exception{
        byte[]b=utf(Json.encode(json));String url="https://piston-meta.mojang.com/v1/packages/"+sha(b,"SHA-1")+"/"+id+".json";net.put(url,b);List<Object>all=Json.array(manifest.get("versions"));
        all.removeIf(v->id.equals(((Map<?,?>)v).get("id")));all.add(0,Json.map("id",id,"type",type,"url",url,"time",time,"releaseTime",time,"sha1",sha(b,"SHA-1"),"complianceLevel",1));list();
    }
    static Map<String,Object>row(String id,Object...extra)throws Exception{Map<String,Object>c=q("catalog","query",id,"cacheOnly",true);for(Object v:Json.array(run(c).get("versions")))if(Json.text(Json.object(v),"id","").equals(id))return Json.object(v);throw new AssertionError("no row "+id);}
    static String status(String id)throws Exception{return Json.text(row(id),"ps4Compatibility","");}

    static void catalog(Path real)throws Exception{
        Files.createDirectories(app.resolve("launcher/catalog"));Files.copy(real,app.resolve(VersionCatalog.PACKED));manifest=Json.object(Json.parse(Files.readString(real)));int count=Json.array(manifest.get("versions")).size();check(count>=934,"versions "+count);
        // First start without internet: the list of the package.
        offline=true;asked.clear();Map<String,Object>c=run(q("catalog","cacheOnly",true));same(Json.number(c,"total",0),(long)count,"all of them");check(asked.isEmpty(),"the saved list asks nobody");check(Files.readString(job.resolve("display.ini")).contains("count="+count+"\n"),"shown");
        c=run(q("catalog"));check(Json.flag(c,"stale",false)&&Json.text(c,"message","").equals(count+" versions. No internet. Showing the saved list."),Json.text(c,"message",""));fails(()->run(q("catalog","requireRefresh",true)));check(!Files.exists(root.resolve(VersionCatalog.CACHE)),"nothing saved");
        offline=false;list();c=run(q("catalog"));same(Json.text(c,"message",""),count+" versions. Updated today.","online");check(Files.exists(root.resolve(VersionCatalog.CACHE)),"saved");
        Map<String,Integer>states=new TreeMap<>();
        for(Object o:Json.array(c.get("versions"))){Map<String,Object>v=Json.object(o);String id=Json.text(v,"id",""),text=Json.text(v,"description",""),state=Json.text(v,"ps4Compatibility","");states.merge(state,1,Integer::sum);
            check(Arrays.asList("ready","try","check","no").contains(state),id);check(text.length()>10&&text.length()<=90&&text.endsWith(".")&&flat(text,240).equals(text),id+": "+text);check(Json.text(v,"filename","").matches("[0-9]{1,2} [A-Z][a-z]{2} 20[0-9]{2}"),"date "+Json.text(v,"filename",""));
            check(Arrays.asList("Release","Snapshot","Beta","Alpha").contains(Json.text(v,"version","")),"word");check(Json.flag(v,"canLaunch",false)==(state.equals("ready")||state.equals("try")),"button "+id);}
        System.out.println("catalog "+states);
        for(String id:new String[]{"1.20.1","1.8.9","26.3","26.4"})same(status(id),"ready",id);same(status("1.20.4"),"try","listed as experimental");same(status("1.19.4"),"ready","listed as stable");same(status("1.18.2"),"no","not listed");
        same(status("26.4.1-rc-3"),"check","newer than the package");same(Json.text(row("b1.7.3"),"filename",""),"7 Jul 2011","old date (UTC)");
        check(Json.text(row("1.12.2"),"description","").contains("1.8.9"),"1.12.2");check(Json.text(row("1.21.4"),"description","").contains("window system"),"1.21.4");check(Json.text(row("26.2"),"description","").contains("window system"),"26.2");check(Json.text(row("26.4-rc-1"),"description","").contains("finished"),"26.4-rc-1");check(Json.text(row("1.5.2"),"description","").startsWith("Very old"),"1.5.2");
        for(String f:new String[]{"works","release","snapshot","old",""}){c=run(q("catalog","type",f,"cacheOnly",true));for(Object o:Json.array(c.get("versions"))){Map<String,Object>v=Json.object(o);String t=Json.text(v,"type","");check(f.isEmpty()||f.equals("works")&&Json.flag(v,"canLaunch",false)||f.equals("old")&&t.startsWith("old_")||t.equals(f),f+" "+t);}if(f.equals("works"))same(Json.number(c,"total",0),(long)states.get("ready")+states.get("try"),"works");}
        c=run(q("catalog","type","release","limit",1L,"cacheOnly",true));same(Json.array(c.get("versions")).size(),1,"one row");fails(()->run(q("catalog","sort","odd")));
        // A broken answer or an older copy never takes the place of a good list.
        String saved=Files.readString(root.resolve(VersionCatalog.CACHE));for(String bad:new String[]{"","<html>","{\"versions\":[]}","{\"versions\":[{\"id\":\"\"}]}","[1]"}){net.put(MANIFEST,utf(bad));check(Json.flag(run(q("catalog")),"stale",false),"broken list shown as new");same(Files.readString(root.resolve(VersionCatalog.CACHE)),saved,"saved list");}
        Map<String,Object>old=Json.object(Json.parse(saved));Json.array(old.get("versions")).subList(0,30).clear();Files.writeString(root.resolve(VersionCatalog.CACHE),Json.encode(old));same(Json.number(run(q("catalog","cacheOnly",true)),"total",0),(long)count,"the newer list of the package is used");
        Files.writeString(root.resolve(VersionCatalog.CACHE),"{");same(Json.number(run(q("catalog","cacheOnly",true)),"total",0),(long)count,"damaged saved list");list();run(q("catalog"));
    }

    // Games that came out after the package

    static final String[]GAME={"--username","${auth_player_name}","--version","${version_name}"};
    static Map<String,Object>file(String host,String path,byte[]data)throws Exception{String url="https://"+host+"/"+path;net.put(url,data);return Json.map("path",path,"url",url,"sha1",sha(data,"SHA-1"),"size",data.length);}
    static Map<String,Object>lib(String name,byte[]data,Object...more)throws Exception{String[]p=name.split(":");Map<String,Object>m=Json.map("name",name,"downloads",Json.map("artifact",file("libraries.minecraft.net",p[0].replace('.','/')+"/"+p[1]+"/"+p[2]+"/"+p[1]+"-"+p[2]+(p.length>3?"-"+p[3]:"")+".jar",data)));for(int i=0;i<more.length;i+=2)m.put((String)more[i],more[i+1]);return m;}
    /** A class file that uses java.util.Random, or the class named here (16 letters) in its place. */
    static byte[]user(String instead)throws Exception{byte[]b;try(InputStream in=New271.class.getResourceAsStream("New271$Uses.class")){b=in.readAllBytes();}if(instead!=null){byte[]a=utf("java/util/Random"),c=utf(instead);check(a.length==c.length,"length");int n=0;for(int i=0;i+a.length<b.length;i++)if(Arrays.equals(a,Arrays.copyOfRange(b,i,i+a.length))){System.arraycopy(c,0,b,i,c.length);n++;}check(n>0,"name not found");}return b;}
    static final class Uses{Object o=new Random(1);Random[][]many;void shape(){o.hashCode();}}
    static byte[]client(String id,int java,String uses)throws Exception{return zip("version.json",utf("{\"id\":\""+id+"\",\"java_version\":"+java+",\"world_version\":"+(6000+id.length())+"}"),"a/Uses.class",user(uses),"assets/x.txt",utf("x"));}
    static Map<String,Object>game(String id,int java,byte[]client,List<Object>libraries,String index)throws Exception{
        Map<String,Object>objects=new LinkedHashMap<>();long total=0;for(int n=0;n<12;n++){byte[]b=utf("asset "+n+(n>9?id:""));String h=sha(b,"SHA-1");net.put("https://resources.download.minecraft.net/"+h.substring(0,2)+"/"+h,b);objects.put("sound/"+n,Json.map("hash",h,"size",b.length));total+=b.length;}
        Map<String,Object>indexFile=file("piston-meta.mojang.com","v1/packages/x/"+index+".json",utf(Json.encode(Json.map("objects",objects))));indexFile.remove("path");indexFile.put("id",index);indexFile.put("totalSize",total);
        return Json.map("id",id,"type","release","mainClass","net.minecraft.client.main.Main","javaVersion",Json.map("component","x","majorVersion",java),"arguments",Json.map("game",new ArrayList<>(Arrays.asList((Object[])GAME)),"jvm",new ArrayList<>()),"assetIndex",indexFile,"downloads",Json.map("client",file("piston-data.mojang.com","v1/objects/"+id+"/client.jar",client)),"libraries",libraries);
    }
    static List<Object>libraries25()throws Exception{List<Object>l=new ArrayList<>();for(String m:new String[]{"lwjgl","lwjgl-vulkan","lwjgl-sdl","lwjgl-stb"})l.add(lib("org.lwjgl:"+m+":3.4.3-mojang",utf(m)));l.add(lib("org.lwjgl:lwjgl-sdl:3.4.3:natives-linux",utf("n")));l.add(lib("com.example:plain:1.0",utf("plain")));l.add(lib("com.example:mac:1.0",utf("mac"),"rules",Arrays.asList(Json.map("action","allow","os",Json.map("name","osx")))));return l;}
    static void contract(String more)throws Exception{
        Map<String,Object>modules=new LinkedHashMap<>();for(Object o:libraries25()){Map<String,Object>l=Json.object(o);String[]p=Json.text(l,"name","").split(":");if(p.length==3&&p[0].equals("org.lwjgl"))modules.put(p[1],Json.map("name",Json.text(l,"name",""),"sha1",Json.text(Json.object(Json.object(l.get("downloads")).get("artifact")),"sha1","")));}
        String id=sha(utf("contract"+more),"SHA-256");byte[]api=user(null);String line="dev/isxander/sdl/Api.class:"+sha(api,"SHA-256")+"\n";
        Map<String,Object>c=Json.map("schema",1,"contractId",id,"baseline",Json.map("id","26.4","releaseTime","2026-12-08T09:55:40+00:00"),"reviewed",Arrays.asList("26.4"),"mainClass","net.minecraft.client.main.Main","javaMajor",25,"versionTypes",Arrays.asList("release","snapshot"),"lwjglSets",Arrays.asList(Json.map("from","26.4","modules",modules)),
            "gameArguments",Arrays.asList((Object[])GAME),"nativeLibraries",Arrays.asList("org.lwjgl:lwjgl-sdl"),"assetIndexPattern","[A-Za-z0-9._-]{1,32}","limits",Json.map("inputs",512,"classpathBytes",49152,"inputBytes",536870912,"pathChars",400,"receiptBytes",262144),"checkedPrefixes",Arrays.asList("org/lwjgl/","java/"),
            "patchShapes",Arrays.asList(Json.map("class","a/Uses","onMisfit","no","reason","It works in a new way. AliLauncher needs an update.","required",false,"methods",Arrays.asList(Arrays.asList("shape","()V")),"memberRefs",Arrays.asList(Arrays.asList("java/lang/Object","hashCode","()I")),"absentMemberRefs",Arrays.asList()),Json.map("class","not/There","onMisfit","note","reason","x","required",true,"methods",Arrays.asList(),"memberRefs",Arrays.asList(),"absentMemberRefs",Arrays.asList())),
            "mods",Json.map("fabricLoader","0.20.1","java",25,"packaged",Arrays.asList(),"link",Json.map("file","alilauncher-controller-1.1.0.jar","sha256",sha(utf("l"),"SHA-256"),"modid","alilauncher-controller","minecraft",">=26.4- <26.5-"),
                "controlify",Json.map("class","a/Uses","method","shape","descriptor","()V","sdlApi",Arrays.asList(sha(utf(line),"SHA-256")))));
        StringBuilder classes=new StringBuilder("java/lang/Object\njava/util/Random\n");for(int n=0;n<1000;n++)classes.append("org/lwjgl/C").append(n).append('\n');
        Path d=app.resolve("game25");Files.createDirectories(d);Files.writeString(d.resolve("contract.json"),Json.encode(c));Files.writeString(d.resolve("contract.ini"),id+"\n");Files.writeString(d.resolve("provided-classes.txt"),classes.toString());Files.writeString(d.resolve("versions.ini"),"# reviewed\n26.4\n");
    }
    static Path admission(String v){return Places.version25(v).resolve("game25-admission.ini");}

    static void newer()throws Exception{
        version("26.4.1","release","2026-12-20T10:00:00+00:00",game("26.4.1",25,client("26.4.1",25,null),libraries25(),"40"));
        Map<String,Object>changed=game("26.5","26.5".length()>0?25:0,client("26.5",25,null),libraries25(),"41");Json.array(changed.get("libraries")).set(0,lib("org.lwjgl:lwjgl:3.5.0",utf("new")));version("26.5","release","2027-03-01T10:00:00+00:00",changed);
        version("27.1","release","2027-04-01T10:00:00+00:00",game("27.1",26,client("27.1",26,null),libraries25(),"42"));
        Map<String,Object>flag=game("27.2",25,client("27.2",25,null),libraries25(),"42");Json.array(Json.object(flag.get("arguments")).get("game")).add("--newThing");Json.array(Json.object(flag.get("arguments")).get("game")).add(Json.map("rules",Arrays.asList(),"value","--x"));version("27.2","snapshot","2027-04-02T10:00:00+00:00",flag);
        Map<String,Object>nat=game("27.3",25,client("27.3",25,null),libraries25(),"42");Json.array(nat.get("libraries")).add(lib("com.example:spng:1.0:natives-linux",utf("s")));version("27.3","release","2027-04-03T10:00:00+00:00",nat);
        Map<String,Object>big=game("27.4",25,client("27.4",25,null),libraries25(),"42");Json.object(Json.object(big.get("downloads")).get("client")).put("size",1L<<40);version("27.4","release","2027-04-04T10:00:00+00:00",big);
        version("27.5","release","2027-04-05T10:00:00+00:00",game("27.5",25,client("27.5",25,"org/lwjgl/Unknown".substring(0,16)),libraries25(),"42"));
        Map<String,Object>main=game("27.6",25,client("27.6",25,null),libraries25(),"42");main.put("mainClass","net.minecraft.Other");version("27.6","release","2027-04-06T10:00:00+00:00",main);
        run(q("catalog"));same(status("26.4.1"),"check","new");
        // Without internet there is no verdict.
        offline=true;check(fails(()->run(q("game.check","version","26.4.1"))).contains("dns_resolution"),"offline");check(!Files.exists(admission("26.4.1")),"no verdict");same(status("26.4.1"),"check","still open");offline=false;
        String yes=say(q("game.check","version","26.4.1"));check(yes.startsWith("Yes. New. It looks like 26.4."),yes);same(status("26.4.1"),"try","stage A");check(!Files.exists(admission("26.4.1")),"stage A alone is not a verdict for the game program");
        Object[][]no={{"26.5","graphics and window library"},{"27.1","It needs Java 26. This AliLauncher has Java 25."},{"27.2","new start options"},{"27.3","new system library: spng."},{"27.4","file list is too big"},{"27.6","starts in a new way"}};
        for(Object[]n:no){String v=(String)n[0],t=say(q("game.check","version",v));check(t.startsWith("No. ")&&t.contains((String)n[1]),v+" "+t);same(status(v),"no",v);check(Json.text(row(v),"description","").contains((String)n[1]),"why");
            String f=Files.readString(admission(v));check(f.matches("schema=1\nversion="+v+"\nmetadataSha1=[0-9a-f]{40}\ncontractId=[0-9a-f]{64}\nverdict=no\nreason=[ -~]{1,120}\n")&&f.length()<=512,"admission file "+f);check(fails(()->run(q("game.install","version",v))).startsWith("This version can not start here. "),"install "+v);check(!Files.exists(Places.version25(v).resolve("client.jar")),"nothing downloaded");}
        asked.clear();for(String v:new String[]{"26.4","1.20.1","1.8.9","26.3"})check(say(q("game.check","version",v)).startsWith("Yes. Works"),v);check(asked.isEmpty(),"known versions ask nobody");check(say(q("game.check","version","1.12.2")).startsWith("No. "),"1.12.2");fails(()->run(q("game.check","version","99.9")));fails(()->run(q("game.check","version","../x")));
        // A version file that Mojang replaced is judged again.
        Map<String,Object>fixed=game("27.1",25,client("27.1",25,null),libraries25(),"42");version("27.1","release","2027-04-01T10:00:00+00:00",fixed);run(q("catalog"));same(status("27.1"),"check","replaced file");check(say(q("game.check","version","27.1")).startsWith("Yes"),"27.1 again");
        // The game file uses something this package does not have: seen before the rest is downloaded.
        check(say(q("game.check","version","27.5")).startsWith("Yes"),"27.5 looks good from outside");asked.clear();String why=fails(()->run(q("game.install","version","27.5")));check(why.contains("system part"),why);same(status("27.5"),"no","27.5");check(!Files.exists(Places.version25("27.5").resolve("client.jar"))&&!Files.exists(Places.version25("27.5").resolve("game25-receipt.ini")),"cleaned");check(asked.stream().noneMatch(u->u.contains("libraries.minecraft.net")),"no libraries");
        // A name can never leave the folder.
        check(!Places.valid25("../../x")&&!Places.valid25("26..4")&&!Places.valid25("a/b"),"names");
        owner(false);check(fails(()->run(q("game.install","version","26.4.1"))).startsWith("Sign in"),"owner");owner(true);
        Path receipt=Places.version25("26.4.1").resolve("game25-receipt.ini");cuts("26.4.1",receipt);
        List<String>r=Files.readAllLines(receipt);same(r.get(1),"version=26.4.1","receipt");check(r.contains("versionType=release")&&r.contains("assetIndex=40"),"receipt");long inputs=r.stream().filter(l->l.startsWith("input=")).count(),path=r.stream().filter(l->l.startsWith("classpath=")).count();same(inputs,5L,"client, sdl, stb, plain, index");same(path,6L,"with two PS4 libraries");check(r.contains("classpath=/app0/game263/lwjgl-orbis-game-3.4.3.jar"),"PS4 LWJGL");
        for(String l:r)if(l.startsWith("input=")){String[]p=l.substring(6).split(":",3);byte[]b=Files.readAllBytes(Path.of(p[2]));check(b.length==Long.parseLong(p[0])&&sha(b,"SHA-256").equals(p[1]),"input "+l);}
        check(Files.readString(admission("26.4.1")).contains("verdict=same\n"),"admitted");check(Json.text(row("26.4.1"),"description","").startsWith("New. Same parts as 26.4."),"shown");asked.clear();same(say(q("game.install","version","26.4.1")),"Ready","again");check(asked.isEmpty(),"nothing to download");
        // A new AliLauncher: its contract is another one, so versions are checked again. The files are still there.
        contract("2");same(status("26.4.1"),"check","after an update");asked.clear();check(say(q("game.check","version","26.4.1")).startsWith("Yes. New. Same parts"),"both stages");check(Files.readString(admission("26.4.1")).contains("verdict=same\n"),"admitted again");check(asked.stream().noneMatch(u->u.contains("/client.jar")),"no second download");
        // The next AliLauncher says no to a version that is installed: its files stay.
        contract("3");Path provided=app.resolve("game25/provided-classes.txt");Files.writeString(provided,Files.readString(provided).replace("java/util/Random\n",""));check(say(q("game.check","version","26.4.1")).startsWith("No. "),"now no");check(Files.exists(receipt)&&Files.exists(Places.version25("26.4.1").resolve("client.jar")),"files of an installed version stay");
        contract("1");run(q("game.check","version","26.4.1"));same(say(q("game.install","version","26.4.1")),"Ready","back");
        // Without a contract nothing new can be judged, and the rest of the list still works.
        Files.move(app.resolve("game25/contract.json"),app.resolve("game25/away"));same(status("26.4.1"),"no","no contract");same(status("26.4"),"ready","26.4 without contract");fails(()->run(q("game.install","version","26.4.1")));Files.move(app.resolve("game25/away"),app.resolve("game25/contract.json"));
        asked.clear();for(String v:new String[]{"1.20.1","1.8.9","26.3"})same(say(q("game.install","version",v)),"Ready",v);check(asked.isEmpty(),"handled at sign-in");check(fails(()->run(q("game.install","version","1.12.2"))).contains("old graphics library"),"1.12.2");
    }
    static void owner(boolean yes){VersionCatalog.owned=()->yes;}
    /** Cancels an install at every single request, one after the other. Each time nothing counts as installed, and what
     * was downloaded is kept. */
    static void cuts(String version,Path done)throws Exception{
        Set<String>complete=new HashSet<>();
        for(int cut=0;;cut++){int[]n={0};int at=cut;asked.clear();check(cut<200,"never ends");boolean metadata=false;
            hook=u->{if(++n[0]==at+1)cancel();};boolean ended=false;try{run(q("game.install","version",version));ended=true;}catch(Stopped s){same(s.code,"cancelled","cancel");}catch(IOException e){throw new AssertionError("cut "+at+" "+e,e);}
            hook=u->{};for(String u:asked)if(!u.equals(MANIFEST)&&!u.endsWith(".json")&&asked.indexOf(u)<asked.size()-1)check(complete.add(u),"downloaded twice "+u);
            check(Files.exists(done)==ended,"cut "+cut+(ended?" ended without":" left")+" "+done.getFileName());if(ended)break;
            if(asked.isEmpty())throw new AssertionError("cut without a request");
        }
        check(complete.size()>8,"cuts "+complete.size());
    }

    // Java 17 games

    static void generic()throws Exception{
        List<Object>l=new ArrayList<>();for(int n=0;n<16;n++)l.add(lib("org.example:lib"+n+":1."+n,utf("library "+n)));l.add(lib("org.lwjgl:lwjgl:3.3.1",utf("lwjgl")));l.add(lib("org.lwjgl:lwjgl:3.3.1:natives-linux",utf("native")));l.add(lib("com.mojang:text2speech:1:natives-linux",utf("t")));l.add(lib("io.netty:netty-epoll:4:linux-x86_64",utf("epoll")));l.add(lib("ca.example:mac:1",utf("mac"),"rules",Arrays.asList(Json.map("action","allow","os",Json.map("name","osx")))));
        l.add(Json.map("name","old:natives:1","natives",Json.map("linux","x"),"downloads",Json.map("classifiers",Json.map())));
        byte[]jar=client("1.20.4",17,null);Map<String,Object>json=game("1.20.4",17,jar,l,"12");version("1.20.4","release","2023-12-07T12:56:20+00:00",json);String pinned=sha(utf(Json.encode(json)),"SHA-1");
        Map<String,Object>four=game("1.19.4",17,client("1.19.4",17,null),l,"5");version("1.19.4","release","2023-03-14T12:56:18+00:00",four);
        Files.writeString(app.resolve("runtime/generic17/versions.ini"),"# test\n1.20.4 experimental "+pinned+" 12 fabric\n1.19.4 stable "+sha(utf(Json.encode(four)),"SHA-1")+" 5 fabric\n1.17 stable "+pinned+" 12 fabric\n1.13.2 experimental "+pinned+" 12 vanilla\nbroken line\n1.20.1 stable "+pinned+" 5 fabric\n1.12 stable nothex 5 fabric\n");run(q("catalog"));
        same(Places.generic17().keySet(),new LinkedHashSet<>(Arrays.asList("1.20.4","1.19.4","1.17","1.13.2")),"list");
        // An asset that 26.x already downloaded is not downloaded again.
        byte[]shared=utf("asset 3");String h=sha(shared,"SHA-1");Path there=Places.ASSETS25.resolve("objects/"+h.substring(0,2)+"/"+h);check(Files.exists(there),"asset of 26.4.1");String url="https://resources.download.minecraft.net/"+h.substring(0,2)+"/"+h;byte[]keep=net.remove(url);
        Path ready=root.resolve("shared/generic17/1.20.4/ready.ini");for(int n=0;n<12;n++){byte[]b=utf("asset "+n+(n>9?"1.20.4":""));Files.deleteIfExists(Places.ASSETS25.resolve("objects/"+sha(b,"SHA-1").substring(0,2)+"/"+(n==3?"none":sha(b,"SHA-1"))));}
        cuts("1.20.4",ready);net.put(url,keep);
        same(Files.readString(ready),"schema=1\nversion=1.20.4\n","ready.ini");Map<String,Object>m=Json.object(Json.parse(Files.readString(ready.resolveSibling("installed.json"))));same(Json.array(m.get("libraries")).size(),17,"libraries");same(Json.array(m.get("files")).size(),19,"files");same(Json.text(m,"metadataSha1",""),pinned,"metadata");same(sha(Files.readAllBytes(ready.resolveSibling("version.json")),"SHA-1"),pinned,"version.json");
        check(!Json.encode(m).contains("lwjgl")&&!Json.encode(m).contains("natives")&&!Json.encode(m).contains("mac")&&Json.encode(m).contains("linux-x86_64"),"which libraries");
        for(Object o:Json.array(m.get("files"))){Map<String,Object>f=Json.object(o);byte[]b=Files.readAllBytes(root.resolve(Json.text(f,"path","")));check(b.length==Json.number(f,"size",0)&&sha(b,"SHA-256").equals(Json.text(f,"sha256",""))&&sha(b,"SHA-1").equals(Json.text(f,"sha1","")),"file");}
        asked.clear();same(say(q("game.install","version","1.20.4")),"Ready","again");check(asked.isEmpty(),"nothing to do");
        // A damaged file: the version is not ready until it was downloaded again.
        Files.write(ready.resolveSibling("client.jar"),new byte[3]);offline=true;check(fails(()->run(q("game.install","version","1.20.4"))).contains("dns"),"offline repair");check(!Files.exists(ready),"not playable");offline=false;same(say(q("game.install","version","1.20.4")),"Ready","repaired");check(Files.size(ready.resolveSibling("client.jar"))>3,"client");
        // Damage that keeps the size: the game program refuses such a file, so "Fix game files" must find it.
        Path broken=ready.resolveSibling("client.jar");byte[]whole=Files.readAllBytes(broken),bad=whole.clone();bad[bad.length/2]^=1;Files.write(broken,bad);same(say(q("game.install","version","1.20.4")),"Ready","same size");check(Arrays.equals(Files.readAllBytes(broken),whole),"repaired content");
        // Mojang no longer has the tested version file. The game program accepts no other one, so nothing is installed.
        Files.delete(ready);String pin="https://piston-meta.mojang.com/v1/packages/"+pinned+"/1.20.4.json";byte[]was=net.remove(pin);Files.deleteIfExists(root.resolve("cache/objects/sha1-"+pinned));
        Map<String,Object>other=game("1.20.4",17,jar,l,"12");other.put("time","later");version("1.20.4","release","2023-12-07T12:56:20+00:00",other);net.remove(pin);check(fails(()->run(q("game.install","version","1.20.4"))).contains("newer AliLauncher"),"present file");
        other.put("mainClass","x.Y");version("1.20.4","release","2023-12-07T12:56:20+00:00",other);check(fails(()->run(q("game.install","version","1.20.4"))).contains("newer AliLauncher"),"another game");check(!Files.exists(ready),"not ready");
        net.put(pin,was);version("1.20.4","release","2023-12-07T12:56:20+00:00",json);same(say(q("game.install","version","1.20.4")),"Ready","tested file back");
        // 1.20.1 checks its own asset list 5.
        Files.createDirectories(root.resolve("shared/1.20.1"));Files.writeString(root.resolve("shared/1.20.1/installed.json"),"{}");byte[]five=utf(Json.encode(Json.map("objects",Json.map())));Files.write(root.resolve("shared/assets/indexes/5.json"),five);same(say(q("game.install","version","1.19.4")),"Ready","1.19.4");check(Arrays.equals(Files.readAllBytes(root.resolve("shared/assets/indexes/5.json")),five),"list 5 of 1.20.1 untouched");
        check(fails(()->run(q("game.install","version","1.18.2"))).contains("can not start here"),"not in the list");
    }

    // Automatic mods

    static int published;
    static byte[]mod(String id,String version,Object depends,Object...more)throws Exception{Map<String,Object>m=Json.map("schemaVersion",1,"id",id,"version",version,"description","two\tlines");if(depends!=null)m.put("depends",depends);List<Object>files=new ArrayList<>(),jars=new ArrayList<>();
        for(int i=0;i<more.length;i+=2){String k=(String)more[i];if(k.endsWith(".jar")){jars.add(Json.map("file",k));files.add(k);files.add(more[i+1]);}else if(more[i+1] instanceof byte[]){files.add(k);files.add(more[i+1]);}else m.put(k,more[i+1]);}if(!jars.isEmpty())m.put("jars",jars);files.add(0,utf(Json.encode(m).replace("\\t","\t")));files.add(0,"fabric.mod.json");return zip(files.toArray());}
    static final Map<String,List<Object>>shop=new HashMap<>();
    static void offer(String project,String name,String type,byte[]jar,String...games)throws Exception{String url="https://cdn.modrinth.com/data/"+project+"/"+(++published)+"/"+name.replace(" ","%20");net.put(url,jar);
        shop.computeIfAbsent(project,k->new ArrayList<>()).add(Json.map("id","v"+published,"project_id",project,"version_number",name,"version_type",type,"date_published",String.format("2026-01-01T00:%02d:%02d.0Z",published/60,published%60),"game_versions",Arrays.asList((Object[])games),"loaders",Arrays.asList("fabric","quilt"),"files",Arrays.asList(Json.map("filename",name,"url",url,"primary",true,"size",jar.length,"hashes",Json.map("sha512",sha(jar,"SHA-512"))))));}
    static void open()throws Exception{
        net.keySet().removeIf(u->u.startsWith(MODRINTH));List<List<String>>wanted=new ArrayList<>();for(String v:new String[]{"26.4","26.4.1","26.5","1.20.4","1.19.4","1.17","26.4.1-rc-3"}){wanted.add(Arrays.asList(v));wanted.add(AutoMods.line(v));}
        for(String p:new String[]{AutoMods.SODIUM,AutoMods.CONTROLIFY,AutoMods.MIDNIGHT,AutoMods.LAMBDA,AutoMods.FABRIC_API,AutoMods.YACL,AutoMods.MIDNIGHTLIB})for(List<String>games:wanted)if(!games.isEmpty()){List<Object>hits=new ArrayList<>();for(Object o:shop.getOrDefault(p,new ArrayList<>()))if(!Collections.disjoint(Json.array(Json.object(o).get("game_versions")),games))hits.add(o);
            net.put(MODRINTH+"/project/"+p+"/version?loaders="+enc("[\"fabric\"]")+"&game_versions="+enc(Json.encode(games))+"&include_changelog=false",utf(Json.encode(hits)));}
    }
    static Path game(String id,String mc,String route)throws Exception{Path p=root.resolve("instances/"+id);for(String d:new String[]{"saves","mods","config","resourcepacks","shaderpacks"})Files.createDirectories(p.resolve("game/"+d));
        Files.writeString(p.resolve("instance.ini"),"schema=2\nid="+id+"\nname="+id+"\nminecraft="+mc+"\nloader=vanilla\nheapMiB=2048\nlastPlayed=5\nfabricLoader=\ntemplate=vanilla\ngameMode=auto\ncompatibility=experimental\n");if(!route.isEmpty())Files.writeString(p.resolve(route+"-instance.ini"),Places.marker(route,mc));return p;}
    static Set<String>mods(Path p)throws Exception{Set<String>r=new TreeSet<>();try(DirectoryStream<Path>d=Files.newDirectoryStream(p.resolve("game/mods"))){for(Path f:d)if(!f.getFileName().toString().startsWith("."))r.add(f.getFileName().toString());}return r;}
    static Set<String>set(String...s){return new TreeSet<>(Arrays.asList(s));}
    static Properties ini(Path p)throws Exception{Properties r=new Properties();r.load(new StringReader(Files.readString(p.resolve("auto-mods.ini"))));return r;}
    static void edit(Path p,String...kv)throws Exception{Properties r=ini(p);for(int i=0;i<kv.length;i+=2)r.setProperty(kv[i],kv[i+1]);Files.writeString(p.resolve("auto-mods.ini"),AutoMods.text(r));}
    static String auto(Path p)throws Exception{return say(q("mods.auto","instanceId",p.getFileName().toString(),"quiet",true));}
    static void whole(Path p)throws Exception{List<AutoMods.Entry>set=AutoMods.parse(ini(p).getProperty("mods"));for(AutoMods.Entry e:set)check(AutoMods.intact(p.resolve("game/mods"),e),"file of the list "+e);check(!Files.exists(p.resolve("game/mods.staging"))&&!Files.exists(p.resolve("mods-transaction.json"))&&!Files.exists(p.resolve("auto-mods.next")),"finished");}
    /** The real game side: a start of this game. ok: it was played long enough; otherwise it crashed. */
    static void play(Path p,String mc,boolean ok)throws Exception{Class<?>c=Class.forName("org.ps4java.generic.GenericMods");var make=c.getDeclaredConstructor(Path.class,String.class);make.setAccessible(true);Object g=make.newInstance(p.resolve("game"),mc);
        var prepare=c.getDeclaredMethod("prepare",boolean.class);prepare.setAccessible(true);check((Boolean)prepare.invoke(g,true),"Fabric start");var started=c.getDeclaredMethod("started");started.setAccessible(true);started.invoke(g);if(ok){var proven=c.getDeclaredMethod("proven",String.class);proven.setAccessible(true);proven.invoke(g,"test");}}
    static Object d(Object...kv){return Json.map(kv);}

    static void automatic()throws Exception{
        byte[]api=mod("fabric-api","0.97.3+1.20.4",d("minecraft",">=1.20.3 <1.20.5","java",">=17","fabricloader",">=0.15"),"provides",Arrays.asList("fabric"),"META-INF/jars/r.jar",mod("fabric-resource-loader-v0","1.0",null));
        byte[]nested=mod("yet-another-config-lib","2.5.1",null),yacl=mod("yet_another_config_lib_v3","3.6.6+1.20.4-fabric",d("fabric-api","*","minecraft","~1.20.3"),"META-INF/jars/old.jar",nested);
        offer(AutoMods.FABRIC_API,"fabric-api-0.97.3+1.20.4.jar","release",api,"1.20.4");offer(AutoMods.YACL,"yacl-3.6.6+1.20.4.jar","release",yacl,"1.20.4");
        offer(AutoMods.SODIUM,"sodium-fabric-0.5.7+mc1.20.4.jar","release",mod("sodium","0.5.7+mc1.20.4",d("minecraft",Arrays.asList("1.20.3","1.20.4"),"fabricloader",">=0.12.0")),"1.20.4");
        offer(AutoMods.SODIUM,"sodium-fabric-0.5.8+mc1.20.4.jar","release",mod("sodium","0.5.8+mc1.20.4",d("minecraft",Arrays.asList("1.20.3","1.20.4"),"fabric-resource-loader-v0","*")),"1.20.4");
        // Newer, but: an alpha, a beta beside releases, for another loader, with an unknown library.
        offer(AutoMods.SODIUM,"sodium-9.0.jar","alpha",mod("sodium","9.0",null),"1.20.4");offer(AutoMods.SODIUM,"sodium-8.0.jar","beta",mod("sodium","8.0",null),"1.20.4");offer(AutoMods.SODIUM,"sodium-7.0.jar","release",mod("sodium","7.0",d("fabricloader",">=99")),"1.20.4");offer(AutoMods.SODIUM,"sodium-6.0.jar","release",mod("sodium","6.0",d("strange-library","*")),"1.20.4");offer(AutoMods.SODIUM,"sodium-5.0.jar","release",mod("sodium","5.0",null,"x/y.dll",utf("x")),"1.20.4");
        offer(AutoMods.CONTROLIFY,"controlify 2.1.2 (1.20.4).jar","release",mod("controlify","2.1.2+1.20.4",d("yet-another-config-lib","^2.4.0","fabric-api",">=0.96","minecraft","~1.20.4"),"natives/hid.dll",utf("x"),"SDL2.so",utf("y")),"1.20.4");open();
        Path p=game("i-a","1.20.4","port17");offline=true;String t=auto(p);check(t.startsWith("No internet"),t);Properties i=ini(p);check(i.getProperty("state").equals("none")&&i.getProperty("missing").equals("sodium,controller")&&i.getProperty("mods").isEmpty()&&i.getProperty("lastCheck").equals("0"),"offline first");check(fails(()->auto(p)).contains("dns"),"offline later");offline=false;
        t=auto(p);same(t,"Added: Sodium 0.5.8 and Controlify 2.1.2.","first set");same(mods(p),set("sodium-fabric-0.5.8+mc1.20.4.jar","controlify-2.1.2+1.20.4.jar","yacl-3.6.6+1.20.4.jar","fabric-api-0.97.3+1.20.4.jar"),"files");i=ini(p);whole(p);
        same(i.getProperty("state"),"candidate","state");same(i.getProperty("missing"),"","missing");same(i.getProperty("good"),"","good");check(Long.parseLong(i.getProperty("lastCheck"))>1700000000L,"lastCheck");check(Files.readString(p.resolve("auto-mods.ini")).startsWith("schema=1\nmode=auto\nminecraft=1.20.4\nstate=candidate\nmods="),"plain file");check(!Files.exists(p.resolve("game/config/sodium-options.json")),"this Sodium has no options that are known");
        // The same again: nothing is downloaded, nothing is changed.
        String before=Files.readString(p.resolve("auto-mods.ini")).replaceFirst("lastCheck=.*","");asked.clear();same(auto(p),"The mods of this game are up to date.","again");same(Files.readString(p.resolve("auto-mods.ini")).replaceFirst("lastCheck=.*",""),before,"list");check(asked.stream().noneMatch(u->u.contains("cdn.modrinth.com")),"cached");
        play(p,"1.20.4",true);same(ini(p).getProperty("state"),"good","the game liked it");String good=ini(p).getProperty("good");same(good,ini(p).getProperty("mods"),"good");
        // Only a library is newer: no change. Then Sodium is newer.
        offer(AutoMods.FABRIC_API,"fabric-api-0.98.0+1.20.4.jar","release",mod("fabric-api","0.98.0+1.20.4",null,"META-INF/jars/r.jar",mod("fabric-resource-loader-v0","1.1",null)),"1.20.4");open();auto(p);check(mods(p).contains("fabric-api-0.97.3+1.20.4.jar"),"library alone");
        offer(AutoMods.SODIUM,"sodium-fabric-0.5.9+mc1.20.4.jar","release",mod("sodium","0.5.9+mc1.20.4",d("minecraft","1.20.4")),"1.20.4");open();edit(p,"future","kept");
        // Cancel and power cuts while it changes.
        for(String stop:new String[]{"sodium-fabric-0.5.9"}){before=Files.readString(p.resolve("auto-mods.ini"));Set<String>files=mods(p);hook=u->{if(u.contains(stop))cancel();};try{auto(p);throw new AssertionError("not stopped");}catch(Stopped s){}hook=u->{};same(Files.readString(p.resolve("auto-mods.ini")),before,"list after cancel");same(mods(p),files,"files after cancel");}
        Path shadow=top.resolve("shadow");copyTree(p,shadow);
        same(auto(p),"Updated: Sodium 0.5.9 and Controlify 2.1.2.","update");i=ini(p);whole(p);same(i.getProperty("state"),"candidate","new set");same(i.getProperty("good"),good,"good set is remembered");same(i.getProperty("future"),"kept","unknown keys");check(!mods(p).contains("sodium-fabric-0.5.8+mc1.20.4.jar")&&mods(p).contains("fabric-api-0.98.0+1.20.4.jar"),"replaced "+mods(p));
        // Power cut after the new folder but before its list; and before the new folder.
        String newer=Files.readString(p.resolve("auto-mods.ini"));Files.writeString(p.resolve("auto-mods.next"),newer);Files.copy(shadow.resolve("auto-mods.ini"),p.resolve("auto-mods.ini"),StandardCopyOption.REPLACE_EXISTING);same(auto(p),"The mods of this game are up to date.","list comes after");same(ini(p).getProperty("mods"),AutoMods.text(AutoMods.parse(i.getProperty("mods"))),"the new list");whole(p);
        Path q=root.resolve("instances/i-b");copyTree(shadow,q);Files.writeString(q.resolve("instance.ini"),Files.readString(q.resolve("instance.ini")).replace("id=i-a","id=i-b"));Files.writeString(q.resolve("auto-mods.next"),newer);check(auto(q).startsWith("Updated"),"cut before");whole(q);check(!words(q).contains("sodium"),"not seen as removed");
        // The new set crashes twice: the game goes back, and the launcher does not bring it again.
        play(p,"1.20.4",false);play(p,"1.20.4",false);play(p,"1.20.4",true);i=ini(p);same(i.getProperty("mods"),good,"rolled back");check(!i.getProperty("blocked").isEmpty(),"blocked");same(auto(p),"The mods of this game are up to date.","blocked set");same(ini(p).getProperty("mods"),good,"still the good set");whole(p);
        offer(AutoMods.SODIUM,"sodium-fabric-0.5.10+mc1.20.4.jar","release",mod("sodium","0.5.10+mc1.20.4",d("minecraft","1.20.4")),"1.20.4");open();check(auto(p).startsWith("Updated: Sodium 0.5.10"),"a newer one is tried");
        // The player's own decisions.
        Path c=game("i-c","1.20.4","port17");auto(c);play(c,"1.20.4",true);Path cm=c.resolve("game/mods");Files.delete(cm.resolve("sodium-fabric-0.5.10+mc1.20.4.jar"));t=auto(c);same(words(c),set("sodium"),"removed "+t);check(mods(c).stream().noneMatch(f->f.startsWith("sodium")),"stays away");offer(AutoMods.SODIUM,"sodium-fabric-0.5.11+mc1.20.4.jar","release",mod("sodium","0.5.11+mc1.20.4",d("minecraft","1.20.4")),"1.20.4");open();auto(c);check(mods(c).stream().noneMatch(f->f.startsWith("sodium")),"also a newer one");same(ini(c).getProperty("missing"),"","not missing");
        Path ctrl=cm.resolve("controlify-2.1.2+1.20.4.jar");Files.move(ctrl,cm.resolve("controlify-2.1.2+1.20.4.jar.disabled"));auto(c);same(words(c),set("sodium","controlify"),"turned off");check(mods(c).contains("controlify-2.1.2+1.20.4.jar.disabled")&&!mods(c).contains("controlify-2.1.2+1.20.4.jar"),"stays off");
        same(say(q("mods.auto.mode","instanceId","i-c","mode","keep")),"Off. The mods stay as they are now.","keep");asked.clear();check(auto(c).startsWith("Updates are off")&&asked.isEmpty(),"keep asks nobody");say(q("mods.auto.mode","instanceId","i-c","mode","auto"));same(words(c),set(),"asked for again");check(ini(c).getProperty("missing").contains("sodium"),"missing again");Files.delete(cm.resolve("controlify-2.1.2+1.20.4.jar.disabled"));check(auto(c).contains("Sodium 0.5.11"),"back");check(mods(c).contains("controlify-2.1.2+1.20.4.jar"),"both back "+mods(c));fails(()->run(q("mods.auto.mode","instanceId","i-c","mode","x")));
        byte[]own=mod("sodium","0.5.8+own",null);Files.write(cm.resolve("sodium-fabric-0.5.11+mc1.20.4.jar"),own);offer(AutoMods.SODIUM,"sodium-fabric-0.5.12+mc1.20.4.jar","release",mod("sodium","0.5.12+mc1.20.4",d("minecraft","1.20.4")),"1.20.4");open();auto(c);check(Arrays.equals(Files.readAllBytes(cm.resolve("sodium-fabric-0.5.11+mc1.20.4.jar")),own)&&!mods(c).contains("sodium-fabric-0.5.12+mc1.20.4.jar"),"replaced by the player");
        // A mod of the player that needs the old Sodium keeps it.
        Path e=game("i-e","1.20.4","port17");auto(e);same(mods(e).stream().filter(f->f.startsWith("sodium")).findFirst().get(),"sodium-fabric-0.5.12+mc1.20.4.jar","newest");Files.write(e.resolve("game/mods/mine.jar"),mod("mine","1",d("sodium","0.5.12")));offer(AutoMods.SODIUM,"sodium-fabric-0.5.13+mc1.20.4.jar","release",mod("sodium","0.5.13+mc1.20.4",d("minecraft","1.20.4")),"1.20.4");open();auto(e);check(mods(e).contains("sodium-fabric-0.5.12+mc1.20.4.jar")&&mods(e).contains("mine.jar"),"kept for the player's mod "+mods(e));Files.delete(e.resolve("game/mods/mine.jar"));auto(e);check(mods(e).contains("sodium-fabric-0.5.13+mc1.20.4.jar"),"then updated");
        // The newest pair is blocked in a new game: one of the two alone.
        Path f=game("i-f","1.20.4","port17");auto(f);play(f,"1.20.4",false);play(f,"1.20.4",false);var gm=ini(f);edit(f,"fails","2");Files.writeString(f.resolve("auto-mods.ini"),AutoMods.text(gm).replace("state=candidate","state=none").replaceFirst("mods=.*","mods=").replaceFirst("blocked=.*","blocked="+AutoMods.hash(AutoMods.parse(gm.getProperty("mods")))));for(String n:mods(f))Files.delete(f.resolve("game/mods/"+n));t=auto(f);check(t.startsWith("Added: Sodium 0.5.13."),t);check(mods(f).stream().noneMatch(n->n.startsWith("controlify")),"Sodium alone "+mods(f));same(ini(f).getProperty("missing"),"controller","controller missing");
        // Not for these games.
        Path g=game("i-g","1.20.1","");asked.clear();check(auto(g).contains("keeps the mods"),"1.20.1");Files.writeString(game("i-h","1.20.4","port17").resolve("game/alilauncher-vanilla.txt"),"");check(auto(root.resolve("instances/i-h")).contains("without mods"),"vanilla");check(auto(game("i-i","1.13.2","port17")).contains("without mods"),"1.13.2");for(String n:new String[]{"i-g","i-h","i-i"})check(!Files.exists(root.resolve("instances/"+n+"/auto-mods.ini")),n);check(asked.isEmpty(),"nobody asked");
        Files.writeString(root.resolve("active.lock"),"");fails(()->auto(p));fails(()->say(q("mods.auto.mode","instanceId","i-a","mode","keep")));Files.delete(root.resolve("active.lock"));
        Files.writeString(g.resolveSibling("i-h").resolve("auto-mods.ini"),"schema=1\nminecraft=1.20.4\nmods=../evil.jar:"+"0".repeat(64)+":x1\n");Files.delete(root.resolve("instances/i-h/game/alilauncher-vanilla.txt"));check(fails(()->auto(root.resolve("instances/i-h"))).contains("damaged"),"damaged list");
        // Nothing is out: the game still works, and the launcher says so.
        Path n=game("i-n","1.17","port17");t=auto(n);check(t.contains("not out for 1.17 yet"),t);same(ini(n).getProperty("state"),"none","none");
        link();settings();backups(p);
    }
    static Set<String>words(Path p)throws Exception{return new TreeSet<>(AutoMods.words(ini(p).getProperty("removed")));}

    /** 26.x: Controlify only when the controller link of the package fits it. */
    static void link()throws Exception{
        byte[]api=user(null),apiJar=zip("dev/isxander/sdl/Api.class",api),otherApi=zip("dev/isxander/sdl/Api.class",user("java/util/Vecto0"));String e="META-INF/embeddedJars/sdl-api-1.jar";
        offer(AutoMods.SODIUM,"sodium-26.4.jar","release",mod("sodium","0.9.4+mc26.4",d("minecraft","26.4.x","java",">=25")),"26.4");
        offer(AutoMods.CONTROLIFY,"controlify-4.1.0.jar","release",mod("controlify","4.1.0",d("minecraft",">=26.4 <26.6"),"a/Uses.class",api,e.replace(".jar",".zip"),apiJar),"26.4");
        shop.get(AutoMods.CONTROLIFY).clear();offer(AutoMods.CONTROLIFY,"controlify-4.1.0.jar","release",sdl("4.1.0",api,apiJar),"26.4","26.5");offer(AutoMods.CONTROLIFY,"controlify-4.2.0.jar","release",sdl("4.2.0",api,otherApi),"26.4","26.5");offer(AutoMods.CONTROLIFY,"controlify-4.3.0.jar","release",sdl("4.3.0",user("java/util/Vecto0"),null),"26.4");open();
        Path p=game("i-64","26.4","port25");same(auto(p),"Added: Sodium 0.9.4 and Controlify 4.1.0.","gate");whole(p);check(!Files.exists(p.resolve("game/config/sodium-options.json")),"26.x settings are the game side's");
        // For 26.4.1 nothing is listed yet. The mods of 26.4 are used because they say themselves that they fit.
        Path q=game("i-641","26.4.1","port25");same(auto(q),"Added: Sodium 0.9.4 and Controlify 4.1.0.","same line");
        Path r=game("i-65","26.5","port25");String t=auto(r);check(t.contains("not out for 26.5 yet")&&mods(r).isEmpty(),"26.5 "+t);
        Path old=game("i-old","26.4","port25");Files.writeString(old.resolve("game/mods/.alilauncher-fabric26-seeded-v2"),"schema=2\n");check(auto(old).startsWith("Start this game once"),"played before 2.71");check(!Files.exists(old.resolve("auto-mods.ini"))&&mods(old).isEmpty(),"untouched");
    }
    static byte[]sdl(String version,byte[]loader,byte[]api)throws Exception{Map<String,Object>m=Json.map("schemaVersion",1,"id","controlify","version",version,"depends",d("minecraft",">=26.4 <26.6"));return api==null?zip("fabric.mod.json",utf(Json.encode(m)),"a/Uses.class",loader):zip("fabric.mod.json",utf(Json.encode(m)),"a/Uses.class",loader,"META-INF/embeddedJars/sdl-api-1.jar",api,"win/SDL3.dll",utf("x"));}

    static void settings()throws Exception{
        shop.get(AutoMods.SODIUM).clear();byte[]opt;try(InputStream in=New271.class.getResourceAsStream("SodiumGameOptions.class")){opt=in.readAllBytes();}
        byte[]alloc;try(InputStream in=New271.class.getResourceAsStream("SodiumGameOptions$ArenaMemoryAllocator.class")){alloc=in.readAllBytes();}
        offer(AutoMods.SODIUM,"sodium-1.19.4.jar","release",mod("sodium","0.4.10",null,"me/SodiumGameOptions.class",opt,"me/SodiumGameOptions$ArenaMemoryAllocator.class",alloc),"1.19.4");open();
        Path p=game("i-s","1.19.4","port17");auto(p);Path file=p.resolve("game/config/sodium-options.json");Map<String,Object>m=Json.object(Json.parse(Files.readString(file)));same(Json.number(Json.object(m.get("performance")),"chunk_builder_threads",0),2L,"threads");same(Json.text(Json.object(m.get("advanced")),"arena_memory_allocator",""),"SWAP","allocator");
        Path q=game("i-t","1.19.4","port17");Files.writeString(q.resolve("game/config/sodium-options.json"),"{\"mine\":1}");auto(q);same(Files.readString(q.resolve("game/config/sodium-options.json")),"{\"mine\":1}","the player's settings");
    }

    static void backups(Path p)throws Exception{
        play(p,"1.20.4",true);Files.writeString(p.resolve("game/saves/note.txt"),"world");Map<String,Object>b=run(q("instance.backup","instanceId","i-a"));String archive=Json.text(b,"path","");
        run(q("instance.import","archivePath",archive,"instanceId","i-back","name","Back"));Path back=root.resolve("instances/i-back");same(Files.readString(back.resolve("port17-instance.ini")),"schema=1\nminecraft=1.20.4\nnativeJava=17\nfreshProfile=true\n","marker");same(ini(back).getProperty("mods"),ini(p).getProperty("mods"),"list");same(ini(back).getProperty("state"),"good","state");for(AutoMods.Entry e:AutoMods.parse(ini(back).getProperty("good")))check(AutoMods.intact(back.resolve("auto-mods-good"),e),"good copies");same(auto(back),"The mods of this game are up to date.","goes on");same(Files.readString(back.resolve("game/saves/note.txt")),"world","world");check(Files.readString(back.resolve("instance.ini")).contains("compatibility=experimental\n"),"playable");
        // A backup of a version that nobody can start comes back with its worlds and without a start mark.
        Path o=game("i-o","1.16","");run(q("instance.import","archivePath",Json.text(run(q("instance.backup","instanceId","i-o")),"path",""),"instanceId","i-o2","name","O"));try(DirectoryStream<Path>d=Files.newDirectoryStream(root.resolve("instances/i-o2"),"port*")){check(!d.iterator().hasNext(),"no mark");}
        Path n=root.resolve("instances/i-641");run(q("instance.import","archivePath",Json.text(run(q("instance.backup","instanceId","i-641")),"path",""),"instanceId","i-6412","name","N"));same(Files.readString(root.resolve("instances/i-6412/port25-instance.ini")),"schema=1\nminecraft=26.4.1\nnativeJava=25\nfreshProfile=true\n","26.4.1");
        // Worlds: only into a game of their own version, which the game file itself names.
        Path usb=top.resolve("mnt/usb0");Files.createDirectories(usb);UsbContent u=new UsbContent(new LauncherServicesWorker(root,job,(x,y,z)->{throw new IOException("offline");}),Arrays.asList(usb));Services271.level(usb.resolve("new"),6006);Services271.level(usb.resolve("old"),3465);
        for(Object[]c:new Object[][]{{"i-a","1.20.4","new",true},{"i-a","1.20.4","old",false},{"i-641","26.4.1","new",true},{"i-641","26.4.1","old",false},{"i-o","1.16","old",false}}){Task t=()->u.importContent(q("","instanceId",c[0],"category",4,"sourcePath",usb.resolve((String)c[2]).toString(),"confirmWorldVersion",c[1]));if((Boolean)c[3])t.run();else fails(t);check(Files.exists(root.resolve("instances/"+c[0]+"/game/saves/"+c[2]+"/level.dat"))==(Boolean)c[3],c[2]+" into "+c[1]);}
    }

    public static void main(String[]args)throws Exception{
        top=Path.of(args[0]).toAbsolutePath();app=top.resolve("app0");root=top.resolve("launcher");Files.createDirectories(root.resolve("jobs"));Files.createDirectories(root.resolve("instances"));Places.APP=app;Places.PORT25=top.resolve("port25/content");Places.ASSETS25=top.resolve("port263/assets");owner(true);
        Files.createDirectories(app.resolve("runtime/generic17/fabric"));String x="a".repeat(40);Files.writeString(app.resolve("runtime/generic17/versions.ini"),"1.20.4 experimental "+x+" 12 fabric\n1.19.4 stable "+x+" 5 fabric\n");
        Files.createDirectories(app.resolve("game25/fabric/lib"));byte[]loader=mod("fabricloader","0.20.1",null,"META-INF/jars/mixinextras.jar",mod("mixinextras","0.5.5",null));Files.write(app.resolve("game25/fabric/lib/fabric-loader-0.20.1+alilauncher.1.jar"),loader);Files.write(app.resolve("runtime/generic17/fabric/fabric-loader-0.20.1+alilauncher.17.jar"),loader);
        contract("1");catalog(Path.of(args[1]));newer();generic();automatic();
        System.out.println("NEW271_PASS {\"checks\":"+checks+"}");
    }
}

/** Looks like the settings class of Sodium 0.3.4 to 0.4.10. */
final class SodiumGameOptions {
    int chunkBuilderThreads;ArenaMemoryAllocator arenaMemoryAllocator;
    enum ArenaMemoryAllocator{ASYNC,SWAP}
}
