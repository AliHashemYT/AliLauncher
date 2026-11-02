"""Add the actual system-loaded LWJGL Java probe to the same working VM."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import subprocess
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-java-runner')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('Runner build failed: '+str(log))
    bind(__file__)
    prior=read(ROOT/'artifacts/libjar-runner-build.json');java=read(ROOT/'artifacts/lwjgl-java-port-build.json');candidate=read(ROOT/'artifacts/openjdk-zero-lwjgl-candidate-1.33.json')
    for report in (prior,java,candidate):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    source=ROOT/'native/lwjgl/v133/java_runner.cpp';header=ROOT/'native/lwjgl/v133/java_runner.h';bind(source);bind(header)
    for name in ('zero_probe_inputs.h','nio_metadata_bytecode.h','archive_bytecode.h'):
        old=Path(prior['outputDirectory'])/name;bind(old);text=old.read_text()
        if name=='zero_probe_inputs.h':
            image=read(ROOT/'artifacts/openjdk-zero-runtime-build.json')['runtimeImage'];new=candidate['runtimeImage']
            if text.count(str(image['bytes'])+'ULL')!=1 or text.count(image['sha256'])!=1:raise ValueError('Unexpected old image binding')
            text=text.replace(str(image['bytes'])+'ULL',str(new['bytes'])+'ULL').replace(image['sha256'],new['sha256'])
        (out/name).write_text(text);bind(out/name)
    generated=out/'lwjgl_java_inputs.h';generated.write_text('#pragma once\n#define PS4JAVA_LWJGL_JAR_BYTES '+str(java['jar']['bytes'])+'ULL\n#define PS4JAVA_LWJGL_JAR_SHA256 "'+java['jar']['sha256']+'"\n');bind(generated)
    text=Path(prior['generatedBootstrap']['path']).read_text();bind(prior['generatedBootstrap']['path'],prior['generatedBootstrap']['sha256'])
    def replace(old,new):
        nonlocal text
        if text.count(old)!=1:raise ValueError('Unexpected bootstrap anchor: '+old)
        text=text.replace(old,new)
    replace('"-Djava.class.path=/app0/runtime/ps4-java-archive-probe.jar"','"-Djava.class.path=/app0/runtime/ps4-java-archive-probe.jar:/app0/runtime/lwjgl-orbis-core-3.3.1.jar"')
    replace('    r->configuration_code=semaphore_preflight();','''    mark("LWJGL JAR fixture preflight");
    uint64_t lwjgl_bytes=0;char lwjgl_sha[65]={};
    int lwjgl_code=check_file("/app0/runtime/lwjgl-orbis-core-3.3.1.jar",PS4JAVA_LWJGL_JAR_BYTES,PS4JAVA_LWJGL_JAR_SHA256,&lwjgl_bytes,lwjgl_sha);
    if(lwjgl_code)return r->code=lwjgl_code;
    ps4jvm_lwjgl_set_trace(stage);
    r->configuration_code=semaphore_preflight();''')
    replace('    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");','''    if(!r->code) {
        int lwjgl_code=ps4jvm_lwjgl_java(env,"/app0/runtime/lwjgl-orbis-core-3.3.1.jar",PS4JAVA_LWJGL_JAR_BYTES,
            PS4JAVA_LWJGL_JAR_SHA256,&ps4jvm_lwjgl_java_report,stage);
        if(lwjgl_code)r->code=lwjgl_code;
    }
    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");''')
    option='{const_cast<char*>("-Djava.class.path=/app0/runtime/ps4-java-archive-probe.jar:/app0/runtime/lwjgl-orbis-core-3.3.1.jar"),nullptr},'
    replace(option,option+'\n        {const_cast<char*>("--add-modules=jdk.unsupported"),nullptr},\n        {const_cast<char*>("-Dorg.lwjgl.system.allocator=system"),nullptr},')
    variant=out/'zero_bootstrap_lwjgl.cpp';variant.write_text('#include "java_runner.h"\n#include "lwjgl_java_inputs.h"\nPs4LwjglJavaReport ps4jvm_lwjgl_java_report={};\n'+text);bind(variant)
    flags=prior['commands'][0]['command'][1:prior['commands'][0]['command'].index('-MD')]
    # Generated input headers must resolve to the new image rather than the old runner.
    flags=['-I',str(out),*flags,'-I',str(ROOT/'native/lwjgl/v133'),'-I',str(ROOT/'native/libjar'),'-I',prior['outputDirectory']]
    objects=[]
    for src,name in ((source,'lwjgl-java-runner'),(variant,'zero-bootstrap-lwjgl')):
        obj=out/(name+'.o');dep=out/(name+'.d');run([b.LLVM/'clang++.exe',*flags,'-MD','-MF',dep,'-c',src,'-o',obj],'compile-'+name)
        deps=dep.read_text().replace('\\\n',' ').split(': ',1)[1]
        for token in re.split(r'(?<!\\)\s+',deps.strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        objects.append(bind(obj))
    linked=out/'libzero-lwjgl-runner-link.so'
    cmd=[b.LLVM/'ld.lld.exe','-m','elf_x86_64','-shared','--no-undefined',*[v['path'] for v in objects],prior['objects'][0]['path'],prior['nioObject']['path'],candidate['candidate']['path'],
        '-L'+str(b.SDK/'lib'),'-lc','-lkernel',b.SDK/'lib/libclang_rt.builtins-x86_64.a','-o',linked]
    for value in cmd:
        if Path(value).is_file():bind(value)
    run(cmd,'strict-link');bind(linked)
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'compiled_and_strict_linked','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'source':b.binding(source),'header':b.binding(header),'objects':objects,'generatedBootstrap':b.binding(variant),
        'fixtureJar':java['jar'],'probeClass':java['probeClass'],'javaPortBuild':b.binding(ROOT/'artifacts/lwjgl-java-port-build.json'),
        'runtimeCandidateBuild':b.binding(ROOT/'artifacts/openjdk-zero-lwjgl-candidate-1.33.json'),'baselineRunnerBuild':b.binding(ROOT/'artifacts/libjar-runner-build.json'),
        'runtimeImage':candidate['runtimeImage'],'expectedResult':255,'sameVmExtension':True,'destroyRunsAfterFailure':True,
        'systemClassLoaderUsed':True,'consoleTested':False,'javaLwjglCoreVerified':False,'nativePlay':False}
    target=ROOT/'artifacts/lwjgl-java-runner-build-1.33.json';target.write_text(json.dumps(report,indent=2)+'\n');(out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'report':str(target)}))
if __name__=='__main__':main()
