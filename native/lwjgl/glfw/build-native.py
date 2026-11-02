"""Build the genuine GLFW 3.3.6 OSMesa foundation; device integration is separate."""
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
PIN='7d5a16ce714f0b5f4efa3262de22e4d948851525'
SOURCE=ROOT/'.deps/glfw-3.3.6'
SOURCES=['context','init','input','monitor','vulkan','window','null_init','null_monitor','null_window','null_joystick','posix_thread','osmesa_context']

def main():
    out=Path('D:/PS4-Java-Builds/glfw-orbis')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def run(command,name):
        cmd=list(map(str,command));cmd[0]=str(Path(cmd[0]).resolve()) if Path(cmd[0]).is_file() else shutil.which(cmd[0]);bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('GLFW native build failed: '+str(log))
        return p.stdout
    bind(__file__)
    if run(['git','-c','safe.directory='+str(SOURCE),'-C',SOURCE,'rev-parse','HEAD'],'source-head').strip()!=PIN:raise ValueError('Wrong GLFW revision')
    private=out/'source'
    pinned_files=run(['git','-c','safe.directory='+str(SOURCE),'-C',SOURCE,'ls-tree','-r','--name-only',PIN],'source-tree').splitlines()
    for relative in pinned_files:
        if relative.startswith(('src/','include/')) or relative in ('LICENSE.md','CMakeLists.txt'):
            original=SOURCE/relative
            raw=subprocess.run(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'show',PIN+':'+relative],check=True,capture_output=True).stdout
            if original.read_bytes().replace(b'\r\n',b'\n')!=raw.replace(b'\r\n',b'\n'):raise ValueError('Changed source '+relative)
            bind(original);destination=private/relative;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(raw)
    header=private/'src/null_platform.h';text=header.read_text();start=text.index('#if defined(_GLFW_WIN32)');end=text.index('// Null-specific per-window data',start)
    old=text[start:end]
    new='''// Project Orbis/OSMesa derivative: bind only the real linked OSMesa module.
#include "module_loader.h"
#define _glfw_dlopen(name) ps4java_glfw_load_module(name)
#define _glfw_dlclose(handle) ps4java_glfw_close_module(handle)
#define _glfw_dlsym(handle,name) ps4java_glfw_module_symbol(handle,name)

'''
    text=text[:start]+new+text[end:];text=text.replace('#include <dlfcn.h>','/* No desktop dynamic loader is used by this derivative. */');header.write_text(text)
    init=private/'src/null_init.c';text=init.read_text();old='return _GLFW_VERSION_NUMBER " null OSMesa";'
    if text.count(old)!=1:raise ValueError('Unexpected version string')
    init.write_text(text.replace(old,'return _GLFW_VERSION_NUMBER " Orbis OSMesa foundation";'))
    # Retain the genuine null backend's scope. VideoOut and controller event hooks
    # will be added separately, rather than treating no-op input as a completed port.
    flags=['--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-D__ORBIS__=1','-D_GLFW_OSMESA=1',
        '-D_GNU_SOURCE=1','-isysroot',b.SDK,'-isystem',b.SDK/'include','-I',private/'src','-I',ROOT/'native/lwjgl/glfw','-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include']
    objects=[]
    for src in [*[private/'src'/(name+'.c') for name in SOURCES],ROOT/'native/lwjgl/glfw/module_loader.c',ROOT/'native/lwjgl/glfw/orbis_time.c']:
        bind(src);obj=out/(src.stem+'.o');dep=out/(src.stem+'.d')
        run([b.LLVM/'clang.exe',*flags,'-MD','-MF',dep,'-c',src,'-o',obj],'compile-'+src.stem)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        objects.append(bind(obj))
    archive=out/'libglfw_orbis_osmesa.a';run([b.LLVM/'llvm-ar.exe','rcs',archive,*[row['path'] for row in objects]],'archive')
    symbols=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',archive],'exports')
    exports=sorted(set(re.findall(r'\bT\s+(glfw\w+)\s*$',symbols,re.M)))
    if len(exports)<100:raise ValueError('GLFW ABI incomplete')
    baseline=ROOT/'artifacts/diagnostic-1.34-candidate.json';bind(baseline);package=json.loads(baseline.read_text())
    recorder=Path(package['directory'])/'build-commands.jsonl';bind(recorder)
    commands_recorded=[json.loads(line) for line in recorder.read_text(encoding='utf-8-sig').splitlines()]
    old=next(row for row in reversed(commands_recorded) if row['program'].endswith('ld.lld.exe'))
    command=[old['program'],*old['arguments']];linked=out/'glfw-full-layout-link.elf';command[command.index('-o')+1]=str(linked)
    point=command.index(str(ROOT/'build/mesa-ps4/probe.cpp.o'));command[point:point]=['--whole-archive',str(archive),'--no-whole-archive']
    for value in command:
        if Path(value).is_file():bind(value)
    run(command,'strict-package-layout-link');bind(linked);bind(archive)
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'compiled_and_strict_linked_glfw_foundation','sourceVersion':'3.3.6','sourceCommit':PIN,'outputDirectory':str(out),
        'inputs':list(inputs.values()),'commands':commands,'sourceFiles':len(objects),'archive':b.binding(archive),'strictLink':b.binding(linked),'exports':exports,'exportCount':len(exports),
        'staticOSMesaModuleOnly':True,'nativeTimerAdapter':True,'desktopDynamicLoaderUsed':False,'videoOutPresented':False,'controllerEventsImplemented':False,
        'javaGlfwVerified':False,'completeGlfwBackend':False,'consoleTested':False,'nativePlay':False,
        'scope':'Genuine GLFW OSMesa/null foundation, bounded static module and Orbis monotonic clock. No device presentation/input or Java/console execution claim.'}
    data=json.dumps(result,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/glfw-native-foundation-build.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'exports':len(exports),'report':str(target)}))
if __name__=='__main__':main()
