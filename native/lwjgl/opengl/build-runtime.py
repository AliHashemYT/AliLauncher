"""Add genuine GL JNI and the OSMesa bridge to a private verified-VM derivative."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[3]
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
b=module('b',ROOT/'native/libnio/build.py')
a=module('a',ROOT/'native/libnio/build-runtime-candidate.py')

def main():
    out=Path('D:/PS4-Java-Builds/zero-opengl-candidate')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('GL runtime build failed: '+str(log))
        return p.stdout
    bind(__file__)
    prior=read(ROOT/'artifacts/openjdk-zero-lwjgl-candidate-1.33.json')
    native=read(ROOT/'artifacts/lwjgl-opengl-native-build.json');java=read(ROOT/'artifacts/lwjgl-opengl-java-build.json')
    for report in (prior,native,java):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    bridge=ROOT/'native/lwjgl/opengl/osmesa_bridge.c'; bind(bridge)
    command=list(next(row['command'] for row in native['commands'] if '-c' in row['command']))
    command[command.index('-c')+1]=str(bridge);obj=out/'osmesa_bridge.o';command[command.index('-o')+1]=str(obj)
    command[command.index('-MF')+1]=str(out/'osmesa_bridge.d')
    command[1:1]=['-I',str(ROOT/'.deps/mesa-source/mesa-25.0.7/include')]
    run(command,'compile-bridge');bind(obj)
    for token in re.split(r'(?<!\\)\s+',(out/'osmesa_bridge.d').read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
        path=Path(token.replace('\\ ',' '))
        if path.is_file():bind(path)
    symbols=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',obj],'bridge-exports')
    bridge_exports=sorted(set(re.findall(r'\bT\s+(Java_org_lwjgl_opengl_\S+|JNI_OnLoad_lwjgl_opengl)\s*$',symbols,re.M)))
    if len(bridge_exports)!=6:raise ValueError('Unexpected bridge exports')
    text=Path(prior['registrySource']['path']).read_text();anchor=' && strcmp(name, "JNI_OnUnload_lwjgl")'
    if text.count(anchor)!=1:raise ValueError('Registry whitelist changed')
    registry=out/'zero-builtin-registry.cpp';registry.write_text(text.replace(anchor,anchor+' && strcmp(name, "JNI_OnLoad_lwjgl_opengl")'))
    registry_obj=out/'zero-builtin-registry.o'
    command=list(next(row['command'] for row in prior['commands'] if Path(row['log']).stem=='compile-registry'))
    command[command.index('-c')+1]=str(registry);command[command.index('-o')+1]=str(registry_obj);run(command,'compile-registry')
    prefix,rest=Path(prior['tableSource']['path']).read_text().split('static const Ps4jvmBuiltinSymbol table[] = {\n',1)
    rows,suffix=rest.split('};\n',1);names=dict(re.findall(r'\{"([^"\n]+)", ([^\n]+)\},',rows))
    additions=sorted(native['exports']+bridge_exports)
    if len(names)!=1818 or set(names)&set(additions) or len(names)+len(additions)>4096:raise ValueError('Unexpected registry size/collision')
    for i,name in enumerate(additions):
        alias='gl_builtin_symbol_'+str(i)
        if name.startswith('Java_'):prefix+='extern "C" void '+alias+'(void) __asm__("'+name+'");\n'
        else:
            alias=name;prefix+='extern "C" JNIEXPORT jint JNICALL '+name+'(JavaVM*,void*);\n'
        names[name]='reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')'
    table=out/'zero-builtin-table.cpp';table_obj=out/'zero-builtin-table.o'
    table.write_text(prefix+'static const Ps4jvmBuiltinSymbol table[] = {\n'+''.join('  {"'+name+'", '+names[name]+'},\n' for name in sorted(names))+'};\n'+suffix)
    command=list(next(row['command'] for row in prior['commands'] if Path(row['log']).stem=='compile-table'))
    command[command.index('-c')+1]=str(table);command[command.index('-o')+1]=str(table_obj);run(command,'compile-table')
    archive=out/'libhotspot-zero-opengl.a';shutil.copyfile(prior['hotspotArchive']['path'],archive)
    before=a.ar_members(archive);run([b.LLVM/'llvm-ar.exe','r',archive,registry_obj],'replace-private-registry');after=a.ar_members(archive)
    if set(before)!=set(after) or any(before[k]!=after[k] for k in before if k!='zero-builtin-registry.o'):raise ValueError('Unrelated VM member changed')
    # Use the successful physical-console package's full Mesa/TLS link layout.
    package=read(ROOT/'artifacts/diagnostic-1.33-candidate.json')
    recorder=Path(package['directory'])/'build-commands.jsonl';bind(recorder)
    links=[json.loads(line) for line in recorder.read_text(encoding='utf-8-sig').splitlines()]
    prior_link=next(row for row in reversed(links) if row['program'].endswith('ld.lld.exe'))
    command=[prior_link['program'],*prior_link['arguments']];linked=out/'diagnostic-opengl-link.elf'
    for old,new in ((prior['hotspotArchive']['path'],archive),(prior['tableObject']['path'],table_obj)):
        if command.count(old)!=1:raise ValueError('Missing original package link input')
        command[command.index(old)]=str(new)
    command[command.index('-o')+1]=str(linked)
    # Objects and GL archive precede Mesa's library so context symbols resolve.
    point=command.index(str(ROOT/'build/mesa-ps4/probe.cpp.o'))
    command[point:point]=[str(obj),native['archive']['path']]
    for value in command:
        if Path(value).is_file():bind(value)
    run(command,'strict-package-layout-link')
    actual=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',linked],'linked-exports')
    defined={line.split()[-1] for line in actual.splitlines() if len(line.split())>=3}
    if not set(names)<=defined:raise ValueError('Bound JNI exports missing from strict ELF link')
    for path in (registry,registry_obj,table,table_obj,archive,linked):bind(path)
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'compiled_and_strict_linked_opengl_runtime','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'registrySource':b.binding(registry),'registryObject':b.binding(registry_obj),'tableSource':b.binding(table),'tableObject':b.binding(table_obj),
        'hotspotArchive':b.binding(archive),'bridgeObject':b.binding(obj),'nativeOpenGLArchive':native['archive'],
        'strictPackageLayoutLink':b.binding(linked),'baselineRuntime':b.binding(ROOT/'artifacts/openjdk-zero-lwjgl-candidate-1.33.json'),
        'staticBindings':len(names),'baselineBindingsPreserved':1818,'addedBindings':additions,
        'preservedVmMembers':len(before)-1,'preservedVmMemberHashes':{k:v for k,v in before.items() if k!='zero-builtin-registry.o'},
        'runtimeImage':prior['runtimeImage'],'coreJar':java['coreJar'],'openGLJar':java['upstreamOpenGLJar'],'probeJar':java['probeJar'],
        'consoleTested':False,'javaOpenGLVerified':False,'nativePlay':False,
        'scope':'Orbis-target JNI archive, real OSMesa adapter, 4050-entry private static registry and strict full Mesa/TLS link. Not a packaged or console-executed Java OpenGL probe.'}
    data=json.dumps(result,indent=2)+'\n';(out/'build-report.json').write_text(data)
    target=ROOT/'artifacts/openjdk-zero-opengl-candidate.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'bindings':len(names),'report':str(target)}))

if __name__=='__main__':main()
