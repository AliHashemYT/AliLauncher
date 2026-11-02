"""Strictly link the real GLFW GPU foundation into the preserved native/JVM layout."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(path):
    p=Path(path).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha}
def main():
    native_path=ROOT/'artifacts/glfw34-native-build.json';native=json.loads(native_path.read_text())
    baseline_path=ROOT/'artifacts/gpu-java-window-build-1.16.json';baseline=json.loads(baseline_path.read_text())
    reference_path=ROOT/'artifacts/gpu-glfw-v117-reference.json';reference=json.loads(reference_path.read_text())
    assert native['sourceCommit']=='7b6aead9fb88b3623e3b3725ebb42670cbe4c579'
    assert reference['status']=='passed_actual_glfw_native_egl_routing_reference' and reference['checks']>=100
    assert reference['partialCleanupFailure']['status']=='passed_actual_glfw_partial_cleanup_quarantine'
    source=Path(native['outputDirectory'])/'source';llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    mesa=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d/include')
    out=Path('D:/PS4-Java-Builds/gpu-glfw-v117-native')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,expected=None):
        p=Path(path).resolve()
        if str(p) in inputs:r=inputs[str(p)]
        else:r=binding(p);inputs[r['path']]=r
        if expected is not None:assert r['sha256']==expected['sha256'],str(p)
        return r
    for p in (__file__,native_path,baseline_path,reference_path,HERE/'README.md'):bind(p)
    for report in (baseline,reference):
        for row in report['inputs']:bind(row['path'],row)
    env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    def run(args,name):
        args=list(map(str,args));bind(args[0]);execution=args;response=None
        if len(subprocess.list2cmdline(args))>24000:
            response=out/(name+'.rsp');parts=[s.replace('\\','/') for s in args[1:]]
            response.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n')
            assert shlex.split(response.read_text())==parts
            execution=[args[0],'@'+str(response)];bind(response)
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':args,'executionCommand':execution,'responseFile':binding(response) if response else None,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError('Native GLFW GPU build failed: '+str(log))
        if name.startswith('compile'):
            for line in p.stderr.splitlines():
                m=re.fullmatch(r'\.+ (.+)',line)
                if m:bind(m.group(1))
        return p.stdout
    names=['context','init','input','monitor','platform','vulkan','window','egl_context','osmesa_context','null_init','null_monitor','null_window','null_joystick','posix_thread']
    files=[source/'src'/(name+'.c') for name in names]
    for p in files:
        expected=next(r for r in native['inputs'] if r['path']==str((ROOT/'.deps/glfw-3.4/src'/p.name).resolve()))
        bind(expected['path'],expected);assert p.read_text()==Path(expected['path']).read_text()
    files.extend([ROOT/'native/lwjgl/glfw/v34/orbis_time.c',HERE/'platform.c',HERE/'static_egl.c'])
    flags=['--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-D__ORBIS__=1','-D_GNU_SOURCE=1',
           '-DEGL_STATIC_LIBRARY','-isysroot',ROOT/'.deps/openorbis-0.5.4','-isystem',ROOT/'.deps/openorbis-0.5.4/include',
           '-I',source/'src','-I',source/'include','-I',ROOT/'native/lwjgl/glfw','-I',mesa]
    objects=[]
    for i,p in enumerate(files):
        bind(p);obj=out/(str(i)+'-'+p.stem+'.o');run([llvm/'clang.exe',*flags,'-H','-c',p,'-o',obj],'compile-'+str(i)+'-'+p.stem);objects.append(bind(obj))
    archive=out/'libglfw_orbis_gpu.a';run([llvm/'llvm-ar.exe','rcs',archive,*[r['path'] for r in objects]],'archive');bind(archive)
    nm=run([llvm/'llvm-nm.exe','--defined-only','--extern-only',archive],'inspect-real-exports')
    exports=sorted(set(re.findall(r'\bT\s+(glfw\w+)\s*$',nm,re.M)))
    assert set(native['actualJavaFunctionNames'])<=set(exports)
    command=list(next(c['command'] for c in baseline['commands'] if '-pie' in c['command']))
    command[1:1]=['--whole-archive',str(archive),'--no-whole-archive','--wrap=_glfwConnectNull','--wrap=glfwInit','--wrap=glfwTerminate']
    elf=out/'gpu-glfw-v117-layout.elf';command[command.index('-o')+1]=str(elf)
    assert '--no-undefined' in command and '--allow-multiple-definition' not in command
    for value in command:
        if Path(value).is_file():bind(value)
    run(command,'strict-native-gpu-glfw-v117-layout');bind(elf)
    for row in inputs.values():assert binding(row['path'])==row
    report={'schema':1,'status':'compiled_and_strict_linked_native_gpu_glfw_foundation','outputDirectory':str(out),
            'sourceCommit':native['sourceCommit'],'nativeGlfwVersion':'3.4','lwjglJavaVersion':'3.3.1','archive':binding(archive),
            'strictLink':binding(elf),'exports':exports,'requiredJavaFunctions':len(native['actualJavaFunctionNames']),
            'missingJavaFunctions':[],'inputs':list(inputs.values()),'commands':commands,'reference':binding(reference_path),
            'upstreamPortableSourcesUnchanged':True,'staticEglNativeOrbisRouting':True,'softwareContextFallbackAllowed':False,
            'consoleTested':False,'javaGlfwGpuWindowVerified':False,'hardwarePresentationVerified':False,'nativePlay':False,
            'scope':'Actual upstream GLFW and candidate native EGL adapters compiled and strictly linked with the preserved PS4 GPU/JVM layout. The executable still has the frozen1.16 entry point; GLFW execution is PC-reference-only. No package or console/Java GLFW claim.'}
    target=ROOT/'artifacts/gpu-glfw-v117-native-build.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'requiredJavaFunctions':report['requiredJavaFunctions'],'report':str(target)}))
if __name__=='__main__':main()
