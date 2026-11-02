"""Preserve the working NIO VM; add actual LWJGL core JNI and its typed hook."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[2]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
b=module('nio_build',ROOT/'native/libnio/build.py')
a=module('nio_candidate',ROOT/'native/libnio/build-runtime-candidate.py')
def main():
    out=Path('D:/PS4-Java-Builds/zero-lwjgl-candidate')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name,cwd=None):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'name':name,'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('Build failed: '+str(log))
        return p.stdout
    bind(__file__)
    baseline=read(ROOT/'artifacts/openjdk-zero-nio-candidate.json');zero=read(ROOT/'artifacts/openjdk-zero-runtime-build.json')
    native=read(ROOT/'artifacts/lwjgl-native-build.json');image=read(ROOT/'artifacts/openjdk-unsupported-image.json')
    for report in (baseline,zero,native,image):
        for row in report.get('inputs',[]):bind(row['path'],row['sha256'])
    for row in native['localInputs']:bind(ROOT/row['path'],row['sha256'])
    for key in ('registrySource','registryObject','tableSource','tableObject','hotspotArchive'):bind(**{'path':baseline[key]['path'],'sha':baseline[key]['sha256']})
    # Rename only upstream common_tools initialization hooks in a private archive.
    core={'path':native['archive'],'sha256':native['archiveSha256']}
    core_path=Path(core['path']);bind(core_path,core['sha256'])
    private_core=out/'liblwjgl_orbis_core_builtin.a'
    objects=out/'native-objects';objects.mkdir()
    run([b.LLVM/'llvm-ar.exe','x',core_path,'common_tools.o'],'extract-common-tools',objects)
    renamed=out/'common_tools.o'
    run([b.LLVM/'llvm-objcopy.exe','--redefine-sym','JNI_OnLoad=ps4jvm_lwjgl_core_onload','--redefine-sym','JNI_OnUnload=ps4jvm_lwjgl_core_onunload',objects/'common_tools.o',renamed],'rename-core-hooks')
    shutil.copyfile(core_path,private_core)
    run([b.LLVM/'llvm-ar.exe','r',private_core,renamed],'replace-private-core-hooks')
    old_members=a.ar_members(core_path);new_members=a.ar_members(private_core)
    changed=[key for key in old_members if old_members[key]!=new_members.get(key)]
    if set(old_members)!=set(new_members) or len(changed)!=1 or 'common_tools' not in changed[0]:raise ValueError('Unexpected native archive changes')
    symbols=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',private_core],'audit-core-symbols')
    exported={line.split()[-1] for line in symbols.splitlines() if len(line.split())>=3}
    additions=sorted(name for name in exported if name.startswith('Java_'))
    if len(additions)!=1565 or 'JNI_OnLoad' in exported or 'JNI_OnUnload' in exported:raise ValueError('Unexpected actual core exports')
    additions+=['JNI_OnLoad_lwjgl','JNI_OnUnload_lwjgl']
    registry=out/'zero-builtin-registry.cpp';registry_obj=out/'zero-builtin-registry.o'
    text=Path(baseline['registrySource']['path']).read_text();gate=' && strcmp(name, "JNI_OnLoad_nio")'
    if text.count(gate)!=1:raise ValueError('Registry whitelist changed')
    registry.write_text(text.replace(gate,gate+' && strcmp(name, "JNI_OnLoad_lwjgl") && strcmp(name, "JNI_OnUnload_lwjgl")'))
    cmd=list(next(row['command'] for row in baseline['commands'] if Path(row['log']).stem=='compile-registry'))
    cmd[cmd.index('-c')+1]=str(registry);cmd[cmd.index('-o')+1]=str(registry_obj);run(cmd,'compile-registry')
    prefix,rest=Path(baseline['tableSource']['path']).read_text().split('static const Ps4jvmBuiltinSymbol table[] = {\n',1)
    rows,suffix=rest.split('};\n',1);names=dict(re.findall(r'\{"([^"\n]+)", ([^\n]+)\},',rows))
    if len(names)!=251 or set(names)&set(additions):raise ValueError('Baseline table changed or symbol collision')
    for index,name in enumerate(additions):
        alias='lwjgl_builtin_symbol_'+str(index)
        if name.startswith('Java_'):prefix+='extern "C" void '+alias+'(void) __asm__("'+name+'");\n'
        else:
            alias=name;prefix+='extern "C" JNIEXPORT '+('jint' if name.startswith('JNI_OnLoad_') else 'void')+' JNICALL '+name+'(JavaVM*,void*);\n'
        names[name]='reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')'
    table=out/'zero-builtin-table.cpp';table_obj=out/'zero-builtin-table.o'
    table.write_text(prefix+'static const Ps4jvmBuiltinSymbol table[] = {\n'+''.join('  {"'+name+'", '+names[name]+'},\n' for name in sorted(names))+'};\n'+suffix)
    cmd=list(next(row['command'] for row in baseline['commands'] if Path(row['log']).stem=='compile-table'))
    cmd[cmd.index('-c')+1]=str(table);cmd[cmd.index('-o')+1]=str(table_obj);run(cmd,'compile-table')
    archive=out/'libhotspot-zero-lwjgl.a';shutil.copyfile(baseline['hotspotArchive']['path'],archive)
    before=a.ar_members(archive);run([b.LLVM/'llvm-ar.exe','r',archive,registry_obj],'replace-private-registry');after=a.ar_members(archive)
    if set(before)!=set(after) or any(before[k]!=after[k] for k in before if k!='zero-builtin-registry.o'):raise ValueError('Unrelated VM member changed')
    # The VM primitives validate the new source-built two-module image size.
    host_cmd=list(next(row['command'] for row in zero['commands'] if '-c' in row['command'] and Path(row['command'][row['command'].index('-c')+1]).name=='zero-hotspot-primitives.cpp'))
    old_host=Path(host_cmd[host_cmd.index('-c')+1]);bind(old_host);host=out/'zero-hotspot-primitives.cpp';host_obj=out/'zero-hotspot-primitives.o'
    text=old_host.read_text();old='const uint64_t pinned_image_bytes = 22057792ULL;'
    if text.count(old)!=1:raise ValueError('Runtime host image-size gate changed')
    host.write_text(text.replace(old,'const uint64_t pinned_image_bytes = '+str(image['runtimeImage']['bytes'])+'ULL;'))
    host_cmd[host_cmd.index('-c')+1]=str(host);host_cmd[host_cmd.index('-o')+1]=str(host_obj);run(host_cmd,'compile-runtime-host')
    run([b.LLVM/'llvm-ar.exe','r',archive,host_obj],'replace-private-image-size-gate')
    after=a.ar_members(archive)
    replaced={'zero-builtin-registry.o','zero-hotspot-primitives.o'}
    if set(before)!=set(after) or any(before[k]!=after[k] for k in before if k not in replaced):raise ValueError('Unrelated VM archive member changed')
    hook=ROOT/'native/lwjgl/v133/builtin_hook.cpp';header=ROOT/'native/lwjgl/v133/java_runner.h';bind(hook);bind(header)
    hook_obj=out/'lwjgl-builtin-hook.o';cmd=list(host_cmd);cmd[cmd.index('-c')+1]=str(hook);cmd[cmd.index('-o')+1]=str(hook_obj);run(cmd,'compile-hook')
    candidate=out/'libjvm-zero-lwjgl-candidate.so';link=list(next(row['command'] for row in baseline['commands'] if Path(row['log']).stem=='strict-link'))
    for old,new in ((baseline['hotspotArchive']['path'],archive),(baseline['tableObject']['path'],table_obj),(baseline['candidate']['path'],candidate)):
        if old not in link:raise ValueError('Missing link input: '+old)
        link[link.index(old)]=str(new)
    bind(native['libffiArchive']['path'],native['libffiArchive']['sha256'])
    link[link.index('-o'):link.index('-o')]=[str(hook_obj),str(private_core),native['libffiArchive']['path']]
    run(link,'strict-link')
    symbols=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',candidate],'audit-candidate-symbols')
    actual={line.split()[-1] for line in symbols.splitlines() if len(line.split())>=3}
    if not set(names)<=actual:raise ValueError('Linked JNI exports missing')
    for path in (registry,registry_obj,table,table_obj,archive,host,host_obj,hook_obj,private_core,candidate):bind(path)
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'compiled_and_strict_linked','directory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'sourceCommit':b.PIN,'registrySource':b.binding(registry),'registryObject':b.binding(registry_obj),'tableSource':b.binding(table),'tableObject':b.binding(table_obj),
        'hotspotArchive':b.binding(archive),'imageGateSource':b.binding(host),'imageGateObject':b.binding(host_obj),'runtimeHost':zero['runtimeHost'],'hookObject':b.binding(hook_obj),
        'nativeCoreArchive':b.binding(private_core),'candidate':b.binding(candidate),'runtimeImage':image['runtimeImage'],
        'staticBindings':len(names),'baselineBindingsPreserved':251,'addedBindings':sorted(additions),'preservedVmMembers':len(before)-len(replaced),
        'preservedVmMemberHashes':{k:v for k,v in before.items() if k not in replaced},'replacedVmMembers':sorted(replaced),'renamedCoreMembers':changed,
        'consoleTested':False,'javaLwjglCoreVerified':False,'completeLwjglRuntime':False,'nativePlay':False}
    path=ROOT/'artifacts/openjdk-zero-lwjgl-candidate-1.33.json';path.write_text(json.dumps(report,indent=2)+'\n');(out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'bindings':len(names),'preservedVmMembers':report['preservedVmMembers'],'report':str(path)}))
if __name__=='__main__':main()
