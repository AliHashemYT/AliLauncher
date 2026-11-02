"""Build the native GPU/real Java GL session in a new private executable."""
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent


def binding(path):
    path=Path(path).resolve()
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    inputs={};commands=[]
    def bind(path,row=None):
        current=binding(path)
        if row is not None and current['sha256']!=row['sha256']:raise ValueError('Changed Java GPU session input: '+current['path'])
        if current['path'] in inputs and inputs[current['path']]!=current:raise ValueError('Input changed mid-build')
        inputs[current['path']]=current;return current
    def read(name):
        path=ROOT/'artifacts'/name;bind(path);return json.loads(path.read_text())
    layout=read('gpu-java-combined-jvm-link.json');gpu=read('gpu-egl-link-1.09.json');runner=read('lwjgl-opengl-runner-build-1.34.json')
    old_java=read('openjdk-zero-opengl-candidate.json')
    if layout['status']!='strict_linked_native_gpu_jvm_layout' or runner['expectedResult']!=511:raise ValueError('Require genuine linked JVM and Java GL runner')
    for data in (layout,gpu,runner,old_java):
        for row in data['inputs']:bind(row['path'],row)
    bind(__file__);bind(HERE/'main.c');bind(HERE/'java_session.cpp')
    out=Path('D:/PS4-Java-Builds/gpu-java-session-1.10')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    build_id=str(uuid.uuid4());identity=out/'identity.h'
    identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+gpu['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+gpu['eglArchiveSetSha256']+'"\n');bind(identity)
    bootstrap=out/'zero_bootstrap_gpu.cpp';text=Path(runner['generatedBootstrap']['path']).read_text()
    anchor='{const_cast<char*>("-Xms8m"),nullptr},'
    if text.count(anchor)!=1:raise ValueError('Changed bootstrap VM stack option anchor')
    text=text.replace(anchor,anchor+'{const_cast<char*>("-Xss8m"),nullptr},')
    text=text.replace('/data/ps4java/hs_err_zero.log','/data/ps4java/gpu-probe/hs_err_gpu1.10.log')
    bootstrap.write_text(text);bind(bootstrap)
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    def run(argv,name):
        argv=list(map(str,argv));bind(argv[0]);env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
        p=subprocess.run(argv,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':argv,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
        if name.startswith('compile-'):
            for line in p.stderr.splitlines():
                match=re.fullmatch(r'\.+ (.+)',line)
                if match:bind(match.group(1))
        return p.stdout
    native=list(next(c['command'] for c in gpu['commands'] if '-c' in c['command'] and Path(c['command'][c['command'].index('-c')+1]).name=='main.c'))
    native=[str(out) if x==gpu['outputDirectory'] else x for x in native]
    main_obj=out/'gpu_java_main.o';native[native.index('-c')+1]=str(HERE/'main.c');native[native.index('-o')+1]=str(main_obj);run(native,'compile-main');bind(main_obj)
    # Reuse the exact verified runner compiler ABI, with a private source and
    # explicit bounded-stack reports. All Java/JNI libraries stay unchanged.
    cpp=list(next(c['command'] for c in runner['commands'] if '-c' in c['command'] and 'zero_bootstrap_gl.cpp' in ' '.join(c['command'])))
    if '-MD' in cpp:
        pos=cpp.index('-MD');cpp=cpp[:pos]+cpp[cpp.index('-c'):]
    cpp[1:1]=['-H','-fstack-usage','-Wframe-larger-than=32768','-I',str(HERE)]
    objects=[]
    for source,name in ((bootstrap,'zero-bootstrap-gpu'),(HERE/'java_session.cpp','gpu-java-session')):
        command=list(cpp);obj=out/(name+'.o');command[command.index('-c')+1]=str(source);command[command.index('-o')+1]=str(obj)
        run(command,'compile-'+name);objects.append(bind(obj))
    command=list(layout['commands'][0]['command'])
    original_main=next(o for o in gpu['probeObjects'] if Path(o['path']).name=='main.c.o')['path']
    if command.count(original_main)!=1:raise ValueError('Wrong native main layout')
    command[command.index(original_main)]=str(main_obj)
    stale=[i for i,x in enumerate(command) if Path(x).name=='zero_bootstrap_probe.o']
    if len(stale)!=1:raise ValueError('Wrong old bootstrap layout')
    command[stale[0]]=objects[0]['path']
    command[1:1]=[objects[1]['path'],*[r['path'] for r in runner['objects'] if Path(r['path']).name in ('gl-runner.o','gl-format.o')]]
    elf=out/'gpu-java-session.elf';command[command.index('-o')+1]=str(elf)
    for arg in command:
        if Path(arg).is_file():bind(arg)
    run(command,'strict-java-gpu-session-link');bind(elf)
    for row in inputs.values():
        if binding(row['path'])!=row:raise ValueError('Java GPU session input changed')
    report={'schema':1,'status':'strict_linked_native_java_gpu_session','appVersion':'1.10','probe':'native-java-gpu-v110','buildId':build_id,
        'outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,'executable':binding(elf),'identityHeader':binding(identity),
        'mainObject':binding(main_obj),'sessionObjects':objects,'bootstrapSource':binding(bootstrap),
        'jvmRuntimeBuild':binding(ROOT/'artifacts/openjdk-zero-opengl-candidate.json'),'javaRunnerBuild':binding(ROOT/'artifacts/lwjgl-opengl-runner-build-1.34.json'),
        'gpuBaseline':binding(ROOT/'artifacts/gpu-egl-link-1.09.json'),'driverArchive':gpu['driverArchive'],'eglArchives':gpu['eglArchives'],
        'eglArchiveSetSha256':gpu['eglArchiveSetSha256'],'nativeEntrypointRetention':gpu['nativeEntrypointRetention'],
        'runtimeImage':runner['runtimeImage'],'coreJar':runner['coreJar'],'glJar':runner['glJar'],'probeJar':runner['probeJar'],
        'staticBindings':4050,'preservedJvmArchive':old_java['hotspotArchive'],'softwareGlBridgeRemoved':True,'softwareMesaArchivesRemoved':True,
        'nativeWorkerStackBytes':8388608,'javaThreadStackBytes':8388608,'workerDeadlineSeconds':120,'jvmOwnsSignalSetup':True,
        'consoleTested':False,'javaGpuIntegrationVerified':False,'videoOutPresented':False,'nativePlay':False,
        'scope':'Actual native GPU/EGL plus preserved embedded JVM and genuine LWJGL Java GL session; built/linked only, no package or console execution yet.'}
    target=ROOT/'artifacts/gpu-java-session-build-1.10.json';target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps({'status':report['status'],'report':str(target)}))


if __name__=='__main__':main()
