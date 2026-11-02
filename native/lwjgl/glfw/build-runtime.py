"""Preserve working graphics VM members and add actual static GLFW JNI."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[3]
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
b=module('b',ROOT/'native/libnio/build.py');a=module('a',ROOT/'native/libnio/build-runtime-candidate.py')
def main():
    out=Path('D:/PS4-Java-Builds/zero-glfw-candidate')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('GLFW runtime build failed '+str(log))
        return p.stdout
    bind(__file__);prior=read(ROOT/'artifacts/openjdk-zero-opengl-candidate.json');provider=read(ROOT/'artifacts/glfw-provider-build.json');native=read(ROOT/'artifacts/glfw34-native-build.json');java=read(ROOT/'artifacts/glfw-java-port-build.json');reference=read(ROOT/'artifacts/glfw-java-desktop-reference.json')
    for report in (prior,provider,native,java,reference):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    additions=sorted(provider['expectedNewBindings']);registry=out/'zero-builtin-registry.cpp';text=Path(prior['registrySource']['path']).read_text();old=' && strcmp(name, "JNI_OnLoad_lwjgl_opengl")'
    if text.count(old)!=1:raise ValueError('Unexpected registry whitelist')
    registry.write_text(text.replace(old,old+' && strcmp(name, "JNI_OnLoad_lwjgl_glfw")'));registry_obj=out/'zero-builtin-registry.o'
    command=list(next(row['command'] for row in prior['commands'] if Path(row['log']).stem=='compile-registry'));command[command.index('-c')+1]=str(registry);command[command.index('-o')+1]=str(registry_obj);run(command,'compile-registry')
    prefix,rest=Path(prior['tableSource']['path']).read_text().split('static const Ps4jvmBuiltinSymbol table[] = {\n',1);rows,suffix=rest.split('};\n',1);names=dict(re.findall(r'\{"([^"\n]+)", ([^\n]+)\},',rows))
    if len(names)!=4050 or set(names)&set(additions):raise ValueError('Unexpected baseline table')
    for i,name in enumerate(additions):
        alias='glfw_builtin_symbol_'+str(i)
        if name.startswith('Java_'):prefix+='extern "C" void '+alias+'(void) __asm__("'+name+'");\n'
        else:alias=name;prefix+='extern "C" JNIEXPORT jint JNICALL '+name+'(JavaVM*,void*);\n'
        names[name]='reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')'
    table=out/'zero-builtin-table.cpp';table_obj=out/'zero-builtin-table.o';table.write_text(prefix+'static const Ps4jvmBuiltinSymbol table[] = {\n'+''.join('  {"'+name+'", '+names[name]+'},\n' for name in sorted(names))+'};\n'+suffix)
    command=list(next(row['command'] for row in prior['commands'] if Path(row['log']).stem=='compile-table'));command[command.index('-c')+1]=str(table);command[command.index('-o')+1]=str(table_obj);run(command,'compile-table')
    archive=out/'libhotspot-zero-glfw.a';shutil.copyfile(prior['hotspotArchive']['path'],archive);before=a.ar_members(archive);run([b.LLVM/'llvm-ar.exe','r',archive,registry_obj],'replace-private-registry');after=a.ar_members(archive)
    if set(before)!=set(after) or any(before[k]!=after[k] for k in before if k!='zero-builtin-registry.o'):raise ValueError('Unrelated VM member changed')
    package=read(ROOT/'artifacts/diagnostic-1.34-candidate.json');record=Path(package['directory'])/'build-commands.jsonl';bind(record)
    old_link=next(row for row in reversed([json.loads(line) for line in record.read_text(encoding='utf-8-sig').splitlines()]) if row['program'].endswith('ld.lld.exe'))
    command=[old_link['program'],*old_link['arguments']];linked=out/'glfw-jvm-full-link.elf';command[command.index('-o')+1]=str(linked)
    for old,new in ((prior['hotspotArchive']['path'],archive),(prior['tableObject']['path'],table_obj)):
        if command.count(old)!=1:raise ValueError('Missing graphics VM link binding')
        command[command.index(old)]=str(new)
    point=command.index(str(ROOT/'build/mesa-ps4/probe.cpp.o'));command[point:point]=[provider['object']['path'],provider['inputObject']['path'],native['archive']['path']]
    for value in command:
        if Path(value).is_file():bind(value)
    run(command,'strict-package-layout-link');symbols=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',linked],'linked-symbols');defined={line.split()[-1] for line in symbols.splitlines() if len(line.split())>=3}
    if not set(names)<=defined:raise ValueError('JNI export missing from actual link')
    for path in (registry,registry_obj,table,table_obj,archive,linked):bind(path)
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'compiled_and_strict_linked_glfw_runtime','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'registrySource':b.binding(registry),'registryObject':b.binding(registry_obj),'tableSource':b.binding(table),'tableObject':b.binding(table_obj),'hotspotArchive':b.binding(archive),'strictLink':b.binding(linked),
        'providerObject':provider['object'],'inputObject':provider['inputObject'],'nativeGlfwArchive':native['archive'],'staticBindings':len(names),'baselineBindingsPreserved':4050,'preservedVmMembers':len(before)-1,
        'preservedVmMemberHashes':{k:v for k,v in before.items() if k!='zero-builtin-registry.o'},'runtimeImage':prior['runtimeImage'],'glfwJar':java['jar'],
        'consoleTested':False,'javaGlfwVerified':False,'nativePlay':False,'scope':'Actual GLFW provider and cursor dispatch JNI in private 4054-entry registry; all working 4050 bindings preserved. Orbis callback execution and physical controller/display remain unverified.'}
    data=json.dumps(result,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/openjdk-zero-glfw-candidate.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'bindings':len(names),'report':str(target)}))
if __name__=='__main__':main()
