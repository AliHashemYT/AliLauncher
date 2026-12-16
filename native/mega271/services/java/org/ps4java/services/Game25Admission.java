package org.ps4java.services;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.regex.Pattern;
import java.util.zip.*;

/** AliLauncher, created and maintained by AliHashemYT.
 * 2.71: may a Minecraft version that came out after this AliLauncher start on game25.bin?
 * It may when it is made of the same parts as the reviewed version. The package describes those parts in
 * /app0/game25/contract.json and provided-classes.txt (see game25/CONTRACT-FORMAT.md). Stage A reads only the version's
 * JSON, stage B its downloaded client.jar. A missing internet connection is never a verdict. */
final class Game25Admission {
    static final String FILE="game25-admission.ini",LEDGER="catalog/game25-checks.ini";
    static final Pattern CONTRACT_ID=Pattern.compile("[0-9a-f]{64}");
    /** The baseline of this source, for a package whose contract cannot be read. */
    static final String BASELINE_ID="26.4",BASELINE_TIME="2026-12-08T09:55:40+00:00";
    private Game25Admission(){}

    static final class Contract{
        String id,baselineId,baselineTime,mainClass;long javaMajor;Map<String,Object>json;Set<String>types=new HashSet<>(),arguments=new HashSet<>(),natives=new HashSet<>();
        List<Map<String,String>>lwjgl=new ArrayList<>();List<String>prefixes=new ArrayList<>();Pattern index;long inputs,classpath,bytes,path,receipt;
    }
    /** null: this package has no readable contract, so nothing new can be judged. */
    static Contract contract(){
        try{
            Path dir=Places.APP.resolve("game25");if(!Files.isRegularFile(dir.resolve("contract.ini"),LinkOption.NOFOLLOW_LINKS))return null;
            Contract c=new Contract();c.id=LauncherServicesWorker.readText(dir.resolve("contract.ini"),80).strip();
            Map<String,Object>m=Json.object(Json.parse(LauncherServicesWorker.readText(dir.resolve("contract.json"),65536)));
            if(Json.number(m,"schema",0)!=1||!CONTRACT_ID.matcher(c.id).matches()||!c.id.equals(Json.text(m,"contractId","")))throw new IOException("contract");
            Map<String,Object>base=Json.object(m.get("baseline")),limit=Json.object(m.get("limits"));c.json=m;c.baselineId=Json.text(base,"id","");c.baselineTime=Json.text(base,"releaseTime","");c.mainClass=Json.text(m,"mainClass","");c.javaMajor=Json.number(m,"javaMajor",0);
            for(Object v:Json.array(m.get("versionTypes")))c.types.add(Json.string(v));for(Object v:Json.array(m.get("gameArguments")))c.arguments.add(Json.string(v));for(Object v:Json.array(m.get("nativeLibraries")))c.natives.add(Json.string(v));for(Object v:Json.array(m.get("checkedPrefixes")))c.prefixes.add(Json.string(v));
            for(Object v:Json.array(m.get("lwjglSets"))){Map<String,String>set=new HashMap<>();for(Map.Entry<String,Object>e:Json.object(Json.object(v).get("modules")).entrySet())set.put(e.getKey(),Json.text(Json.object(e.getValue()),"sha1",""));c.lwjgl.add(set);}
            c.index=Pattern.compile(Json.text(m,"assetIndexPattern",""));c.inputs=Json.number(limit,"inputs",0);c.classpath=Json.number(limit,"classpathBytes",0);c.bytes=Json.number(limit,"inputBytes",0);c.path=Json.number(limit,"pathChars",0);c.receipt=Json.number(limit,"receiptBytes",0);
            if(c.baselineTime.length()<19||c.mainClass.isEmpty()||c.javaMajor==0||c.arguments.isEmpty()||c.lwjgl.isEmpty()||c.prefixes.isEmpty()||c.inputs<1||c.bytes<1)throw new IOException("contract");
            return c;
        }catch(Exception unreadable){System.err.println("GAME25_CONTRACT_UNREADABLE");return null;}
    }

    /** Empty: the version file describes the same parts. Otherwise the reason, in plain words. */
    static String stageA(Contract c,String version,Map<String,Object>metadata){
        try{
            String odd="Its version file is not one this launcher knows.";
            if(!Places.valid25(version)||!version.equals(Json.text(metadata,"id",""))||!c.types.contains(Json.text(metadata,"type","")))return odd;
            if(!c.mainClass.equals(Json.text(metadata,"mainClass","")))return "It starts in a new way. AliLauncher needs an update.";
            long java=metadata.get("javaVersion")==null?0:Json.number(Json.object(metadata.get("javaVersion")),"majorVersion",0);
            if(java!=c.javaMajor)return java==0?odd:"It needs Java "+java+". This AliLauncher has Java "+c.javaMajor+".";
            Map<String,String>lwjgl=new HashMap<>();List<String>natives=new ArrayList<>();
            for(Object item:Json.array(metadata.get("libraries"))){
                Map<String,Object>lib=Json.object(item);String[]p=Json.text(lib,"name","").split(":");Map<String,Object>downloads=lib.get("downloads")==null?new HashMap<>():Json.object(lib.get("downloads"));
                if(p.length==3&&p[0].equals("org.lwjgl")){String sha=downloads.get("artifact")==null?"none":Json.text(Json.object(downloads.get("artifact")),"sha1","none");if(lwjgl.put(p[1],sha)!=null)lwjgl.put(p[1],"twice");}
                if((p.length>3||lib.containsKey("natives")||downloads.containsKey("classifiers"))&&(p.length<2||!c.natives.contains(p[0]+":"+p[1])))natives.add(p.length<2?"unknown":p[1]);
            }
            if(!c.lwjgl.contains(lwjgl))return "It uses a newer graphics and window library. AliLauncher needs an update.";
            Set<String>arguments=new HashSet<>();for(Object a:Json.array(Json.object(metadata.get("arguments")).get("game")))if(a instanceof String)arguments.add((String)a);
            if(!arguments.equals(c.arguments))return "It has new start options. AliLauncher needs an update.";
            if(!natives.isEmpty())return "It needs a new system library: "+natives.get(0)+".";
            return fits(c,version,metadata)?"":"Its file list is too big or damaged.";
        }catch(IOException|RuntimeException damaged){return "Its version file is not one this launcher knows.";}
    }
    private static boolean fits(Contract c,String version,Map<String,Object>metadata)throws IOException{
        Official25Install.Plan plan=Official25Install.plan(version,metadata);if(!c.index.matcher(plan.index).matches()||plan.index.contains(".."))return false;
        long classpath=0,receipt=1024;int inputs=0;Set<String>seen=new HashSet<>();
        for(Official25Install.Item i:plan.items){String path=unix(i.path);classpath+=path.length()+1;receipt+=path.length()+12;if(!seen.add(path))return false;if(!path.matches("[A-Za-z0-9._+/-]+")||path.length()>c.path)return false;if(i.file==null)continue;inputs++;receipt+=path.length()+90;if(!sound(c,i.file))return false;}
        receipt+=600;return sound(c,plan.indexFile)&&inputs+1<=c.inputs&&classpath<=c.classpath&&receipt<=c.receipt;
    }
    private static boolean sound(Contract c,Map<String,Object>file)throws IOException{
        long size=Json.number(file,"size",-1);if(size<1||size>c.bytes||!Json.text(file,"sha1","").matches("[0-9a-f]{40}"))return false;LauncherServicesWorker.uri(Json.text(file,"url",""));return true;
    }
    /** PC tests run on Windows paths; the rule is about the path on the PS4. */
    private static String unix(String path){return path.replace('\\','/').replaceFirst("^[A-Za-z]:","").replace(' ','_');}

    interface Control{void check(long done,long all)throws IOException;}
    /** The checked client.jar. Empty: it only uses parts this package has. */
    static String stageB(Contract c,String version,Path client,Control control)throws IOException{
        Set<String>provided=new HashSet<>(Arrays.asList(LauncherServicesWorker.readText(Places.APP.resolve("game25/provided-classes.txt"),1024*1024).split("\n")));
        if(provided.size()<1000)throw new IOException("This AliLauncher package is damaged. Install it again.");
        try(ZipFile zip=new ZipFile(client.toFile())){
            Map<String,Object>about=about(zip);if(about==null||!version.equals(Json.text(about,"id",""))||Json.number(about,"java_version",0)!=c.javaMajor)return "Its game file does not match its version.";
            List<? extends ZipEntry>entries=Collections.list(zip.entries());Set<String>wanted=new HashSet<>(),found=new HashSet<>();int done=0;
            for(ZipEntry e:entries){control.check(++done,entries.size());if(e.isDirectory()||!e.getName().endsWith(".class"))continue;if(e.getSize()>16*1024*1024)return "Its game file is too new for this AliLauncher.";
                byte[]data=bytes(zip,e);try{found.clear();new ClassFacts(data).classes(found);}catch(IOException unknown){return "Its game file is too new for this AliLauncher.";}
                for(String n:found)for(String prefix:c.prefixes)if(n.startsWith(prefix)){wanted.add(n);break;}}
            for(String n:wanted)if(!provided.contains(n)&&zip.getEntry(n+".class")==null){System.out.println("GAME25_ADMISSION missing-class version="+version+" class="+n);return "It uses a system part this AliLauncher does not have.";}
            Object shapes=c.json.get("patchShapes");if(shapes!=null)for(Object v:Json.array(shapes)){Map<String,Object>shape=Json.object(v);String misfit=misfit(zip,shape);if(misfit.isEmpty())continue;
                boolean stop=!Json.text(shape,"onMisfit","no").equals("note");System.out.println("GAME25_ADMISSION "+(stop?"misfit":"note")+" version="+version+" class="+Json.text(shape,"class","")+" "+misfit);
                if(stop)return line(Json.text(shape,"reason","It works in a new way. AliLauncher needs an update."));}
            return "";
        }
    }
    private static byte[]bytes(ZipFile zip,ZipEntry e)throws IOException{try(InputStream in=zip.getInputStream(e)){return in.readAllBytes();}}
    /** version.json inside a client.jar; null before 1.14. */
    static Map<String,Object>about(ZipFile zip)throws IOException{ZipEntry e=zip.getEntry("version.json");return e==null||e.getSize()>65536?null:Json.object(Json.parse(new String(bytes(zip,e),StandardCharsets.UTF_8)));}
    private static String misfit(ZipFile zip,Map<String,Object>shape)throws IOException{
        ZipEntry e=zip.getEntry(Json.text(shape,"class","")+".class");if(e==null)return Json.flag(shape,"required",false)?"class missing":"";
        byte[]data=bytes(zip,e);ClassFacts facts;List<String>methods;try{facts=new ClassFacts(data);methods=facts.members().get(1);}catch(IOException unreadable){return "class unreadable";}
        String only=Json.text(shape,"ifMethodNamed","");if(!only.isEmpty()){boolean there=false;for(String m:methods)there|=m.startsWith(only+" ");if(!there)return "";}
        if(shape.get("methods")!=null)for(Object m:Json.array(shape.get("methods"))){List<Object>pair=Json.array(m);String name=Json.string(pair.get(0))+" "+Json.string(pair.get(1));if(Collections.frequency(methods,name)!=1)return "method "+name;}
        Set<String>calls=facts.calls();for(String key:new String[]{"memberRefs","absentMemberRefs"})if(shape.get(key)!=null)for(Object m:Json.array(shape.get(key))){List<Object>p=Json.array(m);String name=Json.string(p.get(0))+" "+Json.string(p.get(1))+" "+Json.string(p.get(2));if(calls.contains(name)!=key.equals("memberRefs"))return key+" "+name;}
        return "";
    }

    static final class Verdict{final boolean same;final String reason,metadata;Verdict(boolean same,String reason,String metadata){this.same=same;this.reason=reason;this.metadata=metadata;}}
    static String line(String text){String s=LauncherServicesWorker.flat(text,120).strip();return s.isEmpty()?"AliLauncher needs an update.":s;}
    /** The lasting verdict of stage A and B for this contract, or null. An empty sha1 accepts any version file. */
    static Verdict read(Contract c,String version,String sha1){
        try{
            Path f=Places.version25(version).resolve(FILE);if(c==null||!Files.isRegularFile(f,LinkOption.NOFOLLOW_LINKS))return null;
            Properties p=LauncherServicesWorker.properties(f);Verdict v=new Verdict(p.getProperty("verdict","").equals("same"),p.getProperty("reason",""),p.getProperty("metadataSha1",""));
            if(Files.size(f)>512||!p.getProperty("schema","").equals("1")||!version.equals(p.getProperty("version"))||!c.id.equals(p.getProperty("contractId"))||!v.same&&!p.getProperty("verdict","").equals("no")||!sha1.isEmpty()&&!sha1.equals(v.metadata))return null;
            return v;
        }catch(IOException|IllegalArgumentException damaged){return null;}
    }
    static void write(Contract c,String version,String sha1,boolean same,String reason)throws IOException{
        Path dir=Places.version25(version);Files.createDirectories(dir);
        LauncherServicesWorker.atomic(dir.resolve(FILE),"schema=1\nversion="+version+"\nmetadataSha1="+sha1+"\ncontractId="+c.id+"\nverdict="+(same?"same":"no")+"\nreason="+line(reason)+"\n");
    }
    /** Stage A passed, stage B not done yet: only this launcher may use it, to offer the download. */
    static boolean passedA(Contract c,Path root,String version,String sha1){
        if(c==null)return false;for(String line:ledger(root))if(line.equals(version+" "+sha1+" "+c.id))return true;return false;
    }
    static void passA(Contract c,Path root,String version,String sha1)throws IOException{
        List<String>lines=ledger(root);String line=version+" "+sha1+" "+c.id;if(lines.contains(line))return;lines.removeIf(old->old.startsWith(version+" "));lines.add(line);while(lines.size()>64)lines.remove(0);
        Files.createDirectories(root.resolve("catalog"));LauncherServicesWorker.atomic(root.resolve(LEDGER),String.join("\n",lines)+"\n");
    }
    private static List<String>ledger(Path root){
        List<String>lines=new ArrayList<>();try{Path f=root.resolve(LEDGER);if(Files.isRegularFile(f,LinkOption.NOFOLLOW_LINKS))for(String s:LauncherServicesWorker.readText(f,16384).split("\n"))if(s.matches("[0-9][A-Za-z0-9._-]{0,31} [0-9a-f]{40} [0-9a-f]{64}"))lines.add(s);}catch(IOException damaged){}return lines;
    }
}
