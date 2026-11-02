"""Compile the real EGL JNI bridge and strict-link it with the bound GPU stack.

This does not start a JVM, package, upload, or execute firmware.
"""
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent


def binding(path):
    path=Path(path).resolve()
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    inputs={};commands=[]
    def bind(path,expected=None):
        row=binding(path)
        if expected is not None and row!=expected:raise ValueError('Changed JNI bridge input: '+row['path'])
        if row['path'] in inputs and inputs[row['path']]!=row:raise ValueError('Input changed during build')
        inputs[row['path']]=row;return row
    prior_path=ROOT/'artifacts/gpu-egl-link-1.09.json';prior=json.loads(prior_path.read_text());bind(prior_path)
    if prior['status']!='strict_linked_native_egl_core32_probe' or prior['nativeEntrypointRetention']['count']!=602:raise ValueError('Require retained native GPU baseline')
    for row in prior['inputs']:bind(row['path'],row)
    bind(__file__);bind(HERE/'opengl_bridge.c')
    jni=ROOT/'.deps/openjdk17-bsd/src/java.base'
    out=Path('D:/PS4-Java-Builds/gpu-java-bridge')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    obj=out/'gpu_opengl_bridge.o'
    command=list(next(row['command'] for row in prior['commands'] if '-c' in row['command'] and Path(row['command'][row['command'].index('-c')+1]).name=='main.c'))
    command[command.index('-c')+1]=str(HERE/'opengl_bridge.c');command[command.index('-o')+1]=str(obj)
    command[1:1]=['-I',str(jni/'share/native/include'),'-I',str(jni/'unix/native/include')]
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    def run(argv,name):
        argv=list(map(str,argv));bind(argv[0]);env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
        p=subprocess.run(argv,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        path=out/(name+'.log');path.write_text(p.stdout+p.stderr);commands.append({'command':argv,'exitCode':p.returncode,'log':bind(path)})
        if p.returncode:raise ValueError(name+' failed: '+str(path))
        if name=='compile-bridge':
            for line in p.stderr.splitlines():
                match=re.fullmatch(r'\.+ (.+)',line)
                if match:bind(match.group(1))
        return p.stdout
    run(command,'compile-bridge');bind(obj)
    exports=run([llvm/'llvm-nm.exe','--defined-only','--extern-only',obj],'bridge-exports')
    names=sorted(line.split()[-1] for line in exports.splitlines() if line.split() and (line.split()[-1].startswith('Java_') or line.split()[-1]=='JNI_OnLoad_lwjgl_opengl'))
    expected=sorted(['JNI_OnLoad_lwjgl_opengl',*['Java_org_lwjgl_opengl_Ps4JavaGLProbe_'+name for name in ('createContext','destroyContext','getProcAddress','tablePointer','reservedAddress')]])
    if names!=expected:raise ValueError('Changed real GL provider binding surface')
    linked=out/'gpu-opengl-jni-link.elf'
    link=list(next(row['command'] for row in prior['commands'] if '-pie' in row['command'] and '--no-undefined' in row['command']))
    link.insert(1,str(obj));link[link.index('-o')+1]=str(linked);run(link,'strict-native-gpu-jni-link');bind(linked)
    usage=out/'gpu_opengl_bridge.su';text=usage.read_text();bind(usage)
    for line in text.splitlines():
        fields=line.split('\t')
        if len(fields)!=3 or int(fields[1])>8192 or fields[2]!='static':raise ValueError('Unbounded JNI bridge stack')
    for row in inputs.values():
        if binding(row['path'])!=row:raise ValueError('JNI bridge input changed')
    report={'schema':1,'status':'compiled_and_strict_linked_native_gpu_opengl_jni_bridge','outputDirectory':str(out),
        'inputs':list(inputs.values()),'commands':commands,'object':binding(obj),'strictLink':binding(linked),
        'nativeBaselineLink':binding(prior_path),'jniBindings':names,'baselineBridgeBindingSurfacePreserved':True,
        'nativeDriverArchivesChanged':False,'stackUsage':{'file':binding(usage),'text':text},
        'realEglFunctionProvider':True,'softwareFallbackAllowed':False,'embeddedVmLinked':False,
        'consoleTested':False,'javaGpuIntegrationVerified':False,'videoOutPresented':False,'nativePlay':False,
        'scope':'Genuine native EGL adapter for existing LWJGL Java GL probe compiled and linked with retained GPU stack. Full JVM integration, actual JNI execution, display handoff and gameplay are still pending.'}
    target=ROOT/'artifacts/gpu-java-opengl-bridge-build.json';target.write_text(json.dumps(report,indent=2)+'\n')
    (out/'report.json').write_bytes(target.read_bytes());print(json.dumps({'status':report['status'],'report':str(target)}))


if __name__=='__main__':main()
