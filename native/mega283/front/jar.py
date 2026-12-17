"""AliLauncher - created and maintained by AliHashemYT. 2.83: the launcher jar of 2.71 with the crash report and the update check (2.74), a quick
check of the installed 1.20.1 files at start (2.75), "+ Add more" for every game, and Minecraft versions that are downloaded when they are needed (2.83)."""
import re, shutil, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import bind
sys.path.insert(0, str(HERE.parents[1] / 'mega271/services'))
import services_jar
from changes import once
JAVA = HERE.parent / 'services/java'
OLD = HERE.parents[1] / 'launcher-v231'
# 1.20.1. A pack made with another Fabric Loader starts with the one this package has (0.16.14), as a newer loader always runs older packs;
# before, the game ended with "Selected Fabric Loader is not packaged". And the stopwatch around every chunk job is for developer mode.
GAME = {'InstanceSelection': (OLD / 'core/InstanceSelection.java', [
            ('  if(loader.equals("fabric")&&!"0.16.14".equals(metadata.getProperty("fabricLoader")))throw new IOException("Selected Fabric Loader is not packaged");\n',
             '  if(loader.equals("fabric")&&!"0.16.14".equals(metadata.getProperty("fabricLoader")))System.out.println("ORBIS_INSTANCE_MODE the game asks for Fabric Loader "+metadata.getProperty("fabricLoader","")+", it starts with 0.16.14");\n')]),
        'ChunkTimings': (OLD / 'fabric/ChunkTimings.java', [
            ('enabled=Boolean.getBoolean("ps4java.chunk.profile");', 'enabled=Boolean.getBoolean("ps4java.chunk.profile")&&Boolean.getBoolean("ps4java.developer");')])}


# 2.83: the sign-in repairs what a game needs, or what is here; everything else waits until somebody wants it. One number counts the whole download.
WHOLE = 'long all=OfficialAssets.size(Json.object(metadata.get("assetIndex")))+Json.number(clientInfo,"size",0);for(Object o:Json.array(metadata.get("libraries"))){Map<String,Object>d=Json.object(Json.object(o).get("downloads"));if(d.containsKey("artifact")&&!Json.text(Json.object(o),"name","").startsWith("org.lwjgl:"))all+=Json.number(Json.object(d.get("artifact")),"size",0);}w.whole(all);\n'
DEMAND = {
    HERE.parent / 'services/shipped/OfficialGameInstall.java': [
        ('        if(!LauncherAccount.ready())throw', '        if(!Needed.there(Path.of(directory).resolve("shared/1.20.1/installed.json"))&&!Needed.game(Path.of(directory),VERSION))return;\n        if(!LauncherAccount.ready())throw'),
        ('    static Map<String,Object> install(LauncherServicesWorker w,boolean repair)', """    /** game.install: everything for 1.20.1. What is good stays. */
    static void fetch(LauncherServicesWorker w)throws Exception {
        Path root=w.rootDirectory();boolean repair=false;
        if(Needed.there(root.resolve("shared/1.20.1/installed.json"))){if(Needed.there(configuration(root)))try{verify(root);return;}catch(IOException damaged){}repair=true;}
        install(w,repair);verify(root);
    }
    static Map<String,Object> install(LauncherServicesWorker w,boolean repair)"""),
        ('        Path client=version.resolve("client.jar");List<Object> inventory', '        ' + WHOLE + '        Path client=version.resolve("client.jar");List<Object> inventory'),
        ('materialize(w,clientInfo,client);', 'materialize(w,clientInfo,client);w.did(Files.size(client));'),
        ('w.progress("libraries",++number,0,"Official platform-neutral libraries");', 'number++;w.did(Files.size(target));'),
        ('w.progress("assets",++complete,assetEntries.size(),"Shared verified official assets");', 'complete++;w.did(size);'),
        ('        Path derived=version.resolve(', '        w.whole(0);w.progress("prepare",0,0,"");\n        Path derived=version.resolve(')],
    HERE.parents[1] / 'minecraft-263/game/Official263Install.java': [
        ('        if(!LauncherAccount.ready())throw', '        if(!Needed.there(Places.ASSETS25.resolveSibling("installed.json"))&&!Needed.game(Path.of(directory),VERSION))return;\n        if(!LauncherAccount.ready())throw'),
        ('content=Path.of("/data/ps4java/port263/content");\n        Path ready', 'content=Places.ASSETS25.getParent();\n        Path ready'),
        ('        Map<String,Object> official=', """        fetch(w);
        ui.stage("Authentic26.3 files verified. Native runtime is EXPERIMENTAL; existing worlds remain isolated.");
    }
    /** game.install: everything for 26.3. What is good stays. */
    static void fetch(LauncherServicesWorker w)throws Exception {
        Path content=Places.ASSETS25.getParent();
        Map<String,Object> official="""),
        ('        Files.createDirectories(content.resolve("versions/26.3"));\n', '        Files.createDirectories(content.resolve("versions/26.3"));Map<String,Object> clientInfo=Json.object(Json.object(metadata.get("downloads")).get("client"));\n        ' + WHOLE.replace('!Json.text(Json.object(o),"name","").startsWith("org.lwjgl:")', 'Json.text(Json.object(o),"name","").split(":").length==3')),
        ('content.resolve("versions/26.3/client.jar"));\n', 'content.resolve("versions/26.3/client.jar"));w.did(Json.number(clientInfo,"size",0));\n'),
        ('w.progress("libraries",++count,0,"Verified platform-neutral libraries; desktop native classifiers excluded");', 'count++;w.did(Files.size(target));'),
        ('w.progress("assets",++complete,objects.size(),"Official Mojang resources; no world migration");', 'complete++;w.did(size);'),
        ('"worldsModified",false)));\n        ui.stage("Authentic26.3 files verified. Native runtime is EXPERIMENTAL; existing worlds remain isolated.");\n', '"worldsModified",false)));w.whole(0);\n')],
    HERE.parents[1] / 'mega271/services/java/org/ps4java/services/Official25Install.java': [
        ('            if(installed(version))continue;\n', '            if(installed(version)||!Needed.there(Places.version25(version).resolve(RECEIPT))&&!Needed.game(Path.of(directory),version))continue;\n')],
    HERE.parents[1] / 'mega271/services/java/org/ps4java/services/VersionCatalog.java': [
        ('        else if(!id.equals("1.20.1")&&!id.equals("1.8.9")&&!id.equals("26.3")){\n', '        else if(id.equals("1.20.1")){owner();OfficialGameInstall.fetch(w);}\n        else if(id.equals("26.3")){owner();Official263Install.fetch(w);}\n        else if(!id.equals("1.8.9")){\n')]}


def add_more(t):
    """2.78: downloads for every game that can run mods, not only 1.20.1, and for data packs, texture packs and shaders."""
    t = once(t, '        if(action.equals("network.probe"))', """        if(action.equals("add.search"))return AddContent.search(this,q);
        if(action.equals("add.details"))return AddContent.details(this,q);
        if(action.equals("add.versions"))return AddContent.versions(this,q);
        if(action.equals("add.install"))return AddContent.add(this,q);
        if(action.equals("content.updates")||action.equals("content.updateAll"))AddContent.game(this,q);
        if(action.equals("network.probe"))""")
    # content.* is handed over early, so the kind of mods must be known before that.
    line = '        if(action.equals("content.updates")||action.equals("content.updateAll"))AddContent.game(this,q);\n'
    t = once(t, line, '')
    t = once(t, '        if(action.startsWith("content.")||', line + '        if(action.startsWith("content.")||')
    t = once(t, '    private long lastProgress;', '    private long lastProgress;\n    /** "fabric" or "forge": the mods of the game this job is about. */\n    String loader="fabric";')
    t = once(t, 'versions(Json.map("projectId",Json.text(q,"projectId",""),"version","1.20.1"))', 'versions(Json.map("projectId",Json.text(q,"projectId",""),"version",AddContent.game(this,q)))')
    t = once(t, """            Path selected=instance(q);Properties p=properties(selected.resolve("instance.ini"));
            if(!"fabric".equals(p.getProperty("loader")))throw new IOException("Select a Fabric instance before installing mods");
            mc=p.getProperty("minecraft","");
        }
        if(!mc.equals("1.20.1"))throw new IOException("Native installation is currently restricted to 1.20.1");
""", """            mc=AddContent.game(this,q);
        }
""")
    t = once(t, 'Map<String,Object> chosen=null;\n', 'List<Map<String,Object>> order=new ArrayList<>();int releases=0;\n')
    t = once(t, 'if(chosen==null)chosen=v;if(Json.text(v,"version_type","").equals("release")){chosen=v;break;}\n', 'if(Json.text(v,"version_type","").equals("release"))order.add(releases++,v);else order.add(v);\n')
    t = once(t, 'if(chosen==null)throw new IOException("No Fabric release is available for this Minecraft version");', 'if(order.isEmpty())throw new IOException("There is no version of this for Minecraft "+mc+".");')
    t = once(t, """        Map<String,Object>request=new LinkedHashMap<>(q);request.put("versionId",identifier(Json.text(chosen,"id","")));
        return action.equals("mods.installRecommended")?install(request):pack(request,"pack.install");
""", """        // Newest first. When it does not fit the mods that are here, an older one often does.
        IOException first=null;
        for(Map<String,Object>chosen:order.subList(0,Math.min(5,order.size()))){
            Map<String,Object>request=new LinkedHashMap<>(q);request.put("versionId",identifier(Json.text(chosen,"id","")));
            if(!action.equals("mods.installRecommended"))return pack(request,"pack.install");
            try{return install(request);}catch(AddContent.Unfit why){if(first==null)first=why;}
        }
        throw first;
""")
    t = once(t, 'enc("[\\"fabric\\"]")', 'enc("[\\""+loader+"\\"]")')
    t = once(t, '    static void compatible(', '    void compatible(')
    t = once(t, '!has(Json.array(v.get("loaders")),"fabric")', '!has(Json.array(v.get("loaders")),loader)')
    t = once(t, 'Path instance=instance(q);Properties p=properties(instance.resolve("instance.ini"));if(!"fabric".equals(p.getProperty("loader")))throw new IOException("Select a real Fabric instance before installing Fabric mods");String mc=p.getProperty("minecraft","");if(!mc.equals("1.20.1"))throw new IOException("Native Fabric installation is currently restricted to 1.20.1");',
             'Path instance=instance(q);String mc=AddContent.game(this,q);boolean tested=mc.equals("1.20.1");Set<String>pinned=tested?PINNED_MODS:Collections.singleton("controlify");List<Map<String,Object>>adding=new ArrayList<>();')
    t = once(t, 'pins.keySet().retainAll(PINNED_MODS);', 'pins.keySet().retainAll(pinned);')
    t = once(t, 'Map<String,Object>info=fabricInfo(object);\n', 'Map<String,Object>info=fabricInfo(object);\n                String unfit=AutoMods.problem(this,q,info);if(unfit!=null)throw new AddContent.Unfit(unfit);adding.add(info);\n')
    t = once(t, 'if(sameId&&!on&&PINNED_MODS.contains(modId))', 'if(sameId&&!on&&pinned.contains(modId))')
    t = once(t, 'offered=Json.text(audit,"modVersion","");\n', 'offered=Json.text(audit,"modVersion","");\n                    // Iris, for example, names the Sodium it was made for. Outside 1.20.1 that one comes in.\n                    boolean wrong=!tested&&!main&&!pinned.contains(modId)&&AddContent.outside(adding,modId,had);\n')
    t = once(t, 'if(sameId&&!enabled||sameId&&compareVersions(had,offered)>=0)keep=', 'if(sameId&&!enabled||sameId&&!wrong&&compareVersions(had,offered)>=0)keep=')
    t = once(t, 'if(on&&(PINNED_MODS.contains(modId)||unsupported||!clashes(info,pins).isEmpty()||compareVersions(had,offered)>=0))keep=', 'if(on&&(pinned.contains(modId)||unsupported||!clashes(info,pins).isEmpty()||!wrong&&compareVersions(had,offered)>=0))keep=')
    t = once(t, 'if(!clash.isEmpty())throw new IOException(clash.iterator().next());', 'if(!clash.isEmpty())throw new AddContent.Unfit(clash.iterator().next());')
    return t


def build(front, out, steps):
    base = Path(front['jar']['path']); assert bind(base) == front['jar']
    src = out / 'jar-src'; src.mkdir()
    worker = Path(front['outputDirectory']) / 'jar-src/LauncherServicesWorker.java'
    steps.append(services_jar.compile_java([worker], base, out / 'jar-control', out, 'compile-launcher-jar-control'))
    t = worker.read_text(encoding='utf8')
    t = once(t, 'AliLauncher/2.71 (+', 'AliLauncher/2.83 (+')
    # The check of 1.20.1 at the start goes through CheckedFiles, until the first job.
    t = once(t, '    static String hash(Path path,String algorithm)throws Exception{', '    static String hash(Path path,String algorithm)throws Exception{return CheckedFiles.hash(path,algorithm);}\n    static String hashFile(Path path,String algorithm)throws Exception{')
    t, n = re.subn(r'(\n    (?:public )?LauncherServicesWorker\(Path [^)]*Path [^)]*\)\s*(?:throws \w+\s*)?\{)(?!\s*this\()', r'\1CheckedFiles.end();', t); assert n == 1, n
    t = once(t, '"github.com",', '"github.com","api.github.com",')
    t = once(t, '        if(action.equals("network.probe"))', '        if(action.equals("crash.check"))return new CrashReport(this).check(q);\n'
             '        if(action.equals("app.update"))return AppUpdate.check(this,q);\n        if(action.equals("network.probe"))')
    t = add_more(t)
    t = once(t, '        if(action.equals("mods.auto"))', '        if(action.equals("mods.auto.shaders"))return ShaderSet.all(this);\n        if(action.equals("mods.auto"))')
    (src / worker.name).write_text(t, encoding='utf8')
    new = sorted(JAVA.rglob('*.java'))
    steps.append(services_jar.compile_java([src / worker.name, *new], base, out / 'jar-classes', out, 'compile-launcher-jar-283'))
    for name, (source, pairs) in GAME.items():
        t = source.read_text(encoding='utf8'); folder = src / name; folder.mkdir(); (folder / 'old').mkdir(); (folder / 'old' / source.name).write_text(t, encoding='utf8')
        for a, b in pairs: t = once(t, a, b)
        (folder / source.name).write_text(t, encoding='utf8')
        for label, path in (('control', folder / 'old' / source.name), ('classes', folder / source.name)):
            steps.append(services_jar.compile_java([path], base, out / f'jar-{label}-{name}', out, f'compile-{label}-{name}', options=('--add-modules', 'java.management') if name == 'ChunkTimings' else ()))
            shutil.copytree(out / f'jar-{label}-{name}', out / f'jar-{label}', dirs_exist_ok=True)
    folders = {}
    for label in ('old', 'new'):
        folder = src / ('demand-' + label); folder.mkdir(); folders[label] = folder
        for source, pairs in DEMAND.items():
            t = source.read_text(encoding='utf8')
            for a, b in pairs if label == 'new' else (): t = once(t, a, b)
            (folder / source.name).write_text(t, encoding='utf8')
    for label, folder, extra in (('control', folders['old'], []), ('classes', folders['new'], [JAVA / 'org/ps4java/services/Needed.java'])):
        steps.append(services_jar.compile_java([*sorted(folder.iterdir()), *extra], base, out / f'jar-{label}-demand', out, f'compile-{label}-demand'))
        shutil.copytree(out / f'jar-{label}-demand', out / f'jar-{label}', dirs_exist_ok=True)
    older = folders['old'] / 'Official263Install.java'  # 2.35 compiled this one with the usual text joining of Java 17
    (out / 'jar-control-263').mkdir(); steps.append(services_jar.run([services_jar.JDK / 'javac.exe', '--release', '17', '-encoding', 'UTF-8', '-cp', base, '-d', out / 'jar-control-263', older], out, 'compile-control-263'))
    shutil.copytree(out / 'jar-control-263', out / 'jar-control', dirs_exist_ok=True)
    read = lambda d: {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob('*.class')}
    was, now = read(out / 'jar-control'), read(out / 'jar-classes')
    jar = out / 'ps4-real-minecraft-launch.jar'
    with zipfile.ZipFile(base) as old, zipfile.ZipFile(jar, 'w') as z:
        names = old.namelist()
        assert all(old.read(n) == b for n, b in was.items()), 'the sources are not those of the shipped classes'
        added = sorted(set(now) - set(names)); allowed = {p.stem for p in new}
        assert not set(was) - set(now) and all(n.rsplit('/', 1)[1][:-6].split('$')[0] in allowed for n in added), added
        changed = sorted(n for n in now if n not in names or old.read(n) != now[n])
        for info in old.infolist(): z.writestr(info, now.get(info.filename, old.read(info.filename)))
        for n in added:
            info = zipfile.ZipInfo(n, (2026, 12, 16, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; z.writestr(info, now[n])
    return bind(jar), changed
