"""Compile the separate STB/GPU Java fixture and execute genuine desktop STB data checks."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,base64,hashlib,json,os,re,shutil,subprocess,zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
JDK=ROOT/'.deps/jdk-17.0.16+8'
def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(path),sha256=digest,bytes=path.stat().st_size)
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=Path('D:/PS4-Java-Builds/gpu-stb-java-1.22'));args=parser.parse_args()
    out=args.output.resolve()/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,expected=None):
        row=binding(path)
        if expected and row['sha256']!=expected['sha256']:raise ValueError('Changed STB fixture input '+str(path))
        if row['path'] in inputs and inputs[row['path']]!=row:raise ValueError('Input changed during build')
        inputs[row['path']]=row;return row
    def read(name):
        path=ROOT/'artifacts'/name;bind(path);return json.loads(path.read_text(encoding='utf-8-sig'))
    bind(__file__);java=read('stb-java-build.json');native=read('stb-native-build.json');fontref=read('stb-font-java-reference.json');glfw=read('glfw-java-port-build.json');core=read('glfw-java-frame-session-reference.json')
    image=read('openjdk-runtime-image.json');unsupported=read('openjdk-unsupported-image.json')
    assert java['sourceCommit']==native['sourceCommit']=='ad602750ad87939276d1889b28a757061e90715b'
    assert fontref['status']=='passed_desktop_java_stb_font'
    env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin')+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));bind(command[0]);p=subprocess.run(command,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(name=name,command=command,exitCode=p.returncode,log=binding(log)))
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr or 'FATAL ERROR in native method' in p.stdout+p.stderr:raise ValueError('STB fixture command failed '+str(log))
        return p.stdout
    for report in (java,native):
        for row in report['inputs']:bind(row['path'],row)
    paths={}
    for key,row,name in [('core',java['coreJar'],'lwjgl-orbis-core-3.3.1.jar'),('stb',java['stbJar'],'lwjgl-orbis-stb-3.3.1.jar'),('glfw',glfw['jar'],'lwjgl-orbis-glfw-3.3.1.jar'),('gl',glfw['glJar'],'lwjgl-opengl-3.3.1.jar')]:
        bind(row['path'],row);shutil.copyfile(row['path'],out/name);paths[key]=bind(out/name)
    nativecore=Path(core['outputDirectory'])/'lwjgl.dll';row=next(r for r in core['inputs'] if Path(r['path'])==nativecore)
    for original,name in [(row,'lwjgl.dll'),(native['desktopLibrary'],'lwjgl_stb.dll')]:bind(original['path'],original);shutil.copyfile(original['path'],out/name);bind(out/name)
    fixture=ROOT/'native/lwjgl/stb/fonts/fixture';manifest=json.loads((fixture/'fixture.json').read_text());bind(fixture/'fixture.json')
    assert manifest['sourceCommit']=='3b99d83d2625944fc0b8bd328d793fa819b92381' and manifest['license']=='SIL Open Font License 1.1'
    for row in manifest['files']:bind(fixture/row['file'],row)
    notices=[]
    for original,name in [(fixture/'OFL.txt','LICENSE-Abel-OFL-1.1.txt'),(ROOT/'.deps/lwjgl3-3.3.1/LICENSE.md','LICENSE-LWJGL-3.3.1.md'),(Path(java['licenses'][0]['path']),'LICENSE-STB.txt')]:
        bind(original);shutil.copyfile(original,out/name);notices.append(bind(out/name))
    native_source=bind(HERE/'stb_session.cpp');native_header=bind(HERE/'stb_session.h')
    bind(ROOT/'native/lwjgl/stb/png-fixture.json');png=json.loads((ROOT/'native/lwjgl/stb/png-fixture.json').read_text());encoded=base64.b64decode(png['pngBase64']);assert len(encoded)==75 and png['pixels']==[255,0,0,255,0,255,0,255,0,0,255,255,255,255,255,255]
    cp=os.pathsep.join(paths[key]['path'] for key in ('core','glfw','gl','stb'));classes=out/'classes';classes.mkdir()
    sources=[HERE/'java/org/lwjgl/stb/gpu'/name for name in ('StbTextureData.java','Ps4JavaGpuStbSession.java')]
    for source in sources:bind(source)
    # Compile against the same pinned source-built java.base and jdk.unsupported modules.
    modules=[]
    for module,directory,rows in [('java.base',Path(image['directory'])/'classes/java.base',image['classFiles']),('jdk.unsupported',Path(unsupported['sourceClassDirectory']),[r for r in unsupported['inputs'] if r['path'].endswith('.class')])]:
        expected={str(Path(r['path']).resolve()) for r in rows};assert expected=={str(p.resolve()) for p in directory.rglob('*.class')}
        for row in rows:bind(row['path'],row)
        modules.append(dict(module=module,classDirectory=str(directory),boundClasses=len(rows),allClassHashesVerified=True))
    annotation=ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/com.google.code.findbugs/jsr305/3.0.2/25ea2e8b0c338a877313bd4672d3fe056ea78f0d/jsr305-3.0.2.jar';bind(annotation)
    run([JDK/'bin/javac.exe','--system','none','--module-path',os.pathsep.join([str(Path(image['directory'])/'classes'),unsupported['sourceClassDirectory']]),'--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-XDstringConcat=inline','-cp',cp+os.pathsep+str(annotation),'-d',classes,*sources],'compile-production-fixture')
    jar=out/'ps4-java-gpu-stb.jar'
    with zipfile.ZipFile(jar,'w') as z:
        def entry(name,data):
            info=zipfile.ZipInfo(name,(2026,10,16,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)
        for path in sorted(classes.rglob('*.class')):
            data=path.read_bytes();assert data[:4]==b'\xca\xfe\xba\xbe' and int.from_bytes(data[6:8],'big')==61;bind(path);entry(path.relative_to(classes).as_posix(),data)
        entry('stb-gpu/quadrants.png',encoded)
        for name in ('Abel-Regular.ttf','OFL.txt','fixture.json'):entry('stb-gpu/'+name,(fixture/name).read_bytes())
    bind(jar);reference=HERE/'java/org/lwjgl/stb/gpu/StbGpuReference.java';bind(reference);refclasses=out/'reference-classes';refclasses.mkdir()
    run([JDK/'bin/javac.exe','--release','17','-cp',cp+os.pathsep+str(jar),'-d',refclasses,reference],'compile-data-reference')
    for path in refclasses.rglob('*.class'):bind(path)
    missing=out/'missing-native';missing.mkdir();shutil.copyfile(out/'lwjgl.dll',missing/'lwjgl.dll');bind(missing/'lwjgl.dll')
    cases=[];workers=[]
    for mode in ('success','corrupt-font','wrong-origin','missing-native'):
        options=['-Xcheck:jni','-Xmx128m','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system','-Djava.library.path='+str(missing if mode=='missing-native' else out)]
        if mode=='corrupt-font':options+=['-Dps4java.gpu.stb.corruptFont=true']
        own=out/'wrong-origin.jar' if mode=='wrong-origin' else jar
        output=run([JDK/'bin/java.exe',*options,'-cp',str(refclasses)+os.pathsep+cp+os.pathsep+str(jar),'org.lwjgl.stb.gpu.StbGpuReference',paths['core']['path'],paths['stb']['path'],own,out,mode],'data-'+mode)
        assert 'STB_GPU_REFERENCE_PASS '+mode in output
        if mode=='success':
            matched=re.findall(r'STB_GPU_DATA_PASS checks=(\d+) atlasNonzero=(\d+) atlasPartial=(\d+) atlasSha=([0-9a-f]{64}) canvasSha=([0-9a-f]{64})',output);assert len(matched)==2 and matched[0]==matched[1]
            for checks,nonzero,partial,atlas,canvas in matched:workers.append(dict(checks=int(checks),atlasNonzero=int(nonzero),atlasPartial=int(partial),atlasSha256=atlas,canvasSha256=canvas))
        else:assert 'STB_GPU_DATA_REJECT '+mode in output
        cases.append(dict(mode=mode,passed=True,actualJavaExecuted=True,actualStbJniExecuted=mode in ('success','corrupt-font')))
    bind(out/'canvas.rgba');bind(out/'decoded.rgba')
    # The production GL sampler coordinates must target the independently executed pixel data.
    canvas=(out/'canvas.rgba').read_bytes();png_pixels=(out/'decoded.rgba').read_bytes();assert png_pixels==bytes(png['pixels'])
    sample_points=[(20,20),(112,580),(370,542),(106,160)]
    font_samples=[list(canvas[((y//2)*640+x//2)*4:((y//2)*640+x//2)*4+4]) for x,y in sample_points]
    sample_report=out/'pixel-samples.json';sample_report.write_text(json.dumps(dict(fontPoints=sample_points,fontSamples=font_samples),indent=2)+'\n');bind(sample_report)
    # Initial bring-up can inspect the generated sample report; release requires exact production constants.
    expected=[[10,22,36,255],[80,255,190,255],[80,255,190,255],[255,0,0,255]]
    if font_samples!=expected:raise ValueError('Choose actual glyph interior probe coordinates from '+str(sample_report))
    report=dict(schema=1,status='passed_desktop_java_stb_gpu_data_reference',outputDirectory=str(out),inputs=list(inputs.values()),commands=commands,sourceVersion='3.3.1',sourceCommit=java['sourceCommit'],fontManifest=binding(fixture/'fixture.json'),fontLicense='SIL Open Font License 1.1',sourceBuiltCompilationModules=modules,coreJar=paths['core'],stbJar=paths['stb'],glfwJar=paths['glfw'],glJar=paths['gl'],workerJar=binding(jar),cases=cases,casesPassed=len(cases),workers=workers,pixelSamples=binding(sample_report),actualJavaExecuted=True,actualStbJniExecuted=True,gpuExecuted=False,consoleTested=False,nativePlay=False,limits=['Windows tests execute actual STB JNI for image/font resource preparation; they do not execute the PS4 GPU window.','Atlas hashes establish repeat determinism on this PC only; the console checks stable interior/background samples and its own guarded raster output.'])
    for row in inputs.values():assert binding(row['path'])==row
    reference_target=ROOT/'artifacts/gpu-stb-java-reference-1.22.json';reference_target.write_text(json.dumps(report,indent=2)+'\n');(out/'reference-report.json').write_bytes(reference_target.read_bytes())
    build=dict(schema=1,status='compiled_private_java_stb_gpu_fixture',outputDirectory=str(out),sourceVersion='3.3.1',sourceCommit=java['sourceCommit'],inputs=list(inputs.values()),workerJar=binding(jar),jar=binding(jar),nativeSource=native_source,nativeHeader=native_header,notices=notices,coreJar=paths['core'],stbJar=paths['stb'],glfwJar=paths['glfw'],glJar=paths['gl'],sourceBuiltCompilationModules=modules,referenceReport=binding(reference_target),expectedResult=511,expectedFrames=2,expectedFlips=3,expectedPhases=[0,1,2,3,4],entryClass='org/lwjgl/stb/gpu/Ps4JavaGpuStbSession',entryMethod='run',entrySignature='(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I',consoleTested=False,nativePlay=False)
    target=ROOT/'artifacts/gpu-stb-java-build-1.22.json';target.write_text(json.dumps(build,indent=2)+'\n');(out/'build-report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=build['status'],workerJar=build['workerJar'],reference=str(reference_target))))
if __name__=='__main__':main()
