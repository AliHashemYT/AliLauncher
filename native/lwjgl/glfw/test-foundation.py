"""Run the genuine GLFW/Mesa foundation on PC, without claiming PS4 devices."""
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def main():
    out=Path('D:/PS4-Java-Builds/glfw-foundation-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ);env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH'];env['GALLIUM_DRIVER']='softpipe';env['LIBGL_ALWAYS_SOFTWARE']='true'
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('GLFW reference failed: '+str(log))
        return p.stdout
    bind(__file__);path=ROOT/'artifacts/glfw-native-foundation-build.json';bind(path);native=json.loads(path.read_text())
    for row in native['inputs']:bind(row['path'],row['sha256'])
    private=Path(native['outputDirectory'])/'source';flags=['-std=gnu11','-O2','-D_GLFW_OSMESA=1','-I',private/'src','-I',ROOT/'native/lwjgl/glfw','-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include','-pthread']
    sources=[Path(row['command'][row['command'].index('-c')+1]) for row in native['commands'] if row['command'][0].endswith('clang.exe') and '-c' in row['command']]
    clock_source=ROOT/'.deps/glfw-3.3.6/src/posix_time.c';bind(clock_source)
    # Resolve internal.h from the recorded private derivative, not the upstream
    # Windows-incompatible dlfcn header beside the original clock source.
    private_clock=out/'posix_time.c';private_clock.write_bytes(clock_source.read_bytes());bind(private_clock)
    sources=[private_clock if src.name=='orbis_time.c' else src for src in sources]
    objects=[]
    for source in sources:
        bind(source);obj=out/(source.stem+'.o');run([b.LLVM/'clang.exe',*flags,'-c',source,'-o',obj],'compile-'+source.stem);objects.append(obj);bind(obj)
    definition=out/'osmesa.def';definition.write_text('LIBRARY osmesa.dll\nEXPORTS\nOSMesaCreateContextExt\nOSMesaCreateContextAttribs\nOSMesaDestroyContext\nOSMesaMakeCurrent\nOSMesaGetColorBuffer\nOSMesaGetDepthBuffer\nOSMesaGetProcAddress\n');bind(definition)
    library=out/'libosmesa.dll.a';run([b.LLVM/'llvm-dlltool.exe','-m','i386:x86-64','-d',definition,'-l',library],'mesa-import');bind(library);bind(ROOT/'.deps/mesa-25.0.7/x64/osmesa.dll')
    probe=ROOT/'native/lwjgl/glfw/foundation_probe.c';bind(probe);exe=out/'probe.exe'
    run([b.LLVM/'clang.exe','-O2','-I',private/'include','-I',ROOT/'native/lwjgl/glfw','-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include',probe,*objects,library,'-pthread','-static','-o',exe],'link-probe');bind(exe)
    output=run([exe],'execute-real-glfw');import re
    match=re.search(r'GLFW_FOUNDATION_PASS checks=(\d+) errors=1 version=3.3.6',output)
    if not match:raise ValueError('Missing actual GLFW reference result')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'passed_desktop_glfw_foundation','nativeBuild':b.binding(path),'inputs':list(inputs.values()),'commands':commands,'checks':int(match[1]),
        'actualGlfwAndMesaExecuted':True,'contextRenderResizeAndCleanupVerified':True,'nativeErrorCallbackExecuted':True,
        'consoleTested':False,'javaGlfwVerified':False,'videoOutPresented':False,'controllerEventsImplemented':False,'completeGlfwBackend':False,'nativePlay':False,
        'scope':'Real desktop GLFW OSMesa/null backend and static-module adapter, rendered/read-back pixels and native C error callback. Java callback, Orbis execution and PS4 device integration remain separate.'}
    data=json.dumps(result,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/glfw-foundation-desktop-reference.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'checks':result['checks'],'report':str(target)}))
if __name__=='__main__':main()
