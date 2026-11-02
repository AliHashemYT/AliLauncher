"""Run GLFW 3.4 real null/OSMesa lifecycle on PC with its native Win32 timer/TLS."""
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def main():
    out=Path('D:/PS4-Java-Builds/glfw34-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ);env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH'];env['GALLIUM_DRIVER']='softpipe';env['LIBGL_ALWAYS_SOFTWARE']='true'
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('GLFW 3.4 reference failed: '+str(log))
        return p.stdout
    bind(__file__);native_path=ROOT/'artifacts/glfw34-native-build.json';bind(native_path);native=json.loads(native_path.read_text())
    for row in native['inputs']:bind(row['path'],row['sha256'])
    private=Path(native['outputDirectory'])/'source';flags=['-std=gnu11','-O2','-I',private/'src','-I',ROOT/'native/lwjgl/glfw','-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include']
    sources=[Path(row['command'][row['command'].index('-c')+1]) for row in native['commands'] if row['command'][0].endswith('clang.exe') and '-c' in row['command']]
    sources=[src for src in sources if src.name not in ('orbis_time.c','posix_thread.c')]
    for name in ('win32_time.c','win32_thread.c'):
        original=ROOT/'.deps/glfw-3.4/src'/name;bind(original);local=out/name;local.write_bytes(original.read_bytes());bind(local);sources.append(local)
    objects=[]
    for src in sources:
        bind(src);obj=out/(src.stem+'.o');run([b.LLVM/'clang.exe',*flags,'-c',src,'-o',obj],'compile-'+src.stem);objects.append(obj);bind(obj)
    definition=out/'osmesa.def';definition.write_text('LIBRARY osmesa.dll\nEXPORTS\nOSMesaCreateContextExt\nOSMesaCreateContextAttribs\nOSMesaDestroyContext\nOSMesaMakeCurrent\nOSMesaGetColorBuffer\nOSMesaGetDepthBuffer\nOSMesaGetProcAddress\n');bind(definition)
    library=out/'libosmesa.dll.a';run([b.LLVM/'llvm-dlltool.exe','-m','i386:x86-64','-d',definition,'-l',library],'mesa-import');bind(library);bind(ROOT/'.deps/mesa-25.0.7/x64/osmesa.dll')
    old=ROOT/'native/lwjgl/glfw/foundation_probe.c';bind(old);text=old.read_text()
    text=text.replace('major==3&&minor==3&&revision==6','major==3&&minor==4&&revision==0').replace('version=3.3.6','version=3.4.0')
    text=text.replace('    glfwSetErrorCallback(error_callback);','    glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);\n    glfwSetErrorCallback(error_callback);')
    probe=out/'foundation_probe34.c';probe.write_text(text);bind(probe);exe=out/'probe.exe'
    run([b.LLVM/'clang.exe','-O2','-I',private/'include','-I',ROOT/'native/lwjgl/glfw','-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include',probe,*objects,library,'-static','-o',exe],'link-probe');bind(exe)
    output=run([exe],'execute-real-glfw');match=re.search(r'GLFW_FOUNDATION_PASS checks=(\d+) errors=1 version=3.4.0',output)
    if not match:raise ValueError('Missing actual GLFW 3.4 reference result')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'passed_desktop_glfw34_foundation','nativeBuild':b.binding(native_path),'outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,'checks':int(match[1]),
        'actualGlfwAndMesaExecuted':True,'contextRenderResizeAndCleanupVerified':True,'nativeErrorCallbackExecuted':True,'requiredJavaAbiSymbolsPresent':True,
        'consoleTested':False,'javaGlfwVerified':False,'videoOutPresented':False,'controllerEventsImplemented':False,'completeGlfwBackend':False,'nativePlay':False,
        'scope':'Genuine GLFW 3.4 OSMesa/null context lifecycle, Win32 timer/TLS and static module adapter. No Java callback, Orbis execution or PS4 presentation/input claim.'}
    data=json.dumps(result,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/glfw34-foundation-desktop-reference.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'checks':result['checks'],'report':str(target)}))
if __name__=='__main__':main()
