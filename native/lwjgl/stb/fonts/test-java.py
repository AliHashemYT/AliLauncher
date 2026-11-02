"""Build and execute the separate trusted-font Java worker against frozen source-built JNI."""
from datetime import datetime, timezone
from pathlib import Path
import argparse, hashlib, importlib.util, json, os, re, shutil, subprocess, zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
JDK = ROOT/'.deps/jdk-17.0.16+8'
PIN = 'ad602750ad87939276d1889b28a757061e90715b'

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def binding(path, expected=None):
    path=Path(path).resolve();digest=sha(path)
    if expected is not None and digest != expected: raise ValueError('Bound font input changed: '+str(path))
    return {'path':str(path),'sha256':digest}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path('D:/PS4-Java-Builds/lwjgl-stb-font-reference'))
    args=parser.parse_args();out=args.output.resolve()/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin')+os.pathsep+env['PATH']
    def bind(path,expected=None):
        row=binding(path,expected);old=inputs.get(row['path'])
        if old is not None and old!=row:raise ValueError('Changed bound font input')
        inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,errors='replace',env=env,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append({'name':name,'command':cmd,'exitCode':p.returncode,'log':str(log),'logSha256':sha(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr or 'FATAL ERROR in native method' in p.stdout+p.stderr:raise ValueError('Font Java reference failed: '+str(log))
        return p.stdout
    bind(__file__);bind(HERE/'fetch-fixture.py')
    spec=importlib.util.spec_from_file_location('font_fixture',HERE/'fetch-fixture.py');fixture_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture_module)
    manifest=read(HERE/'fixture/fixture.json')
    if len(manifest['files'])!=len(fixture_module.FILES) or {row['file'] for row in manifest['files']}!=set(fixture_module.FILES):raise ValueError('Require exactly the pinned font and OFL license')
    canonical={'font':'Abel Regular','sourceRepository':'https://github.com/google/fonts','sourceCommit':fixture_module.PIN,
               'license':'SIL Open Font License 1.1','modified':False,'reservedFontName':'Abel','licenseIncludedInProbeJar':True}
    if any(manifest.get(key)!=value for key,value in canonical.items()):raise ValueError('Font manifest provenance is not canonical')
    for row in manifest['files']:
        if row['sourceUrl']!=fixture_module.BASE+row['file'] or (row['sha256'],row['bytes'])!=fixture_module.FILES[row['file']]:raise ValueError('Font fixture provenance changed')
        bind(HERE/'fixture'/row['file'],row['sha256'])
    independent=fixture_module.inspect((HERE/'fixture/Abel-Regular.ttf').read_bytes())
    if independent!=manifest['independentSfntMetadata']:raise ValueError('Font metadata independently recomputed differs')
    if (HERE/'fixture/expected.properties').read_text(encoding='ascii')!=fixture_module.properties(independent):raise ValueError('Worker expected metadata differs from independently read SFNT tables')
    native=read(ROOT/'artifacts/stb-native-build.json');java=read(ROOT/'artifacts/stb-java-build.json')
    image=read(ROOT/'artifacts/openjdk-runtime-image.json');unsupported=read(ROOT/'artifacts/openjdk-unsupported-image.json')
    core=read(ROOT/'artifacts/glfw-java-frame-session-reference.json')
    if native['sourceCommit']!=PIN or java['sourceCommit']!=PIN:raise ValueError('Require source-built pinned LWJGL STB 3.3.1')
    jdk_pin='4393b4c31a406bdf46aea1c092c1828846a5b962'
    if image['sourceCommit']!=jdk_pin or unsupported['sourceCommit']!=jdk_pin:raise ValueError('Require pinned source-built Java 17 modules')
    compilation_modules=[]
    for module,directory,rows in [('java.base',Path(image['directory'])/'classes/java.base',image['classFiles']),
                                  ('jdk.unsupported',Path(unsupported['sourceClassDirectory']),[r for r in unsupported['inputs'] if r['path'].endswith('.class')])]:
        directory=directory.resolve();expected_classes={str(Path(row['path']).resolve()) for row in rows}
        if expected_classes!={str(path.resolve()) for path in directory.rglob('*.class')}:raise ValueError('Source-built module class inventory differs: '+module)
        for row in rows:bind(row['path'],row['sha256'])
        compilation_modules.append({'module':module,'sourceCommit':jdk_pin,'classDirectory':str(directory),'boundClasses':len(rows),'allClassHashesVerified':True})
    for report in (native,java):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    for key,name in [('coreJar','lwjgl-orbis-core-3.3.1.jar'),('stbJar','lwjgl-orbis-stb-3.3.1.jar')]:
        old=java[key];bind(old['path'],old['sha256']);shutil.copyfile(old['path'],out/name);bind(out/name)
    core_path=Path(core['outputDirectory'])/'lwjgl.dll';core_dll=next(row for row in core['inputs'] if Path(row['path'])==core_path)
    for old,name in [(core_dll,'lwjgl.dll'),(native['desktopLibrary'],'lwjgl_stb.dll')]:
        bind(old['path'],old['sha256']);shutil.copyfile(old['path'],out/name);bind(out/name)
    api_paths=['modules/lwjgl/stb/src/generated/java/org/lwjgl/stb/STBTruetype.java',
               'modules/lwjgl/stb/src/generated/c/org_lwjgl_stb_STBTruetype.c',
               'modules/lwjgl/stb/src/generated/c/org_lwjgl_stb_STBTTFontinfo.c',
               'modules/lwjgl/stb/src/main/c/stb_truetype.h','LICENSE.md']
    source=ROOT/'.deps/lwjgl3-3.3.1';api=[]
    for relative in api_paths:
        path=source/relative;bind(path)
        pinned=subprocess.run(['git','-c','safe.directory='+str(source),'-C',str(source),'show',PIN+':'+relative],capture_output=True,timeout=30)
        if pinned.returncode or pinned.stdout.replace(b'\r\n',b'\n')!=path.read_bytes().replace(b'\r\n',b'\n'):raise ValueError('Font API source not pinned: '+relative)
        api.append({**binding(path),'sourceUrl':'https://github.com/LWJGL/lwjgl3/blob/'+PIN+'/'+relative,'sourceCommit':PIN})
    classes=out/'classes';classes.mkdir();cp=os.pathsep.join(str(out/name) for name in ['lwjgl-orbis-core-3.3.1.jar','lwjgl-orbis-stb-3.3.1.jar'])
    worker=HERE/'java/org/lwjgl/stb/fonts/Ps4JavaSTBFontSession.java';bind(worker)
    annotation=ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/com.google.code.findbugs/jsr305/3.0.2/25ea2e8b0c338a877313bd4672d3fe056ea78f0d/jsr305-3.0.2.jar';bind(annotation)
    run([JDK/'bin/javac.exe','--system','none','--module-path',os.pathsep.join((str(Path(image['directory'])/'classes'),unsupported['sourceClassDirectory'])),
         '--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-XDstringConcat=inline','-cp',cp+os.pathsep+str(annotation),'-d',classes,worker],'compile-font-worker')
    jar=out/'ps4-java-stb-font-probe.jar'
    def entry(target,name,data):
        info=zipfile.ZipInfo(name,(2026,7,21,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;target.writestr(info,data)
    with zipfile.ZipFile(jar,'w') as target:
        for path in sorted(classes.rglob('*.class')):
            data=path.read_bytes()
            if data[:4]!=b'\xca\xfe\xba\xbe' or int.from_bytes(data[6:8],'big')!=61:raise ValueError('Font worker class is not Java 17')
            entry(target,path.relative_to(classes).as_posix(),data);bind(path)
        for name in ['Abel-Regular.ttf','OFL.txt','fixture.json','expected.properties']:
            path=HERE/'fixture'/name;bind(path);entry(target,'stb-font/'+name,path.read_bytes())
    bind(jar);reference=HERE/'java/STBFontReference.java';bind(reference);refclasses=out/'reference-classes';refclasses.mkdir()
    run([JDK/'bin/javac.exe','--release','17','-cp',cp+os.pathsep+str(jar),'-d',refclasses,reference],'compile-font-reference')
    for path in refclasses.rglob('*.class'):bind(path)
    missing=out/'missing-native';missing.mkdir();shutil.copyfile(out/'lwjgl.dll',missing/'lwjgl.dll');bind(missing/'lwjgl.dll')
    cases=[];workers=[];checks=0
    for case in ['success','corrupt','wrongorigin','missingnative']:
        options=['-Xcheck:jni','-Xmx128m','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system','-Djava.library.path='+str(missing if case=='missingnative' else out)]
        if case=='corrupt':options+=['-Dps4java.stb.font.corruptFixture=true']
        own=(out/'wrong-origin.jar').as_posix() if case=='wrongorigin' else jar.as_posix()
        output=run([JDK/'bin/java.exe',*options,'-cp',str(refclasses)+os.pathsep+cp+os.pathsep+str(jar),'STBFontReference',own,case],'execute-'+case)
        if 'STB_FONT_REFERENCE_PASS '+case not in output or (case!='success' and 'STB_FONT_REFERENCE_REJECT '+case not in output):raise ValueError('Actual font execution marker missing')
        if case=='success':
            matched=re.findall(r'STB_FONT_WORKER_PASS result=(\d+) checks=(\d+) bitmapAllocations=(\d+) bitmapFrees=(\d+) packBegins=(\d+) packEnds=(\d+) atlasSha256=([0-9a-f]{64}) glyphSha256=([0-9a-f]{64})',output)
            if len(matched)!=2:raise ValueError('Expected two actual font workers')
            for result,count,allocated,freed,begins,ends,atlas,glyph in matched:
                if result!='511' or allocated!=freed or begins!=ends:raise ValueError('Incomplete font result/resource imbalance')
                workers.append({'result':int(result),'checks':int(count),'bitmapAllocations':int(allocated),'bitmapFrees':int(freed),'packBegins':int(begins),'packEnds':int(ends),'atlasSha256':atlas,'glyphSha256':glyph})
            if workers[0]!=workers[1]:raise ValueError('Font repeated worker differs')
            checks=sum(w['checks'] for w in workers)
        cases.append({'mode':case,'passed':True,'actualJavaExecuted':True,'actualJniExecuted':case in ('success','missingnative'),
                      'actualStbJniExecuted':case=='success','expectedNativeLoadRejection':case=='missingnative'})
    for row in list(inputs.values()):binding(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_java_stb_font','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
            'sourceVersion':'3.3.1','sourceCommit':PIN,'apiAndLicenseBindings':api,
            'sourceBuiltCompilationModules':compilation_modules,
            'nativeBuild':binding(ROOT/'artifacts/stb-native-build.json'),'javaBuild':binding(ROOT/'artifacts/stb-java-build.json'),
            'fixtureManifest':binding(HERE/'fixture/fixture.json'),'fixtureSourceCommit':manifest['sourceCommit'],'fixtureBytes':35220,'fixtureLicense':manifest['license'],
            'coreJar':binding(out/'lwjgl-orbis-core-3.3.1.jar'),'stbJar':binding(out/'lwjgl-orbis-stb-3.3.1.jar'),'workerJar':binding(jar),
            'coreNative':binding(out/'lwjgl.dll'),'stbNative':binding(out/'lwjgl_stb.dll'),'cases':cases,'casesPassed':len(cases),'workers':workers,
            'checks':checks,'actualResult':511,'expectedResult':511,'successfulJavaWorkers':2,'actualJavaExecuted':True,'actualJniExecuted':True,'injectedSuccessJava':False,
            'initFontVerified':True,'cmapVerified':True,'independentGlyphMetricsVerified':True,'glyphRasterizationVerified':True,'glyphSubpixelRasterizationVerified':True,
            'atlasPackingVerified':True,'integerFloatByteGuardsVerified':True,'generatedApiBoundsVerified':True,'trustedFontHashGateVerified':True,
            'malformedNativeSafeHeaderRejectionVerified':True,'arbitraryMalformedFontsPassedToUnboundedParser':False,
            'explicitBitmapAndPackCleanupVerified':True,'nativeAllocationLeakDetectorUsed':False,'repeatDeterminismVerified':True,
            'maskGroups':{'1':'origin/hash and initFont','2':'cmap and hmtx metrics','4':'glyf boxes/empty semantics','8':'allocated and caller rasterization','16':'subpixel rasterization',
                          '32':'ASCII atlas and quads','64':'atlas exhaustion/generated output checks','128':'hash-gated malformed inputs and safe native header rejection','256':'repeat cleanup'},
            'platform':'Windows desktop JNI with Orbis Java loader configuration','consoleTested':False,'nativePs4GlyphRenderingVerified':False,
            'nativePs4GlyphRenderingStatus':'pending actual PS4 execution; no console/FTP/package action performed','gpuVerified':False,'completeLwjglRuntime':False,'nativePlay':False,
            'limits':['Trusted single static TTF fixture only; no general untrusted-font safety guarantee.',
                      'Balanced explicit frees and PackEnd calls verified; no process-wide native leak detector.',
                      'Raster hashes establish repeat determinism on this PC JNI build; they are not claimed as cross-platform PS4 goldens.']}
    data=json.dumps(report,indent=2)+'\n';(out/'reference-report.json').write_text(data,encoding='utf-8');target=ROOT/'artifacts/stb-font-java-reference.json';target.write_text(data,encoding='utf-8')
    build={'schema':1,'status':'compiled_independent_java_stb_font_probe','outputDirectory':str(out),'sourceVersion':'3.3.1','sourceCommit':PIN,
           'workerSource':binding(worker),'workerJar':binding(jar),'fixtureManifest':binding(HERE/'fixture/fixture.json'),'referenceReport':binding(out/'reference-report.json'),
           'compileCommands':commands[:2],'javaClassMajor':61,'sourceBuiltJavaBaseCompilation':True,'sourceBuiltCompilationModules':compilation_modules,
           'sourceBuiltStbJar':report['stbJar'],'sourceBuiltCoreJar':report['coreJar'],
           'ps4Packaged':False,'consoleTested':False,'nativePs4GlyphRenderingVerified':False}
    (ROOT/'artifacts/stb-font-java-build.json').write_text(json.dumps(build,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'cases':len(cases),'checks':checks,'actualResult':511,'workerJar':str(jar),'report':str(target),'workers':workers}))

if __name__=='__main__':main()
