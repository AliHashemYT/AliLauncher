"""AliLauncher, created and maintained by AliHashemYT. 2.71: builds the launcher service (Java) into the launch jar.

2.71, sources in services/java:
- Every Minecraft version in one list, with a plain sentence each (VersionCatalog).
- New versions are checked on the PS4 against the parts this package has, and installed (Game25Admission,
  Official25Install, Generic17Install).
- Sodium and a controller mod, always the newest that fit (AutoMods).
- Backups and USB copies work for every version this launcher can start.
The game route of Java 17 (generic17/java and generic17/jar-patches.py) is compiled into the same jar.
2.69 (still here): Get Mods in 1.20.1 keeps the PS4 versions, USB mods by range, backups come back as a working game.
"""
import importlib.util
import zipfile
from pathlib import Path

from common import ROOT, bind, run

JDK = ROOT / '.deps/jdk-17.0.16+8/bin'
JMODS = Path('D:/PS4-Java-Builds/java-minecraft-world-image-v3/run-20261021T100349518405Z/jmods')
HERE = Path(__file__).resolve().parent
GENERIC = HERE.parent / 'generic17'
SOURCES = {'LauncherServicesWorker': ROOT / 'native/launcher-v251/services/LauncherServicesWorker.java',
           'UsbContent': ROOT / 'native/launcher-v251/services/UsbContent.java'}


def once(t, a, b):
    assert t.count(a) == 1, (t.count(a), a[:140])
    return t.replace(a, b)


HELPERS = r'''    /** 2.69: the PS4 patches for 1.20.1 were written for exactly these bundled mods. */
    static final Set<String>PINNED_MODS=new HashSet<>(Arrays.asList("sodium","iris","controlify","immediatelyfast"));
    /** The id and version of every enabled mod in a folder, with the names it "provides". */
    static Map<String,Map<String,Object>> enabledMods(Path mods)throws IOException{
        Map<String,Map<String,Object>>all=new LinkedHashMap<>();if(!Files.isDirectory(mods,LinkOption.NOFOLLOW_LINKS))return all;
        try(DirectoryStream<Path>files=Files.newDirectoryStream(mods,"*.jar")){for(Path f:files){Map<String,Object>m=fabricInfo(f);String id=Json.text(m,"id","");if(!id.isEmpty())all.put(id,m);}}return all;
    }
    static Map<String,Object> fabricInfo(Path jar){
        try(ZipFile zip=new ZipFile(jar.toFile())){ZipEntry e=zip.getEntry("fabric.mod.json");if(e==null||e.getSize()>1024*1024)return new LinkedHashMap<>();try(InputStream in=zip.getInputStream(e)){return Json.object(Json.parse(new String(in.readNBytes(1024*1024+1),StandardCharsets.UTF_8)));}}
        catch(Exception unreadable){return new LinkedHashMap<>();} // inspectMod reports broken files; this only compares versions
    }
    /** What one mod's own "depends" and "breaks" say against the versions of other mods. Only clear mismatches are listed. */
    static Set<String> clashes(Map<String,Object>mod,Map<String,Map<String,Object>>others)throws IOException{
        Set<String>found=new LinkedHashSet<>();String name=Json.text(mod,"name",Json.text(mod,"id","This mod"));
        Map<String,String>versions=new HashMap<>();for(Map.Entry<String,Map<String,Object>>o:others.entrySet()){String v=Json.text(o.getValue(),"version","");versions.put(o.getKey(),v);if(o.getValue().get("provides") instanceof List)for(Object p:Json.array(o.getValue().get("provides")))if(p instanceof String)versions.putIfAbsent((String)p,v);}
        for(String kind:new String[]{"depends","breaks"})if(mod.get(kind) instanceof Map)for(Map.Entry<String,Object>want:Json.object(mod.get(kind)).entrySet()){
            String have=versions.get(want.getKey());if(have==null||want.getKey().equals(Json.text(mod,"id","")))continue;Boolean fits=versionFits(anyOf(want.getValue()),have);
            if(fits==null||fits==kind.equals("depends"))continue;
            found.add(PINNED_MODS.contains(want.getKey())?name+" needs another version of "+want.getKey()+" than the one that works on the PS4. Nothing was changed.":name+" does not work with the "+want.getKey()+" in this game. Nothing was changed.");
        }return found;
    }
    static Set<String> clashes(Path mods)throws IOException{Map<String,Map<String,Object>>all=enabledMods(mods);Set<String>found=new LinkedHashSet<>();for(Map<String,Object>m:all.values())found.addAll(clashes(m,all));return found;}
    /** null: one of the two is not a plain number version, so nothing can be said. */
    static Boolean versionFits(String predicate,String version){
        int plus=version.indexOf('+');String plain=plus>0?version.substring(0,plus):version;if(release(plain)==null)return null;String p=predicate.replaceAll("\\+[0-9A-Za-z.-]*","");if(p.trim().isEmpty())return true;
        for(String term:p.replace("||"," ").trim().replaceAll("([<>=~^])\\s+","$1").split("\\s+"))if(!term.equals("*")&&!term.matches("(>=|<=|>|<|~|\\^)?[0-9]{1,6}(\\.[0-9]{1,6}){0,3}(-[0-9A-Za-z.-]*)?")&&!term.matches("=?[0-9]{1,6}(\\.[0-9]{1,6}){0,3}(-[0-9A-Za-z.-]*)?")&&!term.matches("=?[0-9]{1,6}(\\.[0-9]{1,6}){0,2}\\.[xX*]"))return null;
        return minecraftMatches(p,plain);
    }
    static long[] numbers(String version){
        String v=version.replaceFirst("^(mc)?1\\.20(\\.1)?-","");int cut=v.indexOf('+');if(cut>0)v=v.substring(0,cut);
        List<Long>out=new ArrayList<>();for(String part:v.split("[^0-9]+"))if(!part.isEmpty())out.add(Long.parseLong(part.length()>15?part.substring(0,15):part));
        long[]r=new long[out.size()];for(int n=0;n<r.length;n++)r[n]=out.get(n);return r;
    }
    static int compareVersions(String a,String b){
        long[]x=numbers(a),y=numbers(b);if(x.length==0||y.length==0)return -1;
        for(int n=0;n<Math.max(x.length,y.length);n++){long i=n<x.length?x[n]:0,j=n<y.length?y[n]:0;if(i!=j)return i<j?-1:1;}return 0;
    }
    /** A Fabric "depends.minecraft" value ("1.20.x", ">=1.20 <1.21", "~1.20.1", alternatives joined with ||) against one release. */
    static boolean minecraftMatches(String predicate,String mc){
        if(predicate.trim().isEmpty())return true;long[]have=release(mc);if(have==null)return false;
        for(String option:predicate.split("\\|\\|")){boolean all=true,any=false;for(String term:option.trim().replaceAll("([<>=~^])\\s+","$1").split("\\s+")){if(term.isEmpty())continue;any=true;all&=term(term,have);}if(any&&all)return true;}return false;
    }
    static long[] release(String v){
        int cut=v.indexOf('-');if(cut>=0)v=v.substring(0,cut);if(!v.matches("[0-9]{1,6}(\\.[0-9]{1,6}){0,3}"))return null;
        String[]p=v.split("\\.");long[]r=new long[4];for(int n=0;n<p.length;n++)r[n]=Long.parseLong(p[n]);return r;
    }
    private static boolean term(String t,long[]have){
        if(t.equals("*"))return true;String op="";for(String o:new String[]{">=","<=",">","<","=","~","^"})if(t.startsWith(o)){op=o;break;}String v=t.substring(op.length());
        if(v.matches("[0-9.]+\\.[xX*]")){String base=v.substring(0,v.length()-2);long[]w=release(base);if(w==null)return false;int parts=base.split("\\.").length;for(int n=0;n<parts;n++)if(have[n]!=w[n])return false;return op.isEmpty()||op.equals("=");}
        long[]w=release(v);if(w==null)return false;int c=Arrays.compare(have,w);
        // "<1.21-" and "<1.21" both mean: before 1.21. Only full releases are compared here.
        switch(op){case ">=":return c>=0;case "<=":return c<=0;case ">":return c>0;case "<":return c<0;case "~":return c>=0&&have[0]==w[0]&&have[1]==w[1];case "^":return c>=0&&have[0]==w[0];default:return c==0;}
    }
    Object install(Map<String,Object>q)throws Exception{
'''

LOOP_OLD_START = '                // Adopt an identical bundled/local upstream JAR instead of installing\n'
LOOP_OLD_END = '                for(String key:adopt)records.remove(key);\n'
LOOP_NEW = r'''                // An identical local JAR is adopted. A bundled or USB copy of the same mod stays when it is
                // pinned or at least as new; an older one is replaced, because the new mod needs the newer one.
                List<String>adopt=new ArrayList<>(),replace=new ArrayList<>();String keep="",modId=Json.text(audit,"modId","");boolean main=e.getKey().equals(graph.keySet().iterator().next());Map<String,Object>info=fabricInfo(object);
                for(Map.Entry<String,Object>other:records.entrySet()){
                    Map<String,Object>old=Json.object(other.getValue());String oldName=Json.text(old,"filename","");boolean same=other.getKey().equals(e.getKey()),local=Json.flag(old,"localFile",false),on=Json.flag(old,"enabled",true);
                    if(same&&!local&&(main||!on))continue;
                    Object oldAudit=old.get("audit");if(!(oldAudit instanceof Map)){Path oldFile=relative(tx.stage,oldName+(on?"":".disabled"));oldAudit=inspectMod(oldFile);old.put("audit",oldAudit);}
                    boolean sameName=oldName.equals(filename),sameId=Json.text(Json.object(oldAudit),"modId","").equals(modId);
                    if(sameId&&!on&&PINNED_MODS.contains(modId))throw new IOException("Turn on "+modId+" in Mods first. This mod needs it.");
                    String had=Json.text(Json.object(oldAudit),"modVersion",Json.text(old,"version","")),offered=Json.text(audit,"modVersion","");
                    // Another mod only needs this one: a newer copy that is already there does the job.
                    if(same&&!local){if(sameId&&!enabled||sameId&&compareVersions(had,offered)>=0)keep=other.getKey();continue;}
                    if(!sameName&&!(sameId&&on))continue;
                    if(!same&&local&&sameName&&on==enabled&&digest.equals(Json.text(old,"sha512",""))){adopt.add(other.getKey());continue;}
                    if(!local||!sameId)throw new IOException("Another installed version of "+(modId.isEmpty()?filename:modId)+" exists. Disable or uninstall it in Installed Mods first.");
                    if(on&&(PINNED_MODS.contains(modId)||unsupported||!clashes(info,pins).isEmpty()||compareVersions(had,offered)>=0))keep=other.getKey();
                    else if(!same)replace.add(other.getKey());
                }
                if(!keep.isEmpty()){Object old=records.remove(keep);records.put(e.getKey(),old);kept.add(modId);progress("install-mods",++done,graph.size(),"Staging mods and required dependencies");continue;}
                for(String key:replace){Map<String,Object>old=Json.object(records.remove(key));Files.delete(relative(tx.stage,Json.text(old,"filename","")+(Json.flag(old,"enabled",true)?"":".disabled")));updated.add(modId);}
                for(String key:adopt)records.remove(key);
'''


GRAPH = r'''    /** Required mods that are missing and forbidden ones that are there, by the website's dependency lists. */
    static Set<String> graphProblems(Map<String,Object>result)throws IOException{
        Set<String>problems=new LinkedHashSet<>();
        for(Map.Entry<String,Object>entry:result.entrySet()){Map<String,Object>v=Json.object(entry.getValue());if(!Json.flag(v,"enabled",true))continue;Object deps=v.get("dependencies");if(deps==null)continue;
            for(Object dependency:Json.array(deps)){Map<String,Object>d=Json.object(dependency);String type=Json.text(d,"dependency_type","");boolean required=type.equals("required");if(!required&&!type.equals("incompatible"))continue;String project=Json.text(d,"project_id",""),version=Json.text(d,"version_id","");boolean present=false;
                for(Map.Entry<String,Object>other:result.entrySet()){Map<String,Object>m=Json.object(other.getValue());if(!Json.flag(m,"enabled",true))continue;
                    // Any version of a needed mod counts here; clashes() compares the real version ranges.
                    boolean byId=!version.isEmpty()&&version.equals(Json.text(m,"versionId","")),byProject=!project.isEmpty()&&project.equals(other.getKey());if(byId||byProject&&(required||version.isEmpty())){present=true;break;}}
                if(required!=present)problems.add((required?"R ":"I ")+entry.getKey()+" "+project+" "+version);}}
        return problems;
    }
    static void validateGraph(Map<String,Object>result)throws IOException{validateGraph(result,Collections.emptySet());}
    /** Problems that were there before do not stop a change that has nothing to do with them. */
    static void validateGraph(Map<String,Object>result,Set<String>before)throws IOException{
        for(String problem:graphProblems(result))if(!before.contains(problem))throw new IOException(problem.startsWith("R")?"This change would disable or remove a required mod dependency":"Installed mods declare an incompatible dependency");
    }
'''

RECOVER = r'''    static void presentOnly(Map<String,Object>records,Path mods)throws IOException{
        for(Iterator<Map.Entry<String,Object>>it=records.entrySet().iterator();it.hasNext();){Map<String,Object>m=Json.object(it.next().getValue());String name=Json.text(m,"filename","");if(name.isEmpty())continue;Path on=relative(mods,name),off=relative(mods,name+".disabled");boolean enabled=Json.flag(m,"enabled",true);
            if(Files.exists(enabled?on:off,LinkOption.NOFOLLOW_LINKS))continue;if(Files.exists(enabled?off:on,LinkOption.NOFOLLOW_LINKS))m.put("enabled",!enabled);else it.remove();}
    }
    /** Finishes or undoes a mod change that a power cut stopped. mods.staging only still exists when the new folder was not in place yet. */
    void recoverMods(Path instance)throws IOException{
        Path journal=instance.resolve("mods-transaction.json"),live=instance.resolve("game/mods"),stage=instance.resolve("game/mods.staging"),previous=instance.resolve("game/mods.previous");
        checked(root,live);checked(root,stage);checked(root,previous);if(!Files.exists(journal,LinkOption.NOFOLLOW_LINKS))return;
        String phase=Json.text(Json.object(Json.parse(readText(journal,8192))),"phase","");if(!phase.equals("staged")&&!phase.equals("committing")&&!phase.equals("committed"))throw new IOException("Unknown mod transaction state");
        if(Files.isDirectory(previous,LinkOption.NOFOLLOW_LINKS)){
            if(!Files.exists(live,LinkOption.NOFOLLOW_LINKS))moveNew(previous,live);
            else if(phase.equals("committing")&&Files.isDirectory(stage,LinkOption.NOFOLLOW_LINKS)){ // the game made an empty mods folder meanwhile
                Path made=instance.resolve("game/mods.made-"+System.currentTimeMillis());moveNew(live,made);moveNew(previous,live);
                List<Path>extra=new ArrayList<>();try(DirectoryStream<Path>files=Files.newDirectoryStream(made)){for(Path f:files)extra.add(f);}boolean all=true;for(Path f:extra){Path to=live.resolve(f.getFileName().toString());if(Files.exists(to,LinkOption.NOFOLLOW_LINKS))all=false;else moveNew(f,to);}if(all)Files.delete(made);
            }
        }
        if(!Files.isDirectory(live,LinkOption.NOFOLLOW_LINKS))throw new IOException("Mod transaction recovery needs attention");Files.delete(journal);
    }
'''


def worker(t):
    t = once(t, '    Object install(Map<String,Object>q)throws Exception{\n', HELPERS)
    t = once(t, 'Map<String,Object>records=observedMods(instance);int done=0;', 'Map<String,Object>records=observedMods(instance);int done=0;List<String>kept=new ArrayList<>(),updated=new ArrayList<>(),off=new ArrayList<>();String root=Json.text(Json.object(graph.values().iterator().next()),"project_id","");')
    a = t.index(LOOP_OLD_START)
    b = t.index(LOOP_OLD_END, a) + len(LOOP_OLD_END)
    t = t[:a] + LOOP_NEW + t[b:]
    t = once(t, 'records.put(e.getKey(),Json.map("versionId",Json.text(v,"id","")', 'if(unsupported)off.add(modId);records.put(e.getKey(),Json.map("versionId",Json.text(v,"id","")')
    t = once(t, '        return Json.map("instanceId",instance.getFileName().toString(),"installed",records,"changed",done,"ps4Verified",false);',
             '        Object main=records.get(root);String say=kept.size()==graph.size()?"You already have this mod.":!off.isEmpty()?"Added, but turned off: this mod needs a PC. ("+String.join(", ",off)+")":"Done. The mod is installed."+(updated.isEmpty()?"":" Also updated: "+String.join(", ",updated)+".");\n'
             '        return Json.map("instanceId",instance.getFileName().toString(),"installed",records,"changed",done,"message",say,"ps4Verified",false);')
    t = t.replace('        Object main=records.get(root);String say=', '        String say=').replace('String root=Json.text(Json.object(graph.values().iterator().next()),"project_id","");', '')
    t = once(t, '        try(ModsTransaction tx=new ModsTransaction(instance)){\n            for(Map.Entry<String,Map<String,Object>>e:graph.entrySet()){',
             '        Set<String>before=graphProblems(records);\n        try(ModsTransaction tx=new ModsTransaction(instance)){\n            Map<String,Map<String,Object>>pins=enabledMods(tx.live);pins.keySet().retainAll(PINNED_MODS);\n            for(Map.Entry<String,Map<String,Object>>e:graph.entrySet()){')
    # The mods that end up in the folder must fit together by their own rules, not only by the website's list.
    t = once(t, '            }\n            validateGraph(records);', '            }\n            validateGraph(records,before);Set<String>clash=clashes(tx.stage);if(!clash.isEmpty())clash.removeAll(clashes(tx.live));if(!clash.isEmpty())throw new IOException(clash.iterator().next());')
    t = once(t, 'if(!records.containsKey(project))throw new IOException("Mod is not managed by this instance");', 'if(!records.containsKey(project))throw new IOException("Mod is not managed by this instance");Set<String>earlier=graphProblems(records);')
    t = once(t, 'v.put("enabled",enabled);}\n            validateGraph(records);', 'v.put("enabled",enabled);}\n            validateGraph(records,earlier);')
    # Two mods may name different versions of one library; the newer release serves both.
    t = once(t, 'if(old!=null&&!versionId.equals(Json.text(old,"id","")))throw new IOException("Conflicting required versions of one mod");',
             'if(old!=null&&!versionId.equals(Json.text(old,"id",""))){String a=Json.text(old,"date_published",""),b=Json.text(v,"date_published","");if(a.isEmpty()||b.isEmpty()||project.equals(graph.keySet().iterator().next()))throw new IOException("Conflicting required versions of one mod");if(a.compareTo(b)>=0)return;}')
    a = t.index('    static void validateGraph(Map<String,Object>result)throws IOException{\n')
    b = t.index('    static void streamCopy(', a)
    t = t[:a] + GRAPH + t[b:]
    # A power cut must neither block the next save nor cost a mods folder.
    t = once(t, 'if(Files.exists(t,LinkOption.NOFOLLOW_LINKS))throw new IOException("Incomplete metadata write requires recovery");',
             'if(Files.exists(t,LinkOption.NOFOLLOW_LINKS)){if(!Files.isRegularFile(t,LinkOption.NOFOLLOW_LINKS))throw new IOException("Incomplete metadata write requires recovery");Files.delete(t);}')
    a = t.index('        void recover()throws IOException{\n')
    b = t.index('        void commit()throws IOException{', a)
    t = t[:a] + '        void recover()throws IOException{recoverMods(instance);}\n' + t[b:]
    t = once(t, '    final class ModsTransaction implements AutoCloseable{\n', RECOVER + '    final class ModsTransaction implements AutoCloseable{\n')
    t = once(t, '        Path p=instance.resolve("game/mods/.orbiscraft-installed.json");', '        recoverMods(instance);Path p=instance.resolve("game/mods/.orbiscraft-installed.json");')
    # Files and USB can delete or rename a mod behind the list's back.
    t = once(t, 'Map<String,Object>records=installed(p);Set<String>managed=', 'Map<String,Object>records=installed(p);presentOnly(records,p.resolve("game/mods"));Set<String>managed=')
    # Our own backups may hold two names that differ only by case: the PS4 allows them.
    t = once(t, 'if(!names.add(name.toLowerCase(Locale.ROOT)))', 'if(!names.add(file.getFileName().toString().endsWith(".ocinstance.zip")?name:name.toLowerCase(Locale.ROOT)))')
    t = once(t, 'Json.object(metadata.get("depends")).get("minecraft") instanceof String?Json.text(Json.object(metadata.get("depends")),"minecraft",""):"",',
             'Json.object(metadata.get("depends")).get("minecraft")!=null?anyOf(Json.object(metadata.get("depends")).get("minecraft")):"",')
    t = once(t, '    static Map<String,Object>inspectMod(Path path)throws Exception{\n',
             '    static String anyOf(Object value)throws IOException{if(value instanceof String)return (String)value;List<String>all=new ArrayList<>();if(value instanceof List)for(Object v:Json.array(value))if(v instanceof String)all.add((String)v);return all.isEmpty()?"unknown":String.join(" || ",all);}\n'
             '    static Map<String,Object>inspectMod(Path path)throws Exception{\n')
    t = once(t, '"uncompressedBytes",bytes,"sha512",hash(target,"SHA-512"),', '"uncompressedBytes",bytes,"sha512",hash(target,"SHA-512"),"message","Backup saved. To bring it back: Settings, Backups.",')
    # Backups are listed with the name of the game in them.
    t = once(t, 'trustedImport(p);rows.add(Json.map("id",p.toString(),"title",p.getFileName().toString(),"description",Files.size(p)+" bytes / new isolated instance",',
             'trustedImport(p);rows.add(Json.map("id",p.toString(),"title",packTitle(p),"description",packSummary(p),')
    t = once(t, '    Object imports()throws IOException{\n', r'''    static Map<String,Object>backupInfo(Path p){
        if(p.getFileName().toString().endsWith(".ocinstance.zip"))try(ZipFile zip=new ZipFile(p.toFile())){ZipEntry e=zip.getEntry("orbiscraft-instance.json");if(e!=null&&e.getSize()<=8192)try(InputStream in=zip.getInputStream(e)){return Json.object(Json.object(Json.parse(new String(in.readNBytes(8193),StandardCharsets.UTF_8))).get("metadata"));}}catch(Exception damaged){}return new LinkedHashMap<>();
    }
    static String packTitle(Path p)throws IOException{String name=Json.text(backupInfo(p),"name","");return name.isEmpty()?p.getFileName().toString().replaceFirst("(?i)(\\.ocinstance\\.zip|\\.mrpack)$",""):name;}
    static String packSummary(Path p)throws IOException{
        Map<String,Object>m=backupInfo(p);java.util.Calendar c=java.util.Calendar.getInstance();c.setTimeInMillis(Files.getLastModifiedTime(p).toMillis());long mib=Math.max(1,Files.size(p)/1048576);
        String when=c.get(Calendar.YEAR)+"-"+two(c.get(Calendar.MONTH)+1)+"-"+two(c.get(Calendar.DAY_OF_MONTH))+" "+two(c.get(Calendar.HOUR_OF_DAY))+":"+two(c.get(Calendar.MINUTE));
        return (m.isEmpty()?"Modpack file":"Backup of Minecraft "+Json.text(m,"minecraft","?"))+", "+mib+" MB, "+when;
    }
    static String two(int n){return n<10?"0"+n:String.valueOf(n);}
    Object imports()throws IOException{
''')
    t = once(t, '"message","Import .mrpack or .ocinstance.zip from USB, Imports or Exports")', '"message",rows.size()+" found")')
    # A backup returns as the same kind of game.
    t = once(t, '\\ntemplate="+(loader.equals("fabric")?"custom":"vanilla")+"\\ngameMode=auto\\ncompatibility="+(mc.equals("1.20.1")?"experimental":"unsupported")+"\\n";',
             '\\ntemplate="+template+"\\ngameMode=auto\\ncompatibility="+(mc.equals("1.20.1")||mc.equals("1.8.9")||!route.isEmpty()?"experimental":"unsupported")+"\\n";')
    t = once(t, 'throw new IOException("Imported heap exceeds tested presets");', 'throw new IOException("Imported heap exceeds tested presets");String template=Json.text(metadata,"template","");if(!Arrays.asList("vanilla","optimized","custom","modpack").contains(template))template=loader.equals("vanilla")?"vanilla":"custom";String route=loader.equals("vanilla")?Places.route(root,mc):"";')
    t = once(t, 'atomic(stage.resolve("instance.ini"),info);control();moveNew(stage,destination);complete=true;',
             'atomic(stage.resolve("instance.ini"),info);if(!route.isEmpty())atomic(stage.resolve(route+"-instance.ini"),Places.marker(route,mc));AutoMods.restored(stage,mc,autoMods);control();moveNew(stage,destination);complete=true;')
    # 2.71
    for action, call in (('catalog', 'new VersionCatalog(this).list(q)'),):
        t = once(t, 'if(action.equals("%s"))return catalog(q);' % action, 'if(action.equals("%s"))return %s;\n'
                 '        if(action.equals("game.check"))return new VersionCatalog(this).check(q);\n'
                 '        if(action.equals("game.install"))return new VersionCatalog(this).install(q);\n'
                 '        if(action.equals("mods.auto"))return AutoMods.run(this,q);\n'
                 '        if(action.equals("mods.auto.mode"))return AutoMods.mode(this,q);' % (action, call))
    a = t.index('    Object catalog(Map<String,Object>q)throws Exception{\n')
    b = t.index('    Object search(Map<String,Object>q)throws Exception{', a)
    t = t[:a] + METADATA + t[b:]
    t = once(t, 'AliLauncher/2.51 (+', 'AliLauncher/2.71 (+')
    t = once(t, '    void progress(String phase,long current,long total,String message)throws IOException{\n        control();', WHOLE)
    # A backup remembers its automatic mods. Older launchers do not look at this key.
    t = once(t, 'zip.write(Json.encode(Json.map("format",1,"metadata",info)).getBytes(StandardCharsets.UTF_8));',
             'String auto=AutoMods.exported(instance);byte[]about=Json.encode(auto.isEmpty()?Json.map("format",1,"metadata",info):Json.map("format",1,"metadata",info,"autoMods",auto)).getBytes(StandardCharsets.UTF_8);if(about.length>8192)about=Json.encode(Json.map("format",1,"metadata",info)).getBytes(StandardCharsets.UTF_8);zip.write(about);')
    t = once(t, 'throw new IOException("Imported instance identity already exists");Map<String,Object>metadata;', 'throw new IOException("Imported instance identity already exists");Map<String,Object>metadata;String autoMods;')
    t = once(t, 'throw new IOException("Unsupported instance export format");metadata=Json.object(descriptor.get("metadata"));', 'throw new IOException("Unsupported instance export format");metadata=Json.object(descriptor.get("metadata"));autoMods=descriptor.get("autoMods") instanceof String?(String)descriptor.get("autoMods"):"";')
    return t


METADATA = r'''    Object versionMetadata(Map<String,Object>q)throws Exception{
        String id=Json.text(q,"version","");if(id.length()>64)throw new IOException("Version identifier too long");VersionCatalog list=new VersionCatalog(this);Map<String,Object>entry=list.find(id);
        return Json.map("version",id,"metadata",list.metadata(entry,id),"verifiedSha1",Json.text(entry,"sha1",""),"ps4Playable",id.equals("1.20.1"));
    }
'''
WHOLE = r'''    /** 2.71: one "120 of 629 MB" for all files of a job instead of a new count for every small file. */
    private long wholeSize,wholeDone;
    void whole(long size){wholeSize=size;wholeDone=0;}
    void did(long size)throws IOException{wholeDone+=size;progress("download",0,0,"Downloading Minecraft from Mojang");}
    void progress(String phase,long current,long total,String message)throws IOException{
        control();if(wholeSize>0&&phase.equals("download")){total=wholeSize;current=Math.min(total,wholeDone+current);}'''


def usb(t):
    t = once(t, 'boolean verifiedVersion=version.equals(mc);', 'boolean verifiedVersion=version.equals(mc)||kind.equals("fabric")&&minecraftMatches(version,mc);')
    t = once(t, 'if(!target.equals("1.20.1")&&!target.equals("1.8.9"))throw new IOException("World import is restricted to verified game versions");',
             'if(!target.equals("1.20.1")&&!target.equals("1.8.9")&&n.dataVersion!=WorldVersions.of(root,target))throw new IOException("This world was made by another Minecraft version. Make a game of that version first.");')
    # The other versions warn about old packs themselves, so only the pack itself is checked.
    t = once(t, 'int format=(int)Json.number(pack,"pack_format",-1);', 'if(!mc.equals("1.20.1")&&!mc.equals("1.8.9"))return;int format=(int)Json.number(pack,"pack_format",-1);')
    return t


def compile_java(sources, jar, dest, out, label, libraries=(), options=()):
    dest.mkdir()
    return run([JDK / 'javac.exe', '--system', 'none', '--module-path', JMODS, '-XDstringConcat=inline', '-proc:none', '-encoding', 'UTF-8',
                *options, '-cp', ';'.join(map(str, [jar, *libraries])), '-d', dest, *sources], out, label)


def generic17():
    """generic17/jar-patches.py as a module, or None while there is none."""
    path = GENERIC / 'jar-patches.py'
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location('generic17_jar_patches', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def added_names(classes, sources):
    """The classes a set of new sources may add: each source's own and those nested in it."""
    allowed = {s.relative_to(base).as_posix()[:-5] for base, files in sources for s in files}
    wrong = sorted(n for n in classes if n[:-6].split('$')[0] not in allowed)
    assert not wrong, ('classes without a source of 2.71', wrong)
    missing = sorted(n for n in allowed if n + '.class' not in classes)
    assert not missing, ('sources without a class', missing)


def build(base_jar, out, steps):
    """The 2.67 launcher jar with the classes of two patched sources and the new ones of 2.71. The unpatched sources must
    reproduce the shipped classes first. generic17 may still be empty; its patches may only change or add its own names."""
    base_jar = Path(base_jar)
    src, new, control = out / 'jar-src', out / 'jar-classes', out / 'jar-control'
    src.mkdir()
    for name, fn in (('LauncherServicesWorker', worker), ('UsbContent', usb)):
        (src / (name + '.java')).write_text(fn(SOURCES[name].read_text(encoding='utf8')), encoding='utf8')
    patches = generic17()
    fresh = [(d, sorted(d.rglob('*.java'))) for d in (HERE / 'java', GENERIC / 'java')]
    mine = [f for _, files in fresh for f in files]
    steps.append(compile_java(list(SOURCES.values()), base_jar, control, out, 'compile-launcher-jar-control'))
    steps.append(compile_java(sorted(src.iterdir()) + mine, base_jar, new, out, 'compile-launcher-jar-271',
                              patches.classpath() if hasattr(patches, 'classpath') else (), getattr(patches, 'OPTIONS', ())))
    with zipfile.ZipFile(base_jar) as old:
        names = old.namelist()
        assert len(names) == len(set(names))
        was = {p.relative_to(control).as_posix(): p.read_bytes() for p in control.rglob('*.class')}
        assert was and all(old.read(n) == b for n, b in was.items()), 'control differs from the shipped classes'
        now = {p.relative_to(new).as_posix(): p.read_bytes() for p in new.rglob('*.class')}
        added_names({n for n in now if n not in was}, fresh)
        patched = {}
        if patches:
            # The patches see the whole jar as a folder: the shipped classes with the new ones on top.
            whole = out / 'jar-whole'
            old.extractall(whole, [n for n in names if n.endswith('.class')])
            for n, b in now.items():
                (whole / n).parent.mkdir(parents=True, exist_ok=True)
                (whole / n).write_bytes(b)
            before = {p.relative_to(whole).as_posix(): p.read_bytes() for p in whole.rglob('*.class')}
            patches.apply(whole, JDK / 'javac.exe')
            after = {p.relative_to(whole).as_posix(): p.read_bytes() for p in whole.rglob('*.class')}
            assert not set(before) - set(after), ('jar-patches.py removed classes', sorted(set(before) - set(after)))
            patched = {n: b for n, b in after.items() if before.get(n) != b}
            services = {n for n in now if n.startswith('org/ps4java/services/')}
            assert not services & set(patched), ('jar-patches.py changed the launcher service', sorted(services & set(patched)))
            strange = sorted(n for n in patched if n not in before and not n.startswith('org/ps4java/'))
            assert not strange, ('jar-patches.py added other classes', strange)
            now.update(patched)
        target = out / 'ps4-real-minecraft-launch.jar'
        changed = sorted(n for n in now if n not in names or old.read(n) != now[n])
        with zipfile.ZipFile(target, 'w') as z:
            for info in old.infolist():
                z.writestr(info, now.get(info.filename, old.read(info.filename)))
            for n in changed:
                if n not in names:
                    info = zipfile.ZipInfo(n, (2026, 11, 2, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.external_attr = 0o600 << 16
                    z.writestr(info, now[n])
    with zipfile.ZipFile(base_jar) as a, zipfile.ZipFile(target) as b:
        listed = b.namelist()
        assert listed[:len(names)] == names and listed[len(names):] == [n for n in changed if n not in names]
        assert all(a.read(n) == b.read(n) for n in names if n not in changed)
        assert all(b.read(n) == now[n] for n in changed) and b.testzip() is None
    return bind(target), changed


if __name__ == '__main__':  # the jar alone, for the PC tests and for GENERIC17
    import json
    from common import output
    folder, log = output('alilauncher-services271'), []
    base = json.loads((ROOT / 'artifacts/frontend267.json').read_text(encoding='utf8'))['jar']
    assert bind(base['path']) == base
    jar, names = build(base['path'], folder, log)
    print(json.dumps(dict(jar=jar, changed=len(names), folder=str(folder))))
