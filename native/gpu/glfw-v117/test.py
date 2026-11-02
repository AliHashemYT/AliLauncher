"""Run actual pinned GLFW with the native-EGL adapters and supplied PC endpoints."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(path):
    p=Path(path).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':sha}
def main():
    native_path=ROOT/'artifacts/glfw34-native-build.json';native=json.loads(native_path.read_text())
    source=Path(native['outputDirectory'])/'source';llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    mesa=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d/include')
    out=Path('D:/PS4-Java-Builds/gpu-glfw-v117-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path):r=binding(path);inputs[r['path']]=r;return r
    bind(__file__);bind(native_path)
    for name in ('platform.c','static_egl.c','reference.c'):bind(HERE/name)
    sources=['context','init','input','monitor','platform','vulkan','window','egl_context','osmesa_context','null_init','null_monitor','null_window','null_joystick','win32_thread','win32_time']
    files=[source/'src'/(n+'.c') for n in sources]
    for p in files:
        expected=next(x for x in native['inputs'] if x['path']==str((ROOT/'.deps/glfw-3.4/src'/p.name).resolve()))
        assert binding(expected['path'])['sha256']==expected['sha256']
        assert p.read_text()==Path(expected['path']).read_text()
    files.extend([HERE/'platform.c',HERE/'static_egl.c',HERE/'reference.c'])
    env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    flags=['-std=gnu11','-O1','-g','-DEGL_STATIC_LIBRARY','-I',str(source/'src'),'-I',str(source/'include'),'-I',str(mesa)]
    objects=[]
    for i,p in enumerate(files):
        bind(p);obj=out/(str(i)+'-'+p.stem+'.o');cmd=[str(llvm/'clang.exe'),*flags,'-H','-c',str(p),'-o',str(obj)]
        process=subprocess.run(cmd,env=env,capture_output=True,text=True,errors='replace',timeout=120)
        log=out/(str(i)+'-compile.log');log.write_text(process.stdout+process.stderr);commands.append({'command':cmd,'exitCode':process.returncode,'log':bind(log)})
        if process.returncode:raise ValueError('GLFW GPU reference compile failed: '+str(log))
        for line in process.stderr.splitlines():
            m=re.fullmatch(r'\.+ (.+)',line)
            if m:bind(m.group(1))
        objects.append(bind(obj));bind(cmd[0])
    exe=out/'glfw-gpu-reference.exe';cmd=[str(llvm/'clang.exe'),*[x['path'] for x in objects],'-static','-Wl,--wrap=_glfwConnectNull','-Wl,--wrap=glfwInit','-Wl,--wrap=glfwTerminate','-o',str(exe)]
    for name,args in [('link',cmd),('execute',[str(exe)]),('cleanup-failure',[str(exe),'--cleanup-failure']),('normal-destroy-failure',[str(exe),'--normal-destroy-failure'])]:
        p=subprocess.run(args,env=env,capture_output=True,text=True,errors='replace',timeout=60);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':args,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError('GLFW GPU reference failed: '+str(log))
        if name=='execute':result=json.loads(p.stdout)
        if name=='cleanup-failure':failure=json.loads(p.stdout)
        if name=='normal-destroy-failure':normal_failure=json.loads(p.stdout)
    for row in inputs.values():assert binding(row['path'])==row
    report={'schema':1,**result,'partialCleanupFailure':failure,'normalCleanupFailure':normal_failure,'executable':binding(exe),'inputs':list(inputs.values()),'commands':commands,'nativePlay':False,'scope':'Actual pinned upstream GLFW and candidate adapters with supplied EGL/GL endpoints on PC. Native display routing, context ownership, swap forwarding, early creation failure cleanup and normal-destruction quarantine; no actual GPU or console execution.'}
    target=ROOT/'artifacts/gpu-glfw-v117-reference.json'
    if target.exists():
        previous=out/'previous-development-report.json';previous.write_bytes(target.read_bytes());report['previousDevelopmentReport']=binding(previous)
    target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'checks':report['checks'],'report':str(target)}))
if __name__=='__main__':main()
