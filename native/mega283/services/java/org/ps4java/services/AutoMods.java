package org.ps4java.services;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.stream.*;

/** AliLauncher, created and maintained by AliHashemYT.
 * 2.71: Sodium and a controller mod for every game of the Java 25 and Java 17 routes, always the newest that fit, with
 * only the libraries they need. What fits is decided by the mods' own files (fabric.mod.json), not by the website.
 *
 * A new set is written as state=candidate to (instance)/auto-mods.ini. The game side keeps it after a good start, or
 * brings the last good set back and writes the new one to blocked=. Format: game25/CONTRACT-FORMAT.md.
 * A set is changed as a whole or not at all, and only files this launcher added are ever replaced. What the player
 * removed, turned off or replaced is written to removed= and stays away until the player turns updates on again. */
final class AutoMods {
    static final String FILE="auto-mods.ini",NEXT="auto-mods.next",GOOD="auto-mods-good",DISABLED="disabled-by-alilauncher",OPT_OUT="alilauncher-vanilla.txt";
    static final List<String>ORDER=Arrays.asList("schema","mode","minecraft","state","mods","good","blocked","lastCheck","missing","fails");
    static final String SODIUM="AANobbMI",CONTROLIFY="DOUdJVEm",MIDNIGHT="bXX9h73M",LAMBDA="W1D3UXEc",FABRIC_API="P7dR8mSH",YACL="1eAoo2KR",IRIS="YL57xq9U",MIDNIGHTLIB="codAaoxh";
    static final Map<String,String>NAMES=Map.of("sodium","Sodium","controlify","Controlify","midnightcontrols","MidnightControls","lambdacontrols","LambdaControls","iris","Iris");
    static final Set<String>CONTROLLERS=Set.of("controlify","midnightcontrols","lambdacontrols");
    static final int PER_PROJECT=8,PER_KIND=4,MAX_JARS=60,MAX_STEPS=4000;

    static final class Entry{final String file,sha,id;Entry(String file,String sha,String id){this.file=file;this.sha=sha;this.id=id;}@Override public String toString(){return file+":"+sha+":"+id;}}
    static List<Entry>parse(String text)throws IOException{
        List<Entry>all=new ArrayList<>();if(text==null||text.isBlank())return all;
        for(String part:text.trim().split(";")){String[]f=part.split(":");if(f.length!=3||!f[0].matches("[A-Za-z0-9][A-Za-z0-9._+-]{0,120}\\.jar")||!f[1].matches("[0-9a-f]{64}")||!f[2].matches("[a-z][a-z0-9_-]{1,63}"))throw new IOException("The list of automatic mods of this game is damaged. Nothing was changed.");all.add(new Entry(f[0],f[1],f[2]));}
        return all;
    }
    static String text(List<Entry>set){return set.stream().map(Entry::toString).collect(Collectors.joining(";"));}
    static String hash(List<Entry>set){return sha256(set.stream().map(Entry::toString).sorted().collect(Collectors.joining(";")).getBytes(StandardCharsets.US_ASCII));}
    static String sha256(byte[]data){try{StringBuilder b=new StringBuilder();for(byte x:java.security.MessageDigest.getInstance("SHA-256").digest(data))b.append(Character.forDigit(x>>4&15,16)).append(Character.forDigit(x&15,16));return b.toString();}catch(java.security.NoSuchAlgorithmException impossible){throw new IllegalStateException(impossible);}}
    static Set<String>words(String text){Set<String>all=new LinkedHashSet<>();for(String s:(text==null?"":text).split(","))if(!s.isBlank())all.add(s.trim());return all;}
    static boolean intact(Path folder,Entry e){Path f=folder.resolve(e.file);try{return Files.isRegularFile(f,LinkOption.NOFOLLOW_LINKS)&&LauncherServicesWorker.hash(f,"SHA-256").equals(e.sha);}catch(Exception unreadable){return false;}}

    final LauncherServicesWorker w;final Path instance,mods;final String minecraft,route;Properties ini;
    private AutoMods(LauncherServicesWorker w,Path instance,String minecraft,String route){this.w=w;this.instance=instance;mods=instance.resolve("game/mods");this.minecraft=minecraft;this.route=route;}

    /** Null with a message in say[0] when this game has no automatic mods. */
    private static AutoMods open(LauncherServicesWorker w,Map<String,Object>q,String[]say)throws Exception{
        Path p=w.instance(q);if(Files.exists(p.resolve("active.lock"),LinkOption.NOFOLLOW_LINKS))throw new IOException("Close the game first.");
        String mc=LauncherServicesWorker.properties(p.resolve("instance.ini")).getProperty("minecraft",""),route="";
        for(String r:new String[]{"port25","port17"}){Path marker=p.resolve(r+"-instance.ini");if(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS)&&mc.equals(LauncherServicesWorker.properties(marker).getProperty("minecraft")))route=r;}
        if(route.isEmpty()){say[0]=mc.equals("1.20.1")?"This game keeps the mods that were tested on the PS4.":"This game does not use automatic mods.";return null;}
        Places.Generic g=Places.generic17().get(mc);
        if(Files.exists(p.resolve("game/"+OPT_OUT),LinkOption.NOFOLLOW_LINKS)){say[0]="This game is set to play without mods.";return null;}
        if(route.equals("port17")&&(g==null||!g.fabric)){say[0]="Minecraft "+mc+" plays without mods here.";return null;}
        AutoMods a=new AutoMods(w,p,mc,route);w.recoverMods(p);a.load();return a;
    }
    /** 2.78: why this game cannot have downloaded mods, or null when it can. */
    static String noMods(LauncherServicesWorker w,Map<String,Object>q)throws Exception{
        String[]say=new String[1];if(open(w,q,say)!=null)return null;return say[0].contains("without mods")?say[0]:"This game plays without mods. Make a game with mods in New Game.";
    }
    /** 2.78: a mod that asks for another Minecraft, Java or Fabric than this game has. Null: it fits, or nothing can be said. */
    static String problem(LauncherServicesWorker w,Map<String,Object>q,Map<String,Object>mod)throws Exception{
        AutoMods a=open(w,q,new String[1]);if(a==null||!(mod.get("depends") instanceof Map)||!a.system())return null;
        for(Map.Entry<String,Object>d:Json.object(mod.get("depends")).entrySet())try{if(a.system.containsKey(d.getKey())&&!FabricRange.fits(d.getValue(),a.system.get(d.getKey())))
            return Json.text(mod,"name","This mod")+" needs another version of "+(d.getKey().equals("java")?"Java":d.getKey().equals("minecraft")?"Minecraft":d.getKey().equals("fabricloader")?"Fabric":d.getKey())+" than this game has. Nothing was changed.";}catch(IOException oddRange){}
        return null;
    }
    private void load()throws IOException{
        Path file=instance.resolve(FILE),next=instance.resolve(NEXT);
        if(Files.isRegularFile(next,LinkOption.NOFOLLOW_LINKS)){ // a power cut between the new mods folder and its list
            boolean done;try{List<Entry>set=parse(read(next).getProperty("mods"));done=!set.isEmpty()&&set.stream().allMatch(e->intact(mods,e));}catch(IOException damaged){done=false;}
            if(done)Files.move(next,file,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);else Files.delete(next);
        }
        ini=Files.exists(file,LinkOption.NOFOLLOW_LINKS)?read(file):null;
    }
    private Properties read(Path file)throws IOException{
        Properties p=new Properties();try{p.load(new StringReader(LauncherServicesWorker.readText(file,65536)));}catch(IllegalArgumentException damaged){throw new IOException("The list of automatic mods of this game is damaged. Nothing was changed.");}
        if(!"1".equals(p.getProperty("schema"))||!minecraft.equals(p.getProperty("minecraft")))throw new IOException("The list of automatic mods belongs to another version. Nothing was changed.");
        parse(p.getProperty("mods"));parse(p.getProperty("good"));return p;
    }
    private Properties fresh(){Properties p=new Properties();for(String k:ORDER)p.setProperty(k,"");p.setProperty("schema","1");p.setProperty("mode","auto");p.setProperty("minecraft",minecraft);p.setProperty("state","none");p.setProperty("lastCheck","0");p.setProperty("missing","sodium,controller");p.setProperty("fails","0");return p;}
    static String text(Properties p){
        Set<String>keys=new LinkedHashSet<>(ORDER);keys.addAll(new TreeSet<>(p.stringPropertyNames()));StringBuilder b=new StringBuilder();
        for(String k:keys)if(p.getProperty(k)!=null)b.append(k).append('=').append(p.getProperty(k).replace("\\","\\\\").replace("\n"," ")).append('\n');return b.toString();
    }
    private void save(Properties p)throws IOException{w.control();LauncherServicesWorker.atomic(instance.resolve(FILE),text(p));ini=p;}
    /** Played before 2.71: the game itself writes the list at its next start. */
    private boolean started(){for(String f:new String[]{"mods/.alilauncher-fabric26-seeded-v2","mods/.alilauncher-fabric26-seeded-v1",".alilauncher-fabric-state"})if(Files.exists(instance.resolve("game").resolve(f),LinkOption.NOFOLLOW_LINKS))return true;return false;}

    /** mods.auto.mode: the switch of one game. It never touches a mod file. */
    static Object mode(LauncherServicesWorker w,Map<String,Object>q)throws Exception{
        String mode=Json.text(q,"mode","");if(!Arrays.asList("auto","keep","off").contains(mode))throw new IOException("Unknown setting");
        String[]say=new String[1];AutoMods a=open(w,q,say);if(a==null)throw new IOException(say[0]);
        if(a.ini==null&&a.route.equals("port25")&&a.started())throw new IOException("Start this game once first. Then you can change this.");
        Properties p=a.ini==null?a.fresh():a.ini;boolean was=a.ini!=null&&mode.equals(p.getProperty("mode"));p.setProperty("mode",mode);
        // Turning it on again is how the player asks for removed mods.
        if(mode.equals("auto")&&!was){List<Entry>ours=a.prune(p);p.remove("removed");p.setProperty("missing",String.join(",",a.missing(ours,a.players(ours),new HashSet<>())));}
        a.save(p);
        return Json.map("instanceId",a.instance.getFileName().toString(),"mode",mode,"message",mode.equals("auto")?"On. New versions come by themselves.":mode.equals("keep")?"Off. The mods stay as they are now.":"Off. AliLauncher adds no mods to this game.");
    }

    // The files of this game

    /** Drops entries that are not ours any more and remembers the player's choice. Same rules as the game side. */
    private List<Entry>prune(Properties p)throws IOException{
        List<Entry>keep=new ArrayList<>();Set<String>removed=words(p.getProperty("removed"));
        for(Entry e:parse(p.getProperty("mods"))){if(intact(mods,e))keep.add(e);else if(!Files.isRegularFile(mods.resolve(DISABLED).resolve(e.file),LinkOption.NOFOLLOW_LINKS))removed.add(e.id);}
        if(!text(keep).equals(p.getProperty("mods","").trim())){p.setProperty("mods",text(keep));if(keep.isEmpty()){p.setProperty("state","none");p.setProperty("fails","0");}}
        if(!removed.isEmpty())p.setProperty("removed",String.join(",",removed));
        return keep;
    }
    /** Enabled mods in the folder that this launcher did not put there. */
    private List<ModFile>players(List<Entry>ours)throws IOException{
        Set<String>mine=ours.stream().map(e->e.file).collect(Collectors.toSet());List<ModFile>all=new ArrayList<>();if(!Files.isDirectory(mods,LinkOption.NOFOLLOW_LINKS))return all;
        // A file that cannot be read is left to Fabric, which says what is wrong with it.
        try(DirectoryStream<Path>files=Files.newDirectoryStream(mods,"*.jar")){for(Path f:files)if(!mine.contains(f.getFileName().toString())&&!f.getFileName().toString().startsWith("alilauncher-"))try{all.add(new ModFile(f));}catch(Exception unreadable){}}
        return all;
    }
    private static String part(String id){return id.equals("sodium")?"sodium":id.equals("iris")?"shaders":CONTROLLERS.contains(id)?"controller":"";}
    private Set<String>missing(List<Entry>set,List<ModFile>players,Set<String>removed){
        Set<String>all=new LinkedHashSet<>(Arrays.asList("sodium","controller"));for(Entry e:set)all.remove(part(e.id));for(ModFile m:players)all.remove(part(m.info.id));for(String id:removed)all.remove(part(id));return all;
    }

    // The choice

    private static final class Offer{final Map<String,Object>version,file;final boolean exact;ModFile mod;boolean bad;Offer(Map<String,Object>version,Map<String,Object>file,boolean exact){this.version=version;this.file=file;this.exact=exact;}}
    private final Map<String,List<Offer>>offers=new HashMap<>();private final Map<String,String>system=new HashMap<>();private int jars,steps;private Map<String,Object>linkRule,link;
    private List<ModFile>theirs=new ArrayList<>();private Set<String>away=new HashSet<>(),accepted=new HashSet<>();

    /** Minecraft, Java and Fabric Loader with the mods packed inside it. False: this package has no Fabric for this route. */
    private boolean system()throws Exception{
        system.put("minecraft",FabricRange.minecraft(minecraft));system.put("java",route.equals("port25")?"25":"17");
        Path folder=Places.APP.resolve(route.equals("port25")?"game25/fabric":"runtime/generic17/fabric"),loader=null;
        if(Files.isDirectory(folder,LinkOption.NOFOLLOW_LINKS))try(Stream<Path>walk=Files.walk(folder,4)){loader=walk.filter(f->f.getFileName().toString().matches("fabric-loader-[0-9].*\\.jar")&&Files.isRegularFile(f,LinkOption.NOFOLLOW_LINKS)).sorted().findFirst().orElse(null);}
        if(loader==null)return false;
        ModFile m=new ModFile(loader);system.put(m.info.id,m.info.version);for(ModFile.Info i:m.packed){system.put(i.id,i.version);for(String p:i.provides)system.putIfAbsent(p,i.version);}
        if(route.equals("port25")){
            Game25Admission.Contract c=Game25Admission.contract();if(c==null||!(c.json.get("mods") instanceof Map))return false;
            Map<String,Object>rules=Json.object(c.json.get("mods"));linkRule=Json.object(rules.get("controlify"));link=Json.object(rules.get("link"));
        }
        return system.containsKey("fabricloader");
    }
    private static String project(String id){
        if(id.matches("fabric|fabric-api|fabric-api-base|fabric-[a-z0-9-]+-v[0-9]+"))return FABRIC_API;
        if(id.equals("yet_another_config_lib_v3")||id.equals("yet-another-config-lib"))return YACL;return id.equals("midnightlib")?MIDNIGHTLIB:"";
    }
    /** Finished versions of the same line, newest first: 26.4.1-rc-3 gives 26.4.1 and 26.4. */
    static List<String>line(String version){
        String base=version.replaceFirst("[-_ ].*$","");String[]p=base.split("\\.");List<String>all=new ArrayList<>();if(!base.matches("[0-9]+\\.[0-9]+(\\.[0-9]{1,2})?"))return all;
        for(int n=p.length==3?Integer.parseInt(p[2]):0;n>0;n--)all.add(p[0]+"."+p[1]+"."+n);all.add(p[0]+"."+p[1]);all.remove(version);return all;
    }
    private List<Offer>ask(String project,List<String>versions,boolean exact)throws Exception{
        List<Offer>release=new ArrayList<>(),beta=new ArrayList<>();if(versions.isEmpty())return release;
        for(Object row:Json.array(w.get(LauncherServicesWorker.MODRINTH+"/project/"+project+"/version?loaders="+LauncherServicesWorker.enc("[\"fabric\"]")+"&game_versions="+LauncherServicesWorker.enc(Json.encode(versions))+"&include_changelog=false"))){
            Map<String,Object>v=Json.object(row);List<Object>games=Json.array(v.get("game_versions"));if(!project.equals(Json.text(v,"project_id",""))||!Json.array(v.get("loaders")).contains("fabric")||versions.stream().noneMatch(games::contains))continue;
            String type=Json.text(v,"version_type","");Map<String,Object>file;try{file=LauncherServicesWorker.primary(v);}catch(IOException noJar){continue;}
            if(type.equals("release"))release.add(new Offer(v,file,exact));else if(type.equals("beta"))beta.add(new Offer(v,file,exact));
        }
        List<Offer>all=release.isEmpty()?beta:release;all.sort((a,b)->published(b).compareTo(published(a)));return new ArrayList<>(all.subList(0,Math.min(PER_PROJECT,all.size())));
    }
    private static String published(Offer o){Object t=o.version.get("date_published");return t instanceof String?(String)t:"";}
    /** Newest first. Mods for a neighbour version are only looked at when there is nothing for this one. */
    private List<Offer>offers(String project)throws Exception{
        List<Offer>all=offers.get(project);if(all!=null)return all;
        all=ask(project,Arrays.asList(minecraft),true);if(all.isEmpty())all=ask(project,line(minecraft),false);offers.put(project,all);return all;
    }
    /** Downloads and reads one mod. Null: it does not fit, for a reason in the file itself. */
    private ModFile open(Offer o,String project)throws Exception{
        if(o.mod!=null||o.bad)return o.mod;if(++jars>MAX_JARS)return null;o.bad=true;ModFile m;
        try{m=new ModFile(w.download(Json.text(o.file,"url",""),Json.text(Json.object(o.file.get("hashes")),"sha512",""),"SHA-512",Json.number(o.file,"size",-1)));}
        catch(LauncherServicesWorker.Stopped|LauncherServicesWorker.NetworkProblem|FileSystemException e){throw e;}
        catch(IOException|RuntimeException e){String why=String.valueOf(e.getMessage());if(why.startsWith("Incomplete download")||why.matches("Download failed \\(HTTP (429|5..)\\)"))throw e;say(o,why);return null;}
        // Controlify files do not always say that they need Fabric API; without it the game ends at its start.
        // 2.83: on every route. On 26.4 the set with Iris left Fabric API out and the game stopped at once.
        if(m.info.id.equals("controlify")&&!m.info.depends.containsKey("fabric"))m.info.depends.putIfAbsent("fabric-api","*");
        // Controlify carries libraries for PCs that are never loaded on the PS4. Any other mod with such files needs them.
        if(m.desktop&&!project.equals(CONTROLIFY)){say(o,"needs a PC");return null;}
        if(!m.info.client||!fitsSystem(m.info)||!o.exact&&!m.info.depends.containsKey("minecraft")){say(o,"another Minecraft, Java or Fabric version");return null;}
        if(project.equals(CONTROLIFY)&&route.equals("port25")&&(!FabricRange.fits(link.get("minecraft"),system.get("minecraft"))||!ModFile.fitsLink(m.path,linkRule))){say(o,"the PS4 controller link does not fit");return null;}
        o.bad=false;o.mod=m;return m;
    }
    private static void say(Offer o,String why)throws IOException{System.out.println("AUTO_MODS skipped "+LauncherServicesWorker.flat(Json.text(o.file,"filename",""),120)+": "+LauncherServicesWorker.flat(why,160));}
    private boolean fitsSystem(ModFile.Info i){
        try{
            for(Map.Entry<String,Object>d:i.depends.entrySet())if(system.containsKey(d.getKey())&&!FabricRange.fits(d.getValue(),system.get(d.getKey())))return false;
            for(Map.Entry<String,Object>b:i.breaks.entrySet())if(system.containsKey(b.getKey())&&FabricRange.fits(b.getValue(),system.get(b.getKey())))return false;
            return true;
        }catch(IOException oddRange){return false;}
    }
    private List<ModFile.Info>active(ModFile m){List<ModFile.Info>all=new ArrayList<>();all.add(m.info);for(ModFile.Info i:m.packed)if(fitsSystem(i))all.add(i);return all;}
    /** Everything Fabric would find with these files: id to versions. */
    private Map<String,List<String>>present(List<ModFile>files){
        Map<String,List<String>>all=new HashMap<>();for(Map.Entry<String,String>s:system.entrySet())all.computeIfAbsent(s.getKey(),k->new ArrayList<>()).add(s.getValue());
        for(ModFile m:files)for(ModFile.Info i:active(m)){all.computeIfAbsent(i.id,k->new ArrayList<>()).add(i.version);for(String p:i.provides)all.computeIfAbsent(p,k->new ArrayList<>()).add(i.version);}return all;
    }
    private static boolean any(Object range,List<String>versions,boolean odd){if(versions!=null)for(String v:versions)try{if(FabricRange.fits(range,v))return true;}catch(IOException oddRange){return odd;}return false;}
    /** What Fabric would complain about with these files together. */
    private Set<String>problems(List<ModFile>files){
        Map<String,List<String>>present=present(files);Set<String>all=new HashSet<>();
        for(ModFile m:files){
            for(Map.Entry<String,Object>d:m.info.depends.entrySet())if(!any(d.getValue(),present.get(d.getKey()),false))all.add(m.info.id+" needs "+d.getKey());
            for(ModFile.Info i:active(m))for(Map.Entry<String,Object>b:i.breaks.entrySet())if(!b.getKey().equals(i.id)&&any(b.getValue(),present.get(b.getKey()),false))all.add(i.id+" breaks "+b.getKey());
        }
        return all;
    }
    /** Adds the libraries the chosen mods need, or returns null. Order: the chosen mods, then their libraries. */
    private List<ModFile>complete(List<ModFile>chosen)throws Exception{
        if(++steps>MAX_STEPS)return null;w.progress("install-mods",jars,0,"");
        List<ModFile>files=new ArrayList<>(theirs);files.addAll(chosen);Map<String,List<String>>present=present(files);
        for(ModFile m:chosen)for(Map.Entry<String,Object>need:m.info.depends.entrySet()){
            if(any(need.getValue(),present.get(need.getKey()),false))continue;
            String project=project(need.getKey());if(project.isEmpty()||system.containsKey(need.getKey()))return null;
            for(Offer o:offers(project)){
                ModFile lib=open(o,project);if(lib==null||away.contains(lib.info.id)||has(files,lib.info.id))continue;
                boolean helps=false;for(ModFile.Info i:active(lib))if(i.id.equals(need.getKey())||i.provides.contains(need.getKey()))helps|=any(need.getValue(),Arrays.asList(i.version),false);if(!helps)continue;
                List<ModFile>more=new ArrayList<>(chosen);more.add(lib);more=complete(more);if(more!=null)return more;
            }
            return null;
        }
        Set<String>now=problems(files);now.removeAll(accepted);return now.isEmpty()?chosen:null;
    }
    private static boolean has(List<ModFile>files,String id){for(ModFile m:files)if(m.info.id.equals(id))return true;return false;}
    private List<ModFile>with(ModFile...mods)throws Exception{return complete(new ArrayList<>(Arrays.asList(mods)));}

    private List<Entry>entries(List<ModFile>set)throws Exception{
        List<Entry>all=new ArrayList<>();
        for(ModFile m:set){
            String name="";for(List<Offer>list:offers.values())for(Offer o:list)if(o.mod==m)name=Json.text(o.file,"filename","");
            if(!name.matches("[A-Za-z0-9][A-Za-z0-9._+-]{0,120}\\.jar")){String v=m.info.version.replaceAll("[^A-Za-z0-9._+-]","_");name=m.info.id+"-"+v.substring(0,Math.min(50,v.length()))+".jar";}
            all.add(new Entry(name,LauncherServicesWorker.hash(m.path,"SHA-256"),m.info.id));
        }
        return all;
    }
    /** Mods of one kind that work here on their own, newest first. A later project counts only when the earlier have none. */
    private List<ModFile>roots(String...projects)throws Exception{
        List<ModFile>usable=new ArrayList<>();
        for(String project:projects){for(Offer o:offers(project)){ModFile m=open(o,project);if(m==null||away.contains(m.info.id)||part(m.info.id).isEmpty())continue;if(with(m)!=null)usable.add(m);if(usable.size()==PER_KIND)break;}if(!usable.isEmpty())break;}
        return usable;
    }

    /** 2.83: Iris for the shaders. It names the exact Sodium it was made for, so the three are chosen together. Null: the game goes without. */
    private List<ModFile>shaders(List<ModFile>sodium,List<ModFile>pads,List<ModFile>irises)throws Exception{
        if(sodium.isEmpty()||has(theirs,"iris")||away.contains("iris"))return null;
        for(Offer o:offers(IRIS)){if(irises.size()==PER_KIND)break;ModFile m=open(o,IRIS);if(m!=null&&m.info.id.equals("iris"))irises.add(m);}
        for(ModFile s:sodium)for(ModFile i:irises){if(pads.isEmpty()){List<ModFile>t=with(s,i);if(t!=null)return t;}for(ModFile c:pads){List<ModFile>t=with(s,c,i);if(t!=null)return t;}}
        return null;
    }

    /** mods.auto */
    static Object run(LauncherServicesWorker w,Map<String,Object>q)throws Exception{
        String[]say=new String[1];AutoMods a=open(w,q,say);
        if(a==null){}
        else if(a.ini==null&&a.route.equals("port25")&&a.started())say[0]="Start this game once first. Then its mods are kept up to date.";
        else if(a.ini!=null&&!"auto".equals(a.ini.getProperty("mode")))say[0]="Updates are off for this game. Nothing was changed.";
        else if(!a.system())say[0]="This AliLauncher has no mods for Minecraft "+a.minecraft+".";
        else say[0]=a.update();
        String shaders=ShaderSet.add(w,Json.text(q,"instanceId",""));if(!shaders.isEmpty())say[0]+=" "+shaders;
        return Json.map("instanceId",Json.text(q,"instanceId",""),"message",say[0]);
    }

    private String update()throws Exception{
        boolean first=ini==null;Properties p=first?fresh():(Properties)ini.clone();List<Entry>current=prune(p),good=parse(p.getProperty("good"));
        theirs=players(current);away=words(p.getProperty("removed"));
        // Trouble the player's own mods already have is the player's choice and never stops an update.
        List<ModFile>before=new ArrayList<>(theirs);for(Entry e:current)before.add(new ModFile(mods.resolve(e.file)));
        // What our present mods solve for them is not trouble: a new set must solve it too.
        Set<String>strict=new HashSet<>(),alone=problems(theirs);for(String s:problems(before))if(has(theirs,s.substring(0,s.indexOf(' '))))strict.add(s);
        Set<String>wanted=missing(new ArrayList<>(),theirs,away);List<ModFile>sodium=new ArrayList<>(),pads=new ArrayList<>(),irises=new ArrayList<>();
        List<List<ModFile>>tries=new ArrayList<>();
        try{
            accepted=without(strict,alone,"sodium");if(wanted.contains("sodium"))sodium=roots(SODIUM);
            accepted=without(strict,alone,"controller");if(wanted.contains("controller"))pads=route.equals("port25")?roots(CONTROLIFY):roots(CONTROLIFY,MIDNIGHT,LAMBDA);
            accepted=strict;
            // The newest pair that works together. When that one was blocked, one of the two alone is tried, never every older pair.
            List<ModFile>both=null;for(ModFile s:sodium)for(ModFile c:pads)if(both==null)both=with(s,c);
            List<ModFile>three=null;try{if(both!=null||pads.isEmpty())three=shaders(sodium,pads,irises);}catch(LauncherServicesWorker.Stopped e){throw e;}catch(IOException e){System.out.println("AUTO_MODS no Iris: "+LauncherServicesWorker.flat(String.valueOf(e.getMessage()),160));}
            if(three!=null)tries.add(three);
            if(both!=null)tries.add(both);
            if(both==null||current.isEmpty()){if(!sodium.isEmpty())tries.add(with(sodium.get(0)));if(!pads.isEmpty())tries.add(with(pads.get(0)));}
        }catch(LauncherServicesWorker.NetworkProblem offline){
            if(!first)throw offline;
            // The game starts anyway, 26.4 with the mods of the package. The launcher asks again at its next start.
            save(p);return "No internet, so the newest mods could not be added yet. They come when there is internet.";
        }
        Set<String>blocked=words(p.getProperty("blocked"));List<ModFile>best=null;List<Entry>set=new ArrayList<>();boolean refused=false;
        for(List<ModFile>t:tries){if(t==null||best!=null)continue;List<Entry>e=entries(t);if(blocked.contains(hash(e)))refused=true;else{best=t;set=e;}}
        p.setProperty("lastCheck",Long.toString(System.currentTimeMillis()/1000));
        if(best==null||!better(current,set,sodium,pads,irises)){
            Set<String>missing=missing(current,theirs,away);p.setProperty("missing",String.join(",",missing));save(p);
            return missing.isEmpty()?"The mods of this game are up to date.":refused?"The newest mods did not work in this game. AliLauncher waits for newer ones.":later(missing);
        }
        Set<String>missing=missing(set,theirs,away);p.setProperty("missing",String.join(",",missing));p.setProperty("mods",text(set));p.setProperty("state","candidate");p.setProperty("fails","0");
        place(current,set,best,p);
        if(route.equals("port17")&&current.isEmpty()&&good.isEmpty())for(ModFile m:best)if(m.info.id.equals("sodium"))settings(m.path);
        List<String>names=new ArrayList<>();for(ModFile m:best)if(NAMES.containsKey(m.info.id))names.add(NAMES.get(m.info.id)+" "+m.info.version.replaceFirst("\\+.*$","").replaceFirst("^mc[0-9.]+-",""));
        return (current.isEmpty()?"Added: ":"Updated: ")+String.join(" and ",names)+"."+(missing.isEmpty()?"":" "+later(missing));
    }
    /** While one kind is looked at alone, a player's mod may still miss the other kind. */
    private static Set<String>without(Set<String>strict,Set<String>alone,String kind){
        Set<String>all=new HashSet<>(strict);for(String s:alone)if(!s.contains(" needs ")||!part(s.substring(s.lastIndexOf(' ')+1)).equals(kind))all.add(s);return all;
    }
    private String later(Set<String>missing){
        boolean both=missing.size()==2;
        return (both?"Sodium and the controller mod are":missing.contains("sodium")?"Sodium is":"The controller mod is")+" not out for "+minecraft+" yet. AliLauncher adds "+(both?"them":"it")+" later."+(missing.contains("controller")?" Your controller works without it.":"");
    }
    /** Only for a newer Sodium or controller mod, or one that was missing; never to lose one, and never only for a library. */
    private static boolean better(List<Entry>current,List<Entry>set,List<ModFile>sodium,List<ModFile>pads,List<ModFile>irises)throws Exception{
        Map<String,String>had=new HashMap<>(),gets=new HashMap<>();for(Entry e:current)if(!part(e.id).isEmpty())had.put(part(e.id),e.sha);for(Entry e:set)if(!part(e.id).isEmpty())gets.put(part(e.id),e.sha);
        if(!gets.keySet().containsAll(had.keySet()))return false;if(gets.size()>had.size())return true;boolean newer=false;
        for(Map.Entry<String,String>h:had.entrySet()){
            if(h.getValue().equals(gets.get(h.getKey())))continue;int was=-1,is=-1,n=0;
            for(ModFile m:h.getKey().equals("sodium")?sodium:h.getKey().equals("shaders")?irises:pads){String sha=LauncherServicesWorker.hash(m.path,"SHA-256");if(sha.equals(h.getValue()))was=n;if(sha.equals(gets.get(h.getKey())))is=n;n++;}
            if(was>=0&&was<is)return false;newer=true; // further down in the list, or not offered any more
        }
        return newer;
    }
    /** The new files are in place together with their list, or nothing changed. */
    private void place(List<Entry>old,List<Entry>set,List<ModFile>from,Properties p)throws Exception{
        Path next=instance.resolve(NEXT);
        try(LauncherServicesWorker.ModsTransaction tx=w.new ModsTransaction(instance)){
            Set<String>stay=set.stream().map(Entry::toString).collect(Collectors.toSet());
            for(Entry e:old)if(!stay.contains(e.toString())&&intact(tx.stage,e))Files.delete(tx.stage.resolve(e.file));
            for(int n=0;n<set.size();n++){
                Entry e=set.get(n);Path to=LauncherServicesWorker.relative(tx.stage,e.file);if(intact(tx.stage,e))continue;
                if(Files.exists(to,LinkOption.NOFOLLOW_LINKS))throw new IOException("Your own file "+e.file+" is in the way. Nothing was changed.");
                LauncherServicesWorker.streamCopy(from.get(n).path,to);if(!intact(tx.stage,e))throw new IOException("A mod could not be saved. Nothing was changed.");
            }
            LauncherServicesWorker.atomic(next,text(p));
            try{tx.commit();}finally{if(!tx.committed&&!set.stream().allMatch(e->intact(mods,e)))Files.deleteIfExists(next);}
        }
        Files.move(next,instance.resolve(FILE),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);ini=p;
    }
    private void settings(Path jar){
        try{Path file=instance.resolve("game/config/sodium-options.json");String text=ModFile.sodiumOptions(jar);if(text.isEmpty()||Files.exists(file,LinkOption.NOFOLLOW_LINKS))return;w.mkdir(file.getParent());LauncherServicesWorker.atomic(file,text);}
        catch(IOException notNeeded){System.err.println("AUTO_MODS sodium settings not written");}
    }

    // Backups

    /** The list for a backup; empty when there is none or it is too long. */
    static String exported(Path instance){try{String t=LauncherServicesWorker.readText(instance.resolve(FILE),4096);return t.chars().allMatch(c->c==10||c>=32&&c<127)?t:"";}catch(IOException none){return "";}}
    /** In a game that came back from a backup: the list, when it belongs to this version and these files. */
    static void restored(Path instance,String minecraft,String text){
        try{
            if(text.isEmpty()||text.length()>4096)return;Properties p=new Properties();p.load(new StringReader(text));Path mods=instance.resolve("game/mods"),store=instance.resolve(GOOD);
            if(!"1".equals(p.getProperty("schema"))||!minecraft.equals(p.getProperty("minecraft")))return;List<Entry>set=parse(p.getProperty("mods")),good=parse(p.getProperty("good"));
            boolean whole=!good.isEmpty()&&good.stream().allMatch(e->intact(mods,e));
            if(whole){Files.createDirectories(store);for(Entry e:good)LauncherServicesWorker.streamCopy(mods.resolve(e.file),store.resolve(e.file));}else p.setProperty("good","");
            if(!set.isEmpty()&&!whole&&"good".equals(p.getProperty("state"))){p.setProperty("state","candidate");p.setProperty("fails","0");}
            LauncherServicesWorker.atomic(instance.resolve(FILE),text(p));
        }catch(Exception unusable){System.err.println("AUTO_MODS list of the backup not used");}
    }
}
