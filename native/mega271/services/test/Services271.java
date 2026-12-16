package org.ps4java.services;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
import static org.ps4java.services.LauncherServicesWorker.*;

/** AliLauncher by AliHashemYT. 2.69: the service fixes, with made-up mods and a pretend download server on the PC. */
public final class Services271 {
    static int checks;static Path root,job;static final Map<String,byte[]>net=new HashMap<>();static LauncherServicesWorker w;
    static void check(boolean ok,String what){checks++;if(!ok)throw new AssertionError(what);}
    interface Task{void run()throws Exception;}
    static String fails(Task t)throws Exception{checks++;try{t.run();}catch(IOException e){return e.getMessage();}throw new AssertionError("accepted");}
    static byte[] jar(String id,String version,Object minecraft,boolean desktop)throws Exception{
        ByteArrayOutputStream b=new ByteArrayOutputStream();try(ZipOutputStream z=new ZipOutputStream(b)){z.putNextEntry(new ZipEntry("fabric.mod.json"));Map<String,Object>m=Json.map("schemaVersion",1,"id",id,"version",version);if(minecraft!=null)m.put("depends",Json.map("minecraft",minecraft));z.write(Json.encode(m).getBytes(StandardCharsets.UTF_8));z.closeEntry();if(desktop){z.putNextEntry(new ZipEntry("x.dll"));z.write(1);z.closeEntry();}}return b.toByteArray();
    }
    static byte[] needing(String id,String version,String other,String range)throws Exception{ByteArrayOutputStream b=new ByteArrayOutputStream();try(ZipOutputStream z=new ZipOutputStream(b)){z.putNextEntry(new ZipEntry("fabric.mod.json"));z.write(Json.encode(Json.map("schemaVersion",1,"id",id,"version",version,"depends",Json.map(other,range,"minecraft","1.20.1"))).getBytes(StandardCharsets.UTF_8));z.closeEntry();}return b.toByteArray();}
    static String sha(byte[]b,String a)throws Exception{StringBuilder s=new StringBuilder();for(byte x:java.security.MessageDigest.getInstance(a).digest(b))s.append(String.format("%02x",x&255));return s.toString();}
    static void publish(String project,String id,byte[]jar,Object...deps)throws Exception{
        String file=project+"-"+id+".jar",url="https://cdn.modrinth.com/data/"+project+"/"+file;net.put(url,jar);
        Map<String,Object>v=Json.map("id",id,"project_id",project,"name",project,"version_number","x","version_type","release","game_versions",Arrays.asList("1.20.1"),"loaders",Arrays.asList("fabric"),"dependencies",Arrays.asList(deps),"files",Arrays.asList(Json.map("filename",file,"url",url,"primary",true,"size",jar.length,"hashes",Json.map("sha512",sha(jar,"SHA-512"),"sha1",sha(jar,"SHA-1")))));
        net.put(MODRINTH+"/version/"+id,Json.encode(v).getBytes(StandardCharsets.UTF_8));
        net.put(MODRINTH+"/project/"+project+"/version?loaders="+enc("[\"fabric\"]")+"&game_versions="+enc("[\"1.20.1\"]"),Json.encode(Arrays.asList(v)).getBytes(StandardCharsets.UTF_8));
    }
    static Map<String,Object>needs(String project,String version){return version.isEmpty()?Json.map("dependency_type","required","project_id",project):Json.map("dependency_type","required","project_id",project,"version_id",version);}
    static Path game(String id,String mc,String loader,String template)throws Exception{Path p=root.resolve("instances/"+id);for(String d:new String[]{"saves","mods","config","resourcepacks","shaderpacks"})Files.createDirectories(p.resolve("game/"+d));
        Files.writeString(p.resolve("instance.ini"),"schema=2\nid="+id+"\nname=My "+mc+" game\nminecraft="+mc+"\nloader="+loader+"\nheapMiB=1536\nlastPlayed=5\nfabricLoader="+(loader.equals("fabric")?"0.16.14":"")+"\ntemplate="+template+"\ngameMode=auto\ncompatibility=experimental\n"+(loader.equals("forge")?"forgeLoader=11.15.1.2318\n":""));return p;}
    static Map<String,Object>q(String action,Object...a){Map<String,Object>m=Json.map("action",action);for(int i=0;i<a.length;i+=2)m.put((String)a[i],a[i+1]);return m;}
    static Set<String>files(Path mods)throws Exception{Set<String>r=new TreeSet<>();try(DirectoryStream<Path>d=Files.newDirectoryStream(mods)){for(Path p:d)if(!p.getFileName().toString().startsWith("."))r.add(p.getFileName().toString());}return r;}
    static void level(Path world,int version)throws Exception{Files.createDirectories(world);try(DataOutputStream o=new DataOutputStream(new GZIPOutputStream(Files.newOutputStream(world.resolve("level.dat"))))){o.writeByte(10);o.writeUTF("");o.writeByte(10);o.writeUTF("Data");o.writeByte(3);o.writeUTF("version");o.writeInt(19133);o.writeByte(3);o.writeUTF("DataVersion");o.writeInt(version);o.writeByte(0);o.writeByte(0);}}

    public static void main(String[]args)throws Exception{
        Path top=Path.of(args[0]).toAbsolutePath();root=top.resolve("launcher");job=root.resolve("jobs/t1");Files.createDirectories(job);Files.createDirectories(root.resolve("instances"));
        w=new LauncherServicesWorker(root,job,(u,o,e)->{byte[]b=net.get(u);if(b==null)throw new IOException("no fixture "+u);return new Reply(200,new LinkedHashMap<>(),new ByteArrayInputStream(b));});
        // Version ranges as real mods write them.
        Object[][]ranges={{"1.20.1",true},{">=1.20.1",true},{"~1.20.1",true},{"1.20.x",true},{"1.20",false},{">=1.20 <1.21",true},{">=1.20- <1.20.2-",true},{"1.20.2 || 1.20.1",true},{">=1.21",false},{"^1.20",true},{"~1.19.4",false},{"1.19.x",false},{"*",true},{"",true},{">= 1.20",true},{"unknown",false},{"<1.20.1",false}};
        for(Object[]r:ranges)check(minecraftMatches((String)r[0],"1.20.1")==(Boolean)r[1],"range "+r[0]);
        check(compareVersions("0.88.0+1.20.1","0.92.2+1.20.1")<0&&compareVersions("0.92.2+1.20.1","0.92.2+1.20.1")==0&&compareVersions("1.10.0","1.9.9")>0&&compareVersions("mc1.20.1-0.4.10","mc1.20.1-0.5.3")<0,"versions");

        // The recommended game: an older Fabric API and Sodium came with it.
        Path p=game("i-fo","1.20.1","fabric","modpack"),mods=p.resolve("game/mods");byte[]sodium=jar("sodium","0.4.10+build.27","1.20.x",false);
        Files.write(mods.resolve("fabric-api-0.88.0.jar"),jar("fabric-api","0.88.0+1.20.1","1.20.x",false));Files.write(mods.resolve("sodium.jar"),sodium);Files.write(mods.resolve("newer.jar"),jar("newerlib","9.0.0",null,false));Files.writeString(p.resolve("game/saves/keep.txt"),"world");
        publish("APIPROJ","api92",jar("fabric-api","0.92.2+1.20.1","1.20.1",false));publish("SODPROJ","sod53",jar("sodium","0.5.3","1.20.1",false));publish("LIBPROJ","lib80",jar("newerlib","8.0.0",null,false));
        publish("MODPROJ","mod1",jar("coolmod","1.0.0","1.20.1",false),needs("APIPROJ",""),needs("SODPROJ",""),needs("LIBPROJ","lib80"));
        Map<String,Object>r=Json.object(w.dispatch(q("mods.installRecommended","instanceId","i-fo","projectId","MODPROJ")));
        check(files(mods).equals(new TreeSet<>(Arrays.asList("APIPROJ-api92.jar","MODPROJ-mod1.jar","sodium.jar","newer.jar"))),"replaced only the old Fabric API: "+files(mods)); // made-up name, gitleaks:allow
        check(Arrays.equals(Files.readAllBytes(mods.resolve("sodium.jar")),sodium),"Sodium untouched");check(Files.readString(p.resolve("game/saves/keep.txt")).equals("world"),"world untouched");
        check(Json.text(r,"message","").equals("Done. The mod is installed. Also updated: fabric-api."),Json.text(r,"message",""));w.display(r);check(Files.readString(job.resolve("display.ini")).contains("message=Done. The mod is installed."),"shown");
        Map<String,Object>listed=Json.object(Json.object(w.dispatch(q("mods.list","instanceId","i-fo"))).get("installed"));check(listed.size()==4&&listed.containsKey("SODPROJ")&&listed.keySet().stream().noneMatch(k->k.startsWith("local-")),"records "+listed.keySet());
        check(fails(()->w.dispatch(q("content.toggle","instanceId","i-fo","category",0,"contentId","SODPROJ"))).contains("required"),"a needed mod stays on");
        // Again, and asking for Sodium itself: nothing breaks, the PS4 version stays.
        w.dispatch(q("mods.installRecommended","instanceId","i-fo","projectId","MODPROJ"));r=Json.object(w.dispatch(q("mods.installRecommended","instanceId","i-fo","projectId","SODPROJ")));check(Json.text(r,"message","").equals("You already have this mod.")&&Arrays.equals(Files.readAllBytes(mods.resolve("sodium.jar")),sodium),"pinned");
        // A desktop-only update never replaces a working copy; a different mod that declares the same id is not deleted.
        publish("DLLPROJ","dll1",jar("winonly","2.0","1.20.1",true));r=Json.object(w.dispatch(q("mods.installRecommended","instanceId","i-fo","projectId","DLLPROJ")));check(files(mods).contains("DLLPROJ-dll1.jar.disabled")&&Json.text(r,"message","").contains("turned off"),"desktop mod off");
        publish("CLONEPROJ","c1",jar("coolmod","3.0","1.20.1",false));Set<String>before=files(mods);check(fails(()->w.dispatch(q("mods.installRecommended","instanceId","i-fo","projectId","CLONEPROJ"))).startsWith("Another installed version"),"clone refused");check(files(mods).equals(before),"unchanged after refusal");
        // A failed download changes nothing.
        publish("BADPROJ","bad1",jar("badmod","1.0","1.20.1",false));net.put("https://cdn.modrinth.com/data/BADPROJ/BADPROJ-bad1.jar",new byte[5]);fails(()->w.dispatch(q("mods.installRecommended","instanceId","i-fo","projectId","BADPROJ")));check(files(mods).equals(before),"unchanged after a bad download");

        // Mods that are locked to the PS4's Sodium.
        check(versionFits("=0.4.10","0.4.10+build.27")&&versionFits("0.4.10+build.24","0.4.10+build.27")&&!versionFits(">=0.5.6","0.4.10+build.27")&&versionFits(">=0.4.10 <0.5.0","0.4.10+build.27")&&versionFits("0.4.x","0.4.10")&&versionFits("weird","0.4.10")==null&&versionFits(">=1","mc-5")==null&&versionFits("*","1.0"),"version ranges of other mods");
        Path s=game("i-sod","1.20.1","fabric","modpack"),sm=s.resolve("game/mods");byte[]extra=needing("sodium-extra","0.4.27","sodium",">=0.4.10 <0.5.0"),indium=needing("indium","1.0.21","sodium","0.4.10");
        Files.write(sm.resolve("sodium.jar"),sodium);Files.write(sm.resolve("extra.jar"),extra);Files.write(sm.resolve("indium.jar"),indium);Files.write(sm.resolve("api.jar"),jar("fabric-api","0.88.0+1.20.1","1.20.x",false));
        publish("EXTRAPROJ","ex2",needing("sodium-extra","0.5.4","sodium",">=0.5.6"));publish("INDPROJ","ind2",needing("indium","1.0.34","sodium",">=0.5.11"));publish("NEWSOD","ns1",needing("lovely","1.0","sodium",">=0.5.0"));
        publish("USESIND","ui1",jar("pretty","1.0","1.20.1",false),needs("INDPROJ",""));publish("WANTIND","wi1",needing("picky","1.0","indium",">=1.0.30"),needs("INDPROJ",""));
        r=Json.object(w.dispatch(q("mods.installRecommended","instanceId","i-sod","projectId","EXTRAPROJ")));check(Arrays.equals(Files.readAllBytes(sm.resolve("extra.jar")),extra)&&Json.text(r,"message","").contains("already"),"the Sodium Extra that fits stays");
        w.dispatch(q("mods.installRecommended","instanceId","i-sod","projectId","USESIND"));check(Arrays.equals(Files.readAllBytes(sm.resolve("indium.jar")),indium)&&files(sm).contains("USESIND-ui1.jar"),"the Indium that fits stays");
        Set<String>was=files(sm);check(fails(()->w.dispatch(q("mods.installRecommended","instanceId","i-sod","projectId","NEWSOD"))).contains("works on the PS4"),"needs a newer Sodium");check(fails(()->w.dispatch(q("mods.installRecommended","instanceId","i-sod","projectId","WANTIND"))).contains("indium"),"needs a newer Indium");check(files(sm).equals(was),"nothing changed");
        // Two mods that name different Fabric API releases; the newer one serves both and is never replaced by the older one.
        publish("FAPI","f922",jar("fabric-api","0.92.2+1.20.1",null,false));publish("FAPI","f928",jar("fabric-api","0.92.8+1.20.1",null,false));
        publish("WANT922","w2",jar("wanta","1.0",null,false),needs("FAPI","f922"));publish("WANT928","w8",jar("wantb","1.0",null,false),needs("FAPI","f928"));publish("AGAIN922","g2",jar("wantc","1.0",null,false),needs("FAPI","f922"));
        for(String project:new String[]{"WANT922","WANT928","AGAIN922"})w.dispatch(q("mods.installRecommended","instanceId","i-sod","projectId",project));
        check(files(sm).contains("FAPI-f928.jar")&&!files(sm).contains("FAPI-f922.jar")&&!files(sm).contains("api.jar")&&files(sm).containsAll(Arrays.asList("WANT922-w2.jar","WANT928-w8.jar","AGAIN922-g2.jar")),"newer API kept "+files(sm));
        // A pinned mod that is off is neither deleted nor replaced.
        publish("NEEDSOD","nso",jar("shiny","1.0",null,false),needs("SODPROJ",""));Files.move(sm.resolve("sodium.jar"),sm.resolve("sodium.jar.disabled"));was=files(sm);check(fails(()->w.dispatch(q("mods.installRecommended","instanceId","i-sod","projectId","NEEDSOD"))).startsWith("Turn on sodium"),"sodium is off");check(files(sm).equals(was),"sodium untouched while off");
        // Deleted or renamed in Files and USB: the list follows, and the mod can be installed again.
        Files.delete(sm.resolve("FAPI-f928.jar"));w.dispatch(q("mods.uninstall","instanceId","i-sod","projectId","USESIND"));check(!files(sm).contains("USESIND-ui1.jar"),"an older problem does not block this");w.dispatch(q("mods.install","instanceId","i-sod","versionId","f928"));check(files(sm).contains("FAPI-f928.jar"),"installed again");
        // Power cuts.
        Files.writeString(s.resolve("mods-transaction.json.pending"),"{");w.dispatch(q("mods.toggle","instanceId","i-sod","projectId","WANT922","enabled",false));check(files(sm).contains("WANT922-w2.jar.disabled"),"a half-written file does not block");
        for(int cut=0;cut<3;cut++){was=files(sm);Path prev=s.resolve("game/mods.previous"),stage=s.resolve("game/mods.staging");removeTree(prev);copyTree(sm,stage);Files.writeString(s.resolve("mods-transaction.json"),"{\"schema\":1,\"phase\":\"committing\"}");Files.move(sm,prev);
            if(cut==1){Files.createDirectory(sm);}if(cut==2){Files.createDirectory(sm);Files.write(sm.resolve("by-hand.jar"),jar("byhand","1",null,false));was.add("by-hand.jar");}
            w.dispatch(q("mods.list","instanceId","i-sod"));check(files(sm).equals(was),"cut "+cut+" "+files(sm));w.dispatch(q("mods.toggle","instanceId","i-sod","projectId","WANT922","enabled",cut%2==0));check(files(sm).size()==was.size()&&!Files.exists(stage),"after cut "+cut);}
        was=files(sm);removeTree(s.resolve("game/mods.previous"));copyTree(sm,s.resolve("game/mods.previous"));Files.writeString(s.resolve("mods-transaction.json"),"{\"schema\":1,\"phase\":\"committing\"}");w.dispatch(q("mods.list","instanceId","i-sod"));check(files(sm).equals(was),"finished change stays");
        // Our own backups may hold names that differ only by case.
        for(String name:new String[]{"two.ocinstance.zip","two.zip"}){Path two=top.resolve(name);try(ZipOutputStream z=new ZipOutputStream(Files.newOutputStream(two))){for(String n:new String[]{"game/saves/Test/a","game/saves/test/a"}){z.putNextEntry(new ZipEntry(n));z.write(1);z.closeEntry();}}if(name.equals("two.zip"))fails(()->validatedZip(two,10,1000));else check(validatedZip(two,10,1000).size()==2,"case");}

        // USB.
        Path usb=top.resolve("mnt/usb0");Files.createDirectories(usb);UsbContent u=new UsbContent(w,Arrays.asList(usb));
        Files.write(usb.resolve("range.jar"),jar("rangemod","1.0",Arrays.asList("1.20","1.20.1"),false));Files.write(usb.resolve("old.jar"),jar("oldmod","1.0","~1.19",false));
        check(Json.flag(Json.object(u.importContent(q("","instanceId","i-fo","category",0,"sourcePath",usb.resolve("range.jar").toString()))),"enabled",false),"range mod on");
        check(!Json.flag(Json.object(u.importContent(q("","instanceId","i-fo","category",0,"sourcePath",usb.resolve("old.jar").toString()))),"enabled",true),"1.19 mod off");
        game("i-new","26.4","vanilla","vanilla");game("i-263","26.3","vanilla","vanilla");game("i-189","1.8.9","forge","optimized");
        level(usb.resolve("W264"),5136);level(usb.resolve("W263"),5023);level(usb.resolve("W1201"),3465);
        Object[][]worlds={{"i-new","26.4","W264",true},{"i-new","26.4","W263",false},{"i-new","26.4","W1201",false},{"i-263","26.3","W263",true},{"i-263","26.3","W264",false},{"i-fo","1.20.1","W1201",true},{"i-fo","1.20.1","W264",false}};
        for(Object[]c:worlds){Task t=()->u.importContent(q("","instanceId",c[0],"category",4,"sourcePath",usb.resolve((String)c[2]).toString(),"confirmWorldVersion",c[1]));if((Boolean)c[3])t.run();else fails(t);check(Files.exists(root.resolve("instances/"+c[0]+"/game/saves/"+c[2]+"/level.dat"))==(Boolean)c[3],c[2]+" into "+c[1]);}
        try(ZipOutputStream z=new ZipOutputStream(Files.newOutputStream(usb.resolve("pack.zip")))){z.putNextEntry(new ZipEntry("pack.mcmeta"));z.write("{\"pack\":{\"min_format\":[104,0],\"max_format\":[104,0],\"description\":\"x\"}}".getBytes());z.closeEntry();}
        u.importContent(q("","instanceId","i-new","category",2,"sourcePath",usb.resolve("pack.zip").toString()));check(Files.exists(root.resolve("instances/i-new/game/resourcepacks/pack.zip")),"26.4 texture pack");fails(()->u.importContent(q("","instanceId","i-fo","category",2,"sourcePath",usb.resolve("pack.zip").toString())));

        // Back up, list, bring back: the same kind of game each time.
        int n=0;for(String id:new String[]{"i-new","i-263","i-fo","i-189"}){
            Path j=root.resolve("jobs/b"+(++n));Files.createDirectories(j);LauncherServicesWorker b=new LauncherServicesWorker(root,j,(x,o,y)->{throw new IOException("offline");});Files.writeString(root.resolve("instances/"+id+"/game/saves/note.txt"),id);
            Map<String,Object>e=Json.object(b.dispatch(q("instance.backup","instanceId",id)));check(Json.text(e,"message","").startsWith("Backup saved"),"message");
            Map<String,Object>list=Json.object(b.dispatch(q("imports.list")));Map<String,Object>row=null;for(Object o:Json.array(list.get("hits")))if(Json.text(Json.object(o),"path","").equals(Json.text(e,"path","")))row=Json.object(o);
            Properties old=properties(root.resolve("instances/"+id+"/instance.ini"));check(row!=null&&Json.text(row,"title","").equals(old.getProperty("name"))&&Json.text(row,"description","").contains(old.getProperty("minecraft")),"listed "+row);
            b.dispatch(q("instance.import","archivePath",Json.text(row,"id",""),"instanceId","i-back-"+n,"name",Json.text(row,"title","")));Path back=root.resolve("instances/i-back-"+n);Properties now=properties(back.resolve("instance.ini"));
            for(String k:new String[]{"name","minecraft","loader","template","heapMiB","forgeLoader","fabricLoader","gameMode","compatibility"})check(Objects.equals(old.getProperty(k),now.getProperty(k)),id+" "+k+" "+old.getProperty(k)+" / "+now.getProperty(k));
            check(Files.readString(back.resolve("game/saves/note.txt")).equals(id),"world back");String mc=old.getProperty("minecraft");Path marker=back.resolve(mc.equals("26.4")?"port25-instance.ini":"port263-instance.ini");
            check(Files.exists(marker)==mc.startsWith("26."),"marker "+mc);if(mc.startsWith("26."))check(Files.readString(marker).equals("schema=1\nminecraft="+mc+"\nnativeJava=25\nfreshProfile=true\n"),"marker text");
        }
        System.out.println("{\"checks\":"+checks+"}");
    }
}
