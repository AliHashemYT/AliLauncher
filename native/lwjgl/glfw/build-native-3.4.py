"""Build the upstream ABI required by the actual 3.3.1 Java GLFW bindings."""
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
PIN='7b6aead9fb88b3623e3b3725ebb42670cbe4c579'; SOURCE=ROOT/'.deps/glfw-3.4'
SOURCES=['context','init','input','monitor','platform','vulkan','window','egl_context','osmesa_context','null_init','null_monitor','null_window','null_joystick','posix_thread']
def main():
    out=Path('D:/PS4-Java-Builds/glfw34-orbis')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def run(command,name):
        cmd=list(map(str,command));cmd[0]=str(Path(cmd[0]).resolve()) if Path(cmd[0]).is_file() else shutil.which(cmd[0]);bind(cmd[0]);env=dict(os.environ)
        for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
        p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('GLFW ABI build failed: '+str(log))
        return p.stdout
    bind(__file__)
    if run(['git','-c','safe.directory='+str(SOURCE),'-C',SOURCE,'rev-parse','HEAD'],'source-head').strip()!=PIN:raise ValueError('Wrong GLFW revision')
    private=out/'source'
    for relative in run(['git','-c','safe.directory='+str(SOURCE),'-C',SOURCE,'ls-tree','-r','--name-only',PIN],'source-tree').splitlines():
        if relative.startswith(('src/','include/')) or relative=='LICENSE.md':
            source=SOURCE/relative;raw=subprocess.run(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'show',PIN+':'+relative],check=True,capture_output=True).stdout
            if source.read_bytes().replace(b'\r\n',b'\n')!=raw.replace(b'\r\n',b'\n'):raise ValueError('Changed upstream source '+relative)
            bind(source);target=private/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    flags=['--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-D__ORBIS__=1','-D_GNU_SOURCE=1',
        '-isysroot',b.SDK,'-isystem',b.SDK/'include','-I',private/'src','-I',ROOT/'native/lwjgl/glfw','-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include']
    objects=[]
    sources=[*[private/'src'/(name+'.c') for name in SOURCES],ROOT/'native/lwjgl/glfw/module_loader.c',ROOT/'native/lwjgl/glfw/v34/static_module.c',ROOT/'native/lwjgl/glfw/v34/orbis_time.c']
    for source in sources:
        bind(source);obj=out/(source.stem+'.o');dep=out/(source.stem+'.d');run([b.LLVM/'clang.exe',*flags,'-MD','-MF',dep,'-c',source,'-o',obj],'compile-'+source.stem)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        objects.append(bind(obj))
    archive=out/'libglfw34_orbis_osmesa.a';run([b.LLVM/'llvm-ar.exe','rcs',archive,*[row['path'] for row in objects]],'archive')
    symbols=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',archive],'exports');exports=sorted(set(re.findall(r'\bT\s+(glfw\w+)\s*$',symbols,re.M)))
    matches=list((ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/org.lwjgl/lwjgl-glfw/3.3.1').glob('*/*3.3.1.jar'))
    if len(matches)!=1:raise ValueError('Missing official GLFW Java JAR')
    jar=matches[0]
    if hashlib.sha1(jar.read_bytes()).hexdigest()!=jar.parent.name:raise ValueError('Official JAR identity mismatch')
    bind(jar);text=run([b.JDK/'bin/javap.exe','-c','-classpath',jar,'org.lwjgl.glfw.GLFW$Functions'],'inspect-actual-java-abi')
    required=sorted(set(re.findall(r'// String (glfw\w+)',text)));missing=sorted(set(required)-set(exports))
    if len(required)<100 or missing:raise ValueError('Actual Java function table ABI incomplete '+str(missing))
    old_path=ROOT/'artifacts/glfw-native-foundation-build.json';bind(old_path);old=json.loads(old_path.read_text());old_missing=sorted(set(required)-set(old['exports']))
    if not old_missing:raise ValueError('Expected 3.3.6 ABI gap was not reproduced')
    candidate=ROOT/'artifacts/diagnostic-1.34-candidate.json';bind(candidate);package=json.loads(candidate.read_text());record=Path(package['directory'])/'build-commands.jsonl';bind(record)
    previous=next(row for row in reversed([json.loads(line) for line in record.read_text(encoding='utf-8-sig').splitlines()]) if row['program'].endswith('ld.lld.exe'))
    command=[previous['program'],*previous['arguments']];linked=out/'glfw34-full-layout-link.elf';command[command.index('-o')+1]=str(linked)
    point=command.index(str(ROOT/'build/mesa-ps4/probe.cpp.o'));command[point:point]=['--whole-archive',str(archive),'--no-whole-archive']
    for value in command:
        if Path(value).is_file():bind(value)
    run(command,'strict-package-layout-link');bind(linked);bind(archive)
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'compiled_and_strict_linked_glfw_java_abi','sourceVersion':'3.4','sourceCommit':PIN,'outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'archive':b.binding(archive),'strictLink':b.binding(linked),'sourceFiles':len(objects),'exports':exports,'exportCount':len(exports),'javaJar':b.binding(jar),
        'actualJavaFunctionNames':required,'requiredJavaFunctions':len(required),'missingJavaFunctions':missing,'old336MissingJavaFunctions':old_missing,
        'upstreamPortableSourcesUnchanged':True,'staticOSMesaModuleOnly':True,'videoOutPresented':False,'controllerEventsImplemented':False,
        'javaGlfwVerified':False,'completeGlfwBackend':False,'consoleTested':False,'nativePlay':False,
        'scope':'Upstream GLFW 3.4 portable/null/OSMesa source with real static OSMesa and Orbis clock adapters. Complete required LWJGL 3.3.1 symbol ABI and strict Orbis ELF link; no Java invocation or console/device claim.'}
    data=json.dumps(result,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/glfw34-native-build.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'exports':len(exports),'requiredFunctions':len(required),'oldMissing':old_missing,'report':str(target)}))
if __name__=='__main__':main()
