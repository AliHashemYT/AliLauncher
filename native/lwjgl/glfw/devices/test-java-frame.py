"""Real Java texture/swap into production frame copier and VideoOut consumer.

The kernel driver is explicitly PC supplied. Hardware presentation stays false.
"""
from datetime import datetime,timezone
import importlib.util,json,os,re,subprocess,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)

def main():
    out=Path('D:/PS4-Java-Builds/java-frame-consumer')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH']
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting hash '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('Frame check failed '+str(log))
        return p.stdout
    bind(__file__);here=Path(__file__).parent
    native=read(ROOT/'artifacts/glfw34-native-build.json');host=read(ROOT/'artifacts/glfw34-foundation-desktop-reference.json')
    provider=read(ROOT/'artifacts/glfw-provider-build.json');devices=read(ROOT/'artifacts/glfw-device-hooks-reference.json')
    java=read(ROOT/'artifacts/glfw-java-port-build.json');runner=read(ROOT/'artifacts/glfw-java-runner-build.json')
    previous=read(ROOT/'artifacts/glfw-java-input-reference.json')
    for report in (native,host,provider,devices):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    private=Path(native['outputDirectory'])/'source'
    includes=['-I',private/'src','-I',private/'include','-I',here,'-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include']
    targets=[]
    for name in ('device_hooks.c','frame_copy.c','orbis_video_consumer.c'):
        src=here/name;bind(src);obj=out/(src.stem+'-orbis.o');dep=out/(src.stem+'-orbis.d')
        run([b.LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-D__ORBIS__=1',
            '-isysroot',b.SDK,'-isystem',b.SDK/'include',*includes,'-MD','-MF',dep,'-c',src,'-o',obj],'compile-orbis-'+src.stem)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        targets.append(bind(obj))
    original_link=list(next(row['command'] for row in devices['commands'] if row['log'].endswith('strict-orbis-layout-link.log')))
    replacements={Path(row['path']).name:row['path'] for row in targets}
    link=[replacements.get(Path(arg).name,arg) for arg in original_link]
    elf=out/'frame-consumer-full-layout-link.elf';link[link.index('-o')+1]=str(elf)
    for arg in link:
        if Path(arg).is_file():bind(arg)
    run(link,'strict-orbis-frame-consumer-link');bind(elf)
    clock=Path(devices['outputDirectory'])/'clock_reference_api.h';bind(clock)
    sources=[here/'device_hooks.c',here/'frame_copy.c',here/'orbis_video_consumer.c',here/'java_frame_reference.c',
        Path(provider['source']['path']),Path(provider['inputSource']['path'])]
    objects=[]
    for src in sources:
        bind(src);obj=out/(src.stem+'-host.o')
        run([b.LLVM/'clang.exe','-std=gnu11','-O2','-DPS4JAVA_GLFW_PLATFORM_REFERENCE=1',
            '-I',clock.parent,'-idirafter',b.SDK/'include',*includes,'-I',b.JDK/'include','-I',b.JDK/'include/win32',
            '-c',src,'-o',obj],'compile-host-'+src.stem)
        objects.append(str(obj));bind(obj)
    glfw_objects=[row['command'][row['command'].index('-o')+1] for row in host['commands'] if row['command'][0].endswith('clang.exe') and '-c' in row['command']]
    imports=next(row['command'][row['command'].index('-l')+1] for row in host['commands'] if row['command'][0].endswith('llvm-dlltool.exe'))
    for path in (*glfw_objects,imports):bind(path)
    dll=out/'lwjgl_glfw.dll';run([b.LLVM/'clang.exe','-shared','-static',*objects,*glfw_objects,imports,'-o',dll],'link-real-glfw-jni');bind(dll)
    for name in ('lwjgl.dll','lwjgl_opengl.dll'):
        original=Path(previous['outputDirectory'])/name;bind(original);shutil.copyfile(original,out/name);bind(out/name)
    fixture=here/'JavaFrameReference.java';bind(fixture);classes=out/'classes';classes.mkdir()
    cp=os.pathsep.join((java['coreJar']['path'],java['glJar']['path'],runner['fixtureJar']['path']))
    for path in cp.split(os.pathsep):bind(path)
    run([b.JDK/'bin/javac.exe','--release','17','-cp',cp,'-d',classes,fixture],'compile-actual-java-frame')
    output=run([b.JDK/'bin/java.exe','-Xmx128m','-Xcheck:jni','-Dos.name=Orbis','-Dos.arch=amd64',
        '-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.opengl.explicitInit=true',
        '-Djava.library.path='+str(out),'-cp',str(classes)+os.pathsep+cp,'JavaFrameReference'],'execute-real-java-frame')
    match=re.search(r'JAVA_FRAME_REFERENCE_PASS checks=(\d+) console=0',output)
    if not match:raise ValueError('Actual Java frame result absent')
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_java_frame_consumer_and_strict_linked_orbis',
        'outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,'checks':int(match[1]),
        'objects':targets,'strictLink':b.binding(elf),'actualJavaGlfwSwapExecuted':True,
        'actualOpenGLTextureDrawExecuted':True,'productionVideoConsumerExecuted':True,
        'sourceResolution':[640,360],'destinationResolution':[1280,720],
        'suppliedKernelDriver':True,'consoleTested':False,'videoOutPresented':False,'nativePlay':False,
        'scope':'Actual Java LWJGL texture/FBO drawing and GLFW swaps through Mesa, production RGBA/BGRA conversion and VideoOut consumer. Two lifecycle runs validate scaled corner pixels, pitch/outer canaries, timeout ownership, recovery and submit failures. Kernel results are supplied on PC; Orbis source separately compiles and strict-links. No hardware frame or gameplay claim.'}
    data=json.dumps(report,indent=2)+'\n';(out/'reference-report.json').write_text(data)
    target=ROOT/'artifacts/glfw-java-frame-reference.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'checks':report['checks'],'report':str(target)}))

if __name__=='__main__':main()
