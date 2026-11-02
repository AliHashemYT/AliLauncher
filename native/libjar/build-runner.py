"""Extend the frozen 1.30 bootstrap with the independent source-built JAR probe."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('nio_builder',ROOT/'native/libnio/build.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def main():
    out=Path('D:/PS4-Java-Builds/libjar-runner')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True);inputs={};commands=[]
    def bind(path,sha=None):
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        command=list(map(str,command));p=subprocess.run(command,capture_output=True,text=True,timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'command':command,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('Runner build failed: '+str(log))
        return p.stdout
    bind(__file__)
    prior_path=ROOT/'artifacts/libnio-metadata-runner-build.json';prior=read(prior_path)
    console=read(ROOT/'artifacts/console-launch-1.30-success.json')
    if console['runnerBuild']!=b.binding(prior_path) or not console['actualJavaNioMetadataExecuted'] or not console['cleanExitUserConfirmed']:
        raise ValueError('1.30 same-VM extension lacks console evidence')
    for row in prior['inputs']:bind(row['path'],row['sha256'])
    archive_path=ROOT/'artifacts/openjdk-runtime-archive-probe.json';archive=read(archive_path)
    reference_path=ROOT/'artifacts/openjdk-runtime-archive-reference.json';reference=read(reference_path)
    if archive['sourceCommit']!=b.PIN or len(reference['cases'])!=13 or not reference['actualSystemClasspathDependencyLoadedOnDesktop']:
        raise ValueError('Unexpected archive probe reference')
    for row in archive['sources']:bind(row['path'],row['sha256'])
    for key in ('probeClass','dependencyClass','fixtureJar'):bind(archive[key]['path'],archive[key]['sha256'])
    source=ROOT/'native/libjar/archive_runner.cpp';header=ROOT/'native/libjar/archive_runner.h';bind(source);bind(header)
    raw=Path(archive['probeClass']['path']).read_bytes()
    class_header=out/'archive_bytecode.h'
    class_header.write_text('#pragma once\nstatic const unsigned char ps4jar_bytecode[]={\n'+','.join('0x%02x'%v for v in raw)+
        '\n};\nstatic const char ps4jar_bytecode_sha256[]="'+archive['probeClass']['sha256']+'";\n'+
        'static const unsigned long long ps4jar_fixture_bytes='+str(archive['fixtureJar']['bytes'])+'ULL;\n'+
        'static const char ps4jar_fixture_sha256[]="'+archive['fixtureJar']['sha256']+'";\n')
    bind(class_header)
    for key in ('zero_probe_inputs.h','nio_metadata_bytecode.h'):
        previous=Path(prior['outputDirectory'])/key;bind(previous)
        (out/key).write_bytes(previous.read_bytes());bind(out/key)
    original=Path(prior['generatedBootstrap']['path']).read_text();bind(prior['generatedBootstrap']['path'],prior['generatedBootstrap']['sha256'])
    def replace_once(old,new):
        nonlocal original
        if original.count(old)!=1:raise ValueError('Unexpected bootstrap anchor: '+old)
        original=original.replace(old,new)
    replace_once('{const_cast<char*>("-Djava.class.path="),nullptr},',
        '{const_cast<char*>("-Djava.class.path=/app0/runtime/ps4-java-archive-probe.jar"),nullptr},')
    hook='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");'
    extension='''    if(!r->code) {
        int jar_code=ps4jvm_archive_java(env,ps4jar_bytecode,sizeof(ps4jar_bytecode),ps4jar_bytecode_sha256,
            "/app0/runtime/ps4-java-archive-probe.jar",ps4jar_fixture_bytes,ps4jar_fixture_sha256,
            &ps4jvm_archive_java_report,stage);
        if(jar_code)r->code=jar_code;
    }
'''
    replace_once(hook,extension+hook)
    anchor='    r->configuration_code=semaphore_preflight();'
    preflight='''    mark("JAR fixture preflight");
    uint64_t archive_bytes=0;char archive_sha[65]={};
    int archive_code=check_file("/app0/runtime/ps4-java-archive-probe.jar",ps4jar_fixture_bytes,
        ps4jar_fixture_sha256,&archive_bytes,archive_sha);
    if(archive_code)return r->code=archive_code;
'''
    replace_once(anchor,preflight+anchor)
    variant=out/'zero_bootstrap_archive.cpp'
    variant.write_text('#include "archive_runner.h"\n#include "archive_bytecode.h"\nPs4ArchiveJavaReport ps4jvm_archive_java_report={};\n'+original);bind(variant)
    flags=prior['commands'][0]['command'][1:prior['commands'][0]['command'].index('-MD')]
    # Retain the tested NIO includes while adding this extension's generated inputs.
    flags+=['-I',str(ROOT/'native/libjar'),'-I',str(out)]
    objects=[]
    for src,name in ((source,'archive-runner'),(variant,'zero-bootstrap-archive')):
        obj=out/(name+'.o');dep=out/(name+'.d')
        run([b.LLVM/'clang++.exe',*flags,'-MD','-MF',dep,'-c',src,'-o',obj],'compile-'+name)
        deps=dep.read_text().replace('\\\n',' ').split(': ',1)[1]
        for token in re.split(r'(?<!\\)\s+',deps.strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        objects.append(bind(obj))
    nio_object=prior['objects'][0];bind(nio_object['path'],nio_object['sha256'])
    candidate=read(ROOT/'artifacts/openjdk-zero-nio-candidate.json')['candidate'];bind(candidate['path'],candidate['sha256'])
    linked=out/'libzero-archive-runner-link.so'
    command=[b.LLVM/'ld.lld.exe','-m','elf_x86_64','-shared','--no-undefined',*[v['path'] for v in objects],
        nio_object['path'],candidate['path'],'-L'+str(b.SDK/'lib'),'-lc','-lkernel',b.SDK/'lib/libclang_rt.builtins-x86_64.a','-o',linked]
    for value in command:
        if Path(value).is_file():bind(value)
    run(command,'strict-link');bind(linked)
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'compiled_and_strict_linked','sourceCommit':b.PIN,'outputDirectory':str(out),
        'inputs':list(inputs.values()),'commands':commands,'source':b.binding(source),'header':b.binding(header),'objects':objects,
        'generatedBootstrap':b.binding(variant),'baselineRunnerBuild':b.binding(prior_path),'nioObject':nio_object,
        'embeddedClass':archive['probeClass'],'embeddedClassHeader':b.binding(class_header),'fixtureJar':archive['fixtureJar'],
        'archiveBuild':b.binding(archive_path),'archiveReference':b.binding(reference_path),'candidate':b.binding(linked),
        'expectedReadResult':8192,'expectedClasspathResult':900,'sameVmExtension':True,'destroyRunsAfterFailure':True,
        'dependencyOnlyInsideJar':True,'consoleTested':False,'javaJarClasspathVerified':False,'nativePlay':False}
    target=ROOT/'artifacts/libjar-runner-build.json';target.write_text(json.dumps(report,indent=2)+'\n')
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'report':str(target)}))
if __name__=='__main__':main()
