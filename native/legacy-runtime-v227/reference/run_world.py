"""Bounded host-driver smoke test of genuine 1.8.9 Main. Never packaged into OrbisCraft."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,re,subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def bind(path):
    p=Path(path);b=p.read_bytes();return {'path':str(p.resolve()),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def load(path):return json.loads(Path(path).read_text(encoding='utf8'))
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--content-root',type=Path,required=True);parser.add_argument('--asm',type=Path,required=True);parser.add_argument('--asm-commons',type=Path,required=True);parser.add_argument('--forge',action='store_true');parser.add_argument('--joypad',type=Path);parser.add_argument('--forge-optifine',type=Path);parser.add_argument('--owned-local-title',action='store_true');parser.add_argument('--owned-local-world',action='store_true');parser.add_argument('--optifine-overlay',type=Path);parser.add_argument('--shutdown-race',action='store_true');parser.add_argument('--old-stop-wait',action='store_true');parser.add_argument('--built-classes',type=Path);parser.add_argument('--native-parent-surface',action='store_true');parser.add_argument('--toolkit-unavailable',action='store_true');parser.add_argument('--geometry-patch',type=Path);parser.add_argument('--settings-test',action='store_true');parser.add_argument('--native-vm-policy',action='store_true');parser.add_argument('--startup-failure',action='store_true');parser.add_argument('--native-tweaker',type=Path);parser.add_argument('--trace-headers',action='store_true');parser.add_argument('--orbis-module-map',action='store_true');parser.add_argument('--active-controller',action='store_true');parser.add_argument('--stop-boundary-fixture',action='store_true');args=parser.parse_args()
    if args.owned_local_title:
        assert args.forge, 'Owner-local fixture is scoped to Forge title bring-up'
        physical=load(ROOT/'artifacts/native-launcher-2.22-outcome-v1.json');assert physical['userReportedUsable']
    out=Path('G:/OrbisCraft-Builds/legacy189-host-world')/('run-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));out.mkdir(parents=True)
    receipts=[ROOT/'native/legacy-lwjgl2/java-build-v4.json',ROOT/'native/legacy-lwjgl2/supplement-build-v2.json',ROOT/'native/legacy-runtime-v227/interfaces-build.json'];platform,supplement,interfaces=[load(p) for p in receipts]
    display=load(ROOT/'artifacts/launcher-legacy-display-2.19-v1.json');platform['childFacade']=display['facade']
    parent=[Path(d['parentBackend']['path']) for d in [platform,supplement,interfaces]]+[args.asm,args.asm_commons]
    for d in [platform,supplement]:
        for command in d['commands']:
            if not command['command'][0].endswith('java.exe'):continue
            cp=command['command'][command['command'].index('-cp')+1]
            for item in cp.split(';'):
                p=Path(item)
                if p.suffix=='.jar' and 'org.lwjgl' in item and p not in parent:parent.append(p)
    treeJars=list((ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/org.ow2.asm/asm-tree').rglob('asm-tree-9.6.jar'));assert treeJars;parent.append(treeJars[0])
    if args.joypad:
        assert args.forge and args.forge_optifine
        controller=load(ROOT/'artifacts/launcher-legacy-controller-2.27-v1.json');parent.insert(0,Path(controller['payloads']['runtime/legacy189/controller-backend.jar']['path']))
    classes=out/'classes';classes.mkdir();parent.insert(0,classes)
    if args.built_classes:
        assert not args.shutdown_race and not args.old_stop_wait
        parent.insert(1 if args.startup_failure else 0,args.built_classes)
        if args.native_parent_surface:
            parent.remove(args.built_classes);parent.insert(1,args.built_classes)
    sources=[ROOT/'native/legacy-runtime-v227/LegacyLoader.java',ROOT/'native/legacy-runtime-v227/headless/Dimension.java',ROOT/'native/legacy-runtime-v227/LegacyFailureDiagnostics.java',ROOT/'native/legacy-runtime-v227/LegacyOptiFine.java',ROOT/'native/legacy-runtime-v227/LegacyOptiFineImages.java',ROOT/'native/legacy-runtime-v227/LegacyResolution.java',ROOT/'native/legacy-runtime-v227/LegacyOptiFinePatches.java',ROOT/'native/legacy-runtime-v227/LegacyClassMapping.java',ROOT/'native/legacy-runtime-v227/LegacyForgePatches.java',ROOT/'native/legacy-runtime-v227/LegacyForgeImages.java',ROOT/'native/legacy-runtime-v227/LegacyForgeShutdown.java',ROOT/'native/legacy-runtime-v227/LegacyForgeFields.java',ROOT/'native/legacy-runtime-v227/WasFinalHolder.java',ROOT/'native/legacy-runtime-v227/LegacyRepairs.java',ROOT/'native/legacy-runtime-v227/LegacyShutdown.java',ROOT/'native/legacy-runtime-v227/LegacyTrace.java',*[ROOT/'native/legacy-runtime-v227'/n for n in ['LegacyServerWork.java','LegacyServerPatches.java','LegacyTickIndex.java']],ROOT/'native/forge189/LegacyClassHeader.java',ROOT/'native/launcher-v215/services/Json.java',*[ROOT/'native/legacy-runtime-v227/clipboard'/p.name for p in (ROOT/'native/legacy-runtime-v227/clipboard').glob('*.java')],HERE/'LegacyWorldSmoke.java',HERE/'ForgeWorldReference.java',HERE/'ServerStopBarrier.java',HERE/'OptiFineSettingsReference.java',HERE/'RaceFixtureTransform.java',HERE/'StartupFailureFixture.java'];jdk=ROOT/'.deps/jdk-17.0.16+8/bin'
    env=os.environ.copy()
    for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS']:env.pop(k,None)
    env['ALSOFT_DRIVERS']='null';env['ALSOFT_LOGLEVEL']='1'
    nativeOptions=[]
    if args.native_parent_surface:
        import zipfile
        image=load(ROOT/'artifacts/java-minecraft-world-image-v3.json');jmod=Path(image['desktopJmod']['path']) if 'path' in image['desktopJmod'] else Path(image['outputDirectory'])/'jmods/java.desktop.jmod'
        patched=out/'native-desktop-surface';patched.mkdir()
        with zipfile.ZipFile(jmod) as z:
            for n in z.namelist():
                if n.startswith('classes/') and n.endswith('.class') and n!='classes/module-info.class':
                    dst=patched/n[len('classes/'):];dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(z.read(n))
        original=ROOT/'native/legacy-runtime-v227/LegacyLoader.java';txt=original.read_text();names=[]
        for f in patched.rglob('*.class'):names.append(f.relative_to(patched).as_posix()[:-6].replace('/','.'))
        namefile=out/'native-desktop-class-names.txt';namefile.write_text('\n'.join(sorted(names)))
        txt=txt.replace('private static final ClassLoader PLATFORM=ClassLoader.getPlatformClassLoader();','private static final ClassLoader PLATFORM=ClassLoader.getPlatformClassLoader(); private static final java.util.Set<String> NATIVE_DESKTOP=names(); private static java.util.Set<String> names(){try{return java.util.Set.copyOf(java.nio.file.Files.readAllLines(java.nio.file.Path.of(System.getProperty("reference.nativeDesktopNames"))));}catch(Exception e){throw new ExceptionInInitializerError(e);}}')
        txt=txt.replace('c=bridge(n)?bridge.loadClass(n):PLATFORM.loadClass(n);','if((n.startsWith("java.awt.")||n.startsWith("javax.imageio.")||n.startsWith("javax.swing."))&&!NATIVE_DESKTOP.contains(n))throw new ClassNotFoundException("Absent from linked PS4 desktop image: "+n);c=bridge(n)?bridge.loadClass(n):PLATFORM.loadClass(n);')
        referenceLoader=out/'LegacyLoader.java';referenceLoader.write_text(txt);sources[0]=referenceLoader
        nativeOptions=['--patch-module','java.desktop='+str(patched),'-Dreference.nativeDesktopNames='+str(namefile)]
    if args.toolkit_unavailable:
        # Host-only fault fixture: exact failing Dimension initializer cannot hide behind host AWT.
        fixture=out/'toolkit-source/java/awt/Toolkit.java';fixture.parent.mkdir(parents=True)
        fixture.write_text('package java.awt; public class Toolkit {public static void loadLibraries(){throw new NoClassDefFoundError("java/awt/Toolkit: deliberately unavailable host reference");}}')
        fixtureClasses=out/'unavailable-toolkit';fixtureClasses.mkdir()
        q=subprocess.run([str(jdk/'javac.exe'),'--patch-module','java.desktop='+str(out/'toolkit-source'),'-d',str(fixtureClasses),str(fixture)],capture_output=True,text=True,env=env,timeout=30)
        (out/'compile-unavailable-toolkit.log').write_text(q.stdout+q.stderr);assert q.returncode==0
        if args.native_parent_surface:
            import shutil
            shutil.copyfile(fixtureClasses/'java/awt/Toolkit.class',patched/'java/awt/Toolkit.class')
        else:nativeOptions+=['--patch-module','java.desktop='+str(fixtureClasses)]
    if args.geometry_patch:
        import shutil
        destination=patched if args.native_parent_surface else fixtureClasses if args.toolkit_unavailable else out/'geometry-patch'
        destination.mkdir(parents=True,exist_ok=True)
        for file in args.geometry_patch.rglob('*.class'):
            q=destination/file.relative_to(args.geometry_patch);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,q)
        color=load(ROOT/'artifacts/launcher-headless-color-2.01-v1.json')['payloads']['runtime/ps4-headless-color-classes/java/awt/Color.class'];colorTarget=destination/'java/awt/Color.class';colorTarget.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(color['path'],colorTarget)
        if not args.native_parent_surface and not args.toolkit_unavailable:nativeOptions+=['--patch-module','java.desktop='+str(destination)]
    if args.orbis_module_map:
        module=load(ROOT/'artifacts/launcher-modulepath-1.95-v1.json');source=Path(module['loaderPolicySource']['path']).read_text(encoding='utf8')
        # Host desktop's two mandatory dependencies are absent from sparse Orbis desktop.
        # Match JNDI's actual platform assignment; only these desktop dependencies differ.
        source=source.replace('"java.desktop",', '"java.desktop", "java.datatransfer", "java.prefs", "java.instrument",')
        ms=out/'host-module-map-source/ModuleLoaderMap.java';ms.parent.mkdir(parents=True);ms.write_text(source,encoding='utf8');mc=out/'host-module-map'
        q=subprocess.run([str(jdk/'javac.exe'),'--patch-module','java.base='+str(ms.parent),'-d',str(mc),str(ms)],capture_output=True,text=True,encoding='utf8',env=env)
        (out/'compile-module-map.log').write_text(q.stdout+q.stderr,encoding='utf8');assert q.returncode==0
        nativeOptions+=['--limit-modules','java.base,java.logging,java.management,java.xml,java.desktop,jdk.unsupported,jdk.crypto.ec,jdk.zipfs,java.naming,jdk.naming.dns,java.sql,java.compiler,java.net.http,java.instrument','--patch-module','java.base='+str(mc),'-Dreference.orbisNaming=true']
    if args.active_controller:
        sources.append(HERE/'active/LegacyGamepad.java');nativeOptions+=['-Dreference.activeController=true']
    if args.startup_failure:
        original=sources[0];txt=original.read_text().replace('bytes=LegacyClassMapping.transform(bytes);','bytes=org.ps4java.legacy.reference.StartupFailureFixture.transform(LegacyClassMapping.transform(bytes));');referenceLoader=out/'LegacyLoader.java';referenceLoader.write_text(txt);sources[0]=referenceLoader
    if args.shutdown_race:
        referenceLoader=out/'LegacyLoader.java';txt=sources[0].read_text().replace('bytes=LegacyClassMapping.transform(bytes);','bytes=org.ps4java.legacy.reference.RaceFixtureTransform.transform(LegacyClassMapping.transform(bytes));');referenceLoader.write_text(txt);sources[0]=referenceLoader
    if args.old_stop_wait:
        old=out/'LegacyRepairs.java';old.write_text('package org.ps4java.legacy; public final class LegacyRepairs {public static byte[] transform(byte[] b){return b;}}');sources=[old if p.name=='LegacyRepairs.java' else p for p in sources]
    snap=out/'source';snap.mkdir();sourceBindings=[]
    for p in sources+[HERE/'run_world.py']:
        import shutil
        dst=snap/p.name;shutil.copyfile(p,dst);sourceBindings.append(bind(dst))
    compile=subprocess.run([str(jdk/'javac.exe'),'-encoding','UTF-8','-cp',os.pathsep.join(map(str,parent)),'-d',str(classes),*map(str,sources)],capture_output=True,text=True,encoding='utf8',errors='replace',env=env,timeout=60);(out/'compile.log').write_text(compile.stdout+compile.stderr,encoding='utf8')
    if compile.returncode:raise RuntimeError(str(out/'compile.log'))
    if args.built_classes:
        # Keep only the explicitly required host boundary seams locally. All
        # production transforms/helpers must come from the final Orbis build,
        # rather than an independently host-javac-compiled source equivalent.
        for f in (classes/'org/ps4java/legacy').glob('*.class'):
            if not f.name.startswith(('LegacyLoader','LegacyGamepad')):f.unlink()
    child=[platform['childFacade']['path'],interfaces['childFacade']['path'],supplement['childFacade']['path']]
    if args.joypad:child.insert(0,controller['payloads']['runtime/legacy189/controller-facade.jar']['path'])
    if args.forge_optifine:
        import shutil
        mods=out/'isolated-demo-game/mods';mods.mkdir(parents=True);shutil.copyfile(args.forge_optifine,mods/args.forge_optifine.name)
        if args.joypad:shutil.copyfile(args.joypad,mods/args.joypad.name)

    if args.optifine_overlay:child.insert(0,str(args.optifine_overlay))
    if args.forge:
        if not args.native_tweaker:
            tweakerClasses=out/'tweaker-classes';tweakerClasses.mkdir();tweakerSources=[ROOT/'native/legacy-runtime-v227/NativeTweaker.java',ROOT/'native/legacy-runtime-v227/NativeTransformer.java',ROOT/'native/legacy-runtime-v227/NativeFinalTransformer.java'];sources+=tweakerSources
            launchwrapper=args.content_root/'shared/libraries/net/minecraft/launchwrapper/1.12/launchwrapper-1.12.jar'
            compiled=subprocess.run([str(jdk/'javac.exe'),'--release','8','-encoding','UTF-8','-cp',str(classes)+os.pathsep+str(launchwrapper),'-d',str(tweakerClasses),*map(str,tweakerSources)],capture_output=True,text=True,encoding='utf8',errors='replace',env=env,timeout=60);(out/'compile-tweaker.log').write_text(compiled.stdout+compiled.stderr,encoding='utf8')
            if compiled.returncode:raise RuntimeError(str(out/'compile-tweaker.log'))
            args.native_tweaker=out/'forge-native-tweaker.jar';subprocess.run([str(jdk/'jar.exe'),'--create','--file',str(args.native_tweaker),'-C',str(tweakerClasses),'.'],check=True,env=env,timeout=30)
        child.append(str(args.native_tweaker))
        if args.trace_headers:
            traceSource=HERE/'TraceForgeHeaders.java';sources.append(traceSource);subprocess.run([str(jdk/'javac.exe'),'-cp',str(args.asm),'-d',str(classes),str(traceSource)],check=True,env=env,timeout=30)
            universal=args.content_root/'shared/libraries/net/minecraftforge/forge/1.8.9-11.15.1.2318-1.8.9/forge-1.8.9-11.15.1.2318-1.8.9-universal.jar';overlay=out/'reference-only-header-diagnostic.jar';subprocess.run([str(jdk/'java.exe'),'-cp',str(classes)+os.pathsep+str(args.asm),'org.ps4java.legacy.reference.TraceForgeHeaders',str(universal),str(overlay)],check=True,env=env,timeout=30);child.insert(0,str(overlay))
    plan=args.content_root/('shared/1.8.9/forge-11.15.1.2318/launch-plan.json' if args.forge else 'shared/1.8.9/launch-plan.json')
    if args.forge:nativeOptions+=['--add-opens=java.base/java.net=ALL-UNNAMED']
    if args.native_vm_policy:nativeOptions+=['-Xms768m','-XX:+UseSerialGC','-XX:TieredStopAtLevel=1','-XX:ActiveProcessorCount=4',('-XX:CompressedClassSpaceSize=64m' if args.forge else '-XX:CompressedClassSpaceSize=16m'),('-XX:MaxMetaspaceSize=192m' if args.forge else '-XX:MaxMetaspaceSize=128m'),'-XX:ReservedCodeCacheSize=64m','-Xss2m','-Xcheck:jni','-Dreference.consoleOptions=true']
    agentBinding=None
    if args.stop_boundary_fixture:
        agentSource=HERE/'BoundaryAgent.java';agentClasses=out/'boundary-agent';manifest=out/'boundary-agent.mf';manifest.write_text('Premain-Class: BoundaryAgent\n\n',encoding='utf8');agentJar=out/'boundary-agent.jar'
        for label,cmd in [('compile-boundary-agent',[jdk/'javac.exe','-encoding','UTF-8','-cp',args.asm,'-d',agentClasses,agentSource]),('package-boundary-agent',[jdk/'jar.exe','--create','--file',agentJar,'--manifest',manifest,'-C',agentClasses,'.'])]:
            q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,encoding='utf8',env=env,timeout=30);(out/(label+'.log')).write_text(q.stdout+q.stderr,encoding='utf8');assert q.returncode==0
        nativeOptions+=['-javaagent:'+str(agentJar),'-Dreference.stopBoundary=true'];agentBinding=dict(source=bind(agentSource),jar=bind(agentJar))
    command=[str(jdk/'java.exe'),*nativeOptions,('-Xms768m' if args.native_vm_policy else '-Xms128m'),'-Xmx1536m','-Dps4java.legacy.hidden=true','-Dps4java.legacy.optifine='+str(bool(args.optifine_overlay or args.forge_optifine)).lower(),'-Dreference.shutdownRace='+str(args.shutdown_race).lower(),'-Dreference.settingsTest='+str(args.settings_test).lower(),'-Dreference.ownedLocalWorld='+str(args.owned_local_world).lower(),'-Dreference.ownedLocalTitle='+str(args.owned_local_title).lower(),'-Djava.awt.headless=true','-Dorg.lwjgl.util.NoChecks=false','-cp',os.pathsep.join(map(str,parent)),'org.ps4java.legacy.reference.LegacyWorldSmoke',str(args.content_root),str(out/'isolated-demo-game'),str(plan),*child]
    log=out/'actual-minecraft-main.log'
    try:
        result=subprocess.run(command,stdout=log.open('w',encoding='utf8'),stderr=subprocess.STDOUT,env=env,timeout=(75 if args.old_stop_wait else 180));code=result.returncode;timeout=False
    except subprocess.TimeoutExpired:code=None;timeout=True
    text=log.read_text(encoding='utf8',errors='replace');stable=re.search(r'FIXTURE_NORMAL_QUIT actualMenuStableFrames=(\d+)',text);menu=re.search(r'REAL_GUI_MAIN_MENU class=(\S+) swaps=(\d+) elapsedMs=(\d+)',text)
    # Original Minecraft's normal shutdown calls System.exit(0); a post-main fixture
    # print cannot run. Require the real screen, many actual swaps, explicit normal
    # Quit Game request, the game's own Stopping marker, and successful OS exit.
    passed=code==0 and 'FORGE_REFERENCE_ASSERTION_FAILED' not in text and 'java.lang.AssertionError' not in text and ('FORGE_REFERENCE TWO_WORLD_ENTRIES_SAVE_RELOAD_JOYPAD_OPTIFINE_PASS' in text if args.owned_local_world else 'OWNER_LOCAL_FORGE_TITLE_NORMAL_QUIT' in text if args.owned_local_title else 'WORLD_FIXTURE TWO_WORLD_ENTRIES_SAVE_QUIT_PASS' in text) and 'Stopping!' in text and not timeout
    receipt={'schema':1,'finalBuiltClassFiles':([bind(p) for p in sorted((args.built_classes/'org/ps4java/legacy').glob('*.class'))] if args.built_classes else []),'busyWorldAgent':agentBinding,'busyWorldStopFixture':args.stop_boundary_fixture,'hostRootProductionOverridesRemoved':bool(args.built_classes),'referenceLoaderOverride':bool(args.startup_failure or args.native_parent_surface),'startupFailureInjected':args.startup_failure,'nativeParentSurface':args.native_parent_surface,'orbisModuleMap':args.orbis_module_map,'syntheticControllerActive':args.active_controller,'nativeVmPolicy':args.native_vm_policy,'toolkitUnavailableFixture':args.toolkit_unavailable,'settingsMenusTested':args.settings_test,'geometryPatch':([bind(p)for p in args.geometry_patch.rglob('*.class')]if args.geometry_patch else []),'shutdownRaceForced':args.shutdown_race,'oldStopWait':args.old_stop_wait,'mode':'optifine' if args.optifine_overlay else 'forge' if args.forge else 'vanilla','sources':sourceBindings,'bridgeReceipts':[bind(p) for p in receipts],'classpath':[bind(p) for p in parent if p.is_file()],'childFacades':[bind(p) for p in child],'plan':bind(plan),'gameDirectory':str(out/'isolated-demo-game'),'actualOriginalMainCalled':True,'ownerLocalOfflineTitleReference':args.owned_local_title,'officialDemoArgument':not args.owned_local_title,'fullGameOwnershipClaim':False,'physicalPS4Verified':False,'worldTested':bool(args.owned_local_world or not args.owned_local_title),'hostOpenALDriver':'null','actualMenuStableAndNormalQuit':passed,'observedMainMenuClass':menu[1] if menu else None,'millisecondsToObservedMenu':int(menu[3]) if menu else None,'observedMenuSwaps':int(stable[1]) if stable else None,'exitCode':code,'timedOut':timeout,'log':bind(log),'outputDirectory':str(out)}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8');print(json.dumps({'receipt':str(out/'receipt.json'),'passed':passed,'exitCode':code,'timedOut':timeout}));print(text[-18000:])
if __name__=='__main__':main()
