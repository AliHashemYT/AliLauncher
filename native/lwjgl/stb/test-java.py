"""Run the genuine source-built STB module through Java and native callbacks."""
from datetime import datetime,timezone
import importlib.util,json,os,shutil,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
FIXTURE='''
import org.lwjgl.stb.Ps4JavaSTBSession;
public final class STBReference {
    public static void main(String[] args)throws Exception {
        boolean failureExpected=!"success".equals(args[1]);int count=0;
        for(int i=0;i<(failureExpected?1:2);++i){
            try {
                int mask=Ps4JavaSTBSession.run(args[0]);
                if(failureExpected||mask!=255)throw new AssertionError("unexpected complete STB outcome");
                count+=Ps4JavaSTBSession.checks();
            }catch(AssertionError|UnsatisfiedLinkError expected){
                if(!failureExpected)throw expected;
                if(expected.getMessage()!=null&&expected.getMessage().equals("unexpected complete STB outcome"))throw expected;
                System.out.println("STB_REFERENCE_REJECT "+args[1]+" type="+expected.getClass().getName());
            }
        }
        System.out.println("STB_REFERENCE_PASS "+args[1]+" result="+(failureExpected?0:255)+" checks="+count);
    }
}
'''

def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-stb-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(b.LLVM)+os.pathsep+env['PATH']
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting STB reference binding '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('STB Java reference failed '+str(log))
        return p.stdout
    bind(__file__);here=Path(__file__).parent
    native=read(ROOT/'artifacts/stb-native-build.json');java=read(ROOT/'artifacts/stb-java-build.json')
    image=read(ROOT/'artifacts/openjdk-runtime-image.json');unsupported=read(ROOT/'artifacts/openjdk-unsupported-image.json')
    core=read(ROOT/'artifacts/glfw-java-frame-session-reference.json')
    for report in (native,java):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    for key,name in [('coreJar','lwjgl-orbis-core-3.3.1.jar'),('stbJar','lwjgl-orbis-stb-3.3.1.jar')]:
        old=java[key];bind(old['path'],old['sha256']);shutil.copyfile(old['path'],out/name);bind(out/name)
    source=here/'java/org/lwjgl/stb/Ps4JavaSTBSession.java';bind(source);bind(here/'png-fixture.json')
    core_path=Path(core['outputDirectory'])/'lwjgl.dll'
    core_dll=next(row for row in core['inputs'] if Path(row['path'])==core_path);bind(core_dll['path'],core_dll['sha256'])
    for old,name in [(core_dll,'lwjgl.dll'),(native['desktopLibrary'],'lwjgl_stb.dll')]:
        bind(old['path'],old['sha256']);shutil.copyfile(old['path'],out/name);bind(out/name)
    classes=out/'classes';classes.mkdir();cp=os.pathsep.join(str(out/name) for name in ['lwjgl-orbis-core-3.3.1.jar','lwjgl-orbis-stb-3.3.1.jar'])
    annotation=ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/com.google.code.findbugs/jsr305/3.0.2/25ea2e8b0c338a877313bd4672d3fe056ea78f0d/jsr305-3.0.2.jar';bind(annotation)
    run([b.JDK/'bin/javac.exe','--system','none','--module-path',os.pathsep.join((str(Path(image['directory'])/'classes'),unsupported['sourceClassDirectory'])),
        '--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-XDstringConcat=inline','-cp',cp+os.pathsep+str(annotation),'-d',classes,source],'compile-production-probe')
    jar=out/'ps4-java-stb-probe.jar'
    with zipfile.ZipFile(jar,'w') as target:
        for path in sorted(classes.rglob('*.class')):
            entry=zipfile.ZipInfo(path.relative_to(classes).as_posix(),(2026,7,21,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;target.writestr(entry,path.read_bytes());bind(path)
    bind(jar);fixture=out/'STBReference.java';fixture.write_text(FIXTURE);bind(fixture);refclasses=out/'reference-classes';refclasses.mkdir()
    run([b.JDK/'bin/javac.exe','--release','17','-cp',cp+os.pathsep+str(jar),'-d',refclasses,fixture],'compile-reference-fixture')
    for path in refclasses.rglob('*.class'):bind(path)
    missing=out/'missing-native';missing.mkdir();shutil.copyfile(out/'lwjgl.dll',missing/'lwjgl.dll');bind(missing/'lwjgl.dll')
    cases=['success','corrupt','wrongorigin','missingnative'];checks=0
    for case in cases:
        options=['-Xcheck:jni','-Xmx128m','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system','-Djava.library.path='+str(missing if case=='missingnative' else out)]
        if case=='corrupt':options+=['-Dps4java.stb.corruptFixture=true']
        own=(out/'wrong-origin.jar').as_posix() if case=='wrongorigin' else jar.as_posix()
        output=run([b.JDK/'bin/java.exe',*options,'-cp',str(refclasses)+os.pathsep+cp+os.pathsep+str(jar),'STBReference',own,case],'execute-'+case)
        if 'STB_REFERENCE_PASS '+case not in output or (case!='success' and 'STB_REFERENCE_REJECT '+case not in output):raise ValueError('Actual STB execution marker missing')
        if case=='success':
            import re
            match=re.search(r'result=255 checks=(\d+)',output)
            if not match:raise ValueError('Actual full STB result missing')
            checks=int(match[1])
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_java_stb','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'nativeBuild':b.binding(ROOT/'artifacts/stb-native-build.json'),'javaBuild':b.binding(ROOT/'artifacts/stb-java-build.json'),
        'coreJar':{**b.binding(out/'lwjgl-orbis-core-3.3.1.jar'),'bytes':(out/'lwjgl-orbis-core-3.3.1.jar').stat().st_size},
        'stbJar':{**b.binding(out/'lwjgl-orbis-stb-3.3.1.jar'),'bytes':(out/'lwjgl-orbis-stb-3.3.1.jar').stat().st_size},
        'fixtureJar':{**b.binding(jar),'bytes':jar.stat().st_size},'casesPassed':len(cases),'checks':checks,'actualResult':255,'expectedResult':255,
        'successfulJavaWorkers':2,'actualJavaExecuted':True,'actualJniExecuted':True,'injectedSuccessJava':False,
        'pngDecodeAndPixelsVerified':True,'pngCallbackEncodeRoundtripVerified':True,'imageResizeBoundsVerified':True,'rectanglePackingVerified':True,
        'invalidFontHeaderRejected':True,'truetypeGlyphRenderingVerified':False,'malformedAndTruncatedRejected':True,'nativeAllocationsReleased':True,
        'maskGroups':{'1':'origin and PNG metadata','2':'RGBA pixels and bounds','4':'RGB conversion','8':'native PNG callback roundtrip','16':'malformed and truncated PNG rejection',
            '32':'native resize and output bounds','64':'rectangle packing and invalid font header','128':'repeat decode and explicit resource cleanup'},
        'consoleTested':False,'javaStbVerified':False,'completeLwjglRuntime':False,'nativePlay':False}
    data=json.dumps(report,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/stb-java-reference.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'cases':len(cases),'checks':checks,'actualResult':255,'report':str(target)}))
if __name__=='__main__':main()
