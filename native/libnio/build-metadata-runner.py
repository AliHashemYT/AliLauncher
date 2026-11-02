"""Compile and strict-link an isolated, same-VM NIO runner and bootstrap variant."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import subprocess

spec=importlib.util.spec_from_file_location('nio_builder',Path(__file__).with_name('build.py'))
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def main():
    out=Path('D:/PS4-Java-Builds/libnio-metadata-runner')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True);inputs={};commands=[]
    def bind(path,sha=None):
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    def run(command,name):
        command=list(map(str,command));p=subprocess.run(command,capture_output=True,text=True,timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'command':command,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('Runner build failed: '+str(log))
        return p.stdout
    bind(__file__)
    candidate_path=b.ROOT/'artifacts/openjdk-zero-nio-candidate.json';candidate=json.loads(candidate_path.read_text());bind(candidate_path)
    registry_path=b.ROOT/'artifacts/openjdk-zero-nio-registry-reference.json';registry=json.loads(registry_path.read_text());bind(registry_path)
    if candidate['staticBindings']!=251 or registry['checks']!=265 or registry['candidateBuildReport']!=b.binding(candidate_path):
        raise ValueError('NIO candidate registry not verified')
    for row in candidate['inputs']:bind(row['path'],row['sha256'])
    bind(candidate['candidate']['path'],candidate['candidate']['sha256'])
    probe_path=b.ROOT/'artifacts/libnio-java-probe-reference.json';probe=json.loads(probe_path.read_text());bind(probe_path)
    if probe['sourceCommit']!=b.PIN or not probe['compileAgainstSourceBuiltApi'] or probe['expectedReturn']!=63:
        raise ValueError('Unexpected metadata bytecode contract')
    bind(probe['source']['path'],probe['source']['sha256']);bytecode=bind(probe['classFile']['path'],probe['classFile']['sha256'])
    raw=Path(bytecode['path']).read_bytes()
    if not 8<=len(raw)<=65536 or raw[:8]!=b'\xca\xfe\xba\xbe\x00\x00\x00\x3d':raise ValueError('Invalid Java 17 class')
    source=b.ROOT/'native/libnio/metadata_runner.cpp';header=b.ROOT/'native/libnio/metadata_runner.h'
    bind(source);bind(header);bind(b.ROOT/'native/openjdk/probe_sha256.h')
    for tool in ('clang++.exe','ld.lld.exe','llvm-nm.exe'):bind(b.LLVM/tool)
    flags=['--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-fno-stack-protector',
        '-fno-exceptions','-fno-rtti','-nostdinc++','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-isysroot',b.SDK,
        '-isystem',b.SDK/'include','-isystem',b.SDK/'include/c++/v1']
    runtime=json.loads((b.ROOT/'artifacts/openjdk-zero-runtime-build.json').read_text())
    bind(runtime['configurationHeader']['path'],runtime['configurationHeader']['sha256'])
    flags+=['-I',Path(runtime['configurationHeader']['path']).parent]
    for include in (b.ROOT/'native/openjdk',b.ROOT/'native/libnio',b.ROOT/'native/libjava',out,
        b.SOURCE/'src/java.base/share/native/include',b.SOURCE/'src/java.base/unix/native/include'):
        flags+=['-I',include]
    objects=[]
    def compile(src,name):
        obj=out/(name+'.o');dep=out/(name+'.d')
        run([b.LLVM/'clang++.exe',*flags,'-MD','-MF',dep,'-c',src,'-o',obj],'compile-'+name)
        # Dependency files emitted by this compiler escape spaces in absolute paths.
        import re
        deps=dep.read_text().replace('\\\n',' ').split(': ',1)[1]
        for token in re.split(r'(?<!\\)\s+',deps.strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        objects.append(bind(obj));return obj
    compile(source,'metadata-runner')
    baseline_path=Path('D:/PS4-Java-Builds/diagnostics-1.29/build-evidence.json')
    baseline=json.loads(baseline_path.read_text(encoding='utf-8-sig'));bind(baseline_path)
    zero=baseline['zeroInputs'];original=Path(zero['source']).read_text();bind(zero['source'],zero['sourceSha256'])
    generated=out/'zero_probe_inputs.h'
    generated.write_bytes(Path(zero['generatedHeader']).read_bytes());bind(zero['generatedHeader'],zero['generatedHeaderSha256']);bind(generated)
    class_header=out/'nio_metadata_bytecode.h'
    class_header.write_text('#pragma once\nstatic const unsigned char ps4nio_bytecode[]={\n'+
        ','.join('0x%02x'%value for value in raw)+'\n};\nstatic const char ps4nio_bytecode_sha256[]="'+bytecode['sha256']+'";\n')
    bind(class_header)
    options='{const_cast<char*>("-Djava.class.path="),nullptr},'
    hook='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");'
    if original.count(options)!=1 or original.count(hook)!=1:raise ValueError('Unexpected baseline bootstrap shape')
    extension='''    if(!r->code) {
        int nio_code=ps4jvm_nio_java_metadata(env,ps4nio_bytecode,sizeof(ps4nio_bytecode),ps4nio_bytecode_sha256,
            "/app0/runtime/ps4-java-bootstrap-probe.jar","/app0/runtime/lib/modules",
            PS4JAVA_ZERO_JAR_BYTES,PS4JAVA_ZERO_IMAGE_BYTES,&ps4jvm_nio_java_report,stage);
        if(nio_code)r->code=nio_code;
    }
'''
    variant=out/'zero_bootstrap_nio.cpp'
    prefix='#include "metadata_runner.h"\n#include "nio_metadata_bytecode.h"\nPs4NioJavaReport ps4jvm_nio_java_report={};\n'
    variant.write_text(prefix+original.replace(options,options+'\n        {const_cast<char*>("-Dsun.nio.fs.chdirAllowed=true"),nullptr},\n        {const_cast<char*>("-Duser.dir=/app0/runtime"),nullptr},').replace(hook,extension+hook))
    bind(variant);compile(variant,'zero-bootstrap-nio')
    linked=out/'libzero-nio-runner-link-candidate.so'
    command=[b.LLVM/'ld.lld.exe','-m','elf_x86_64','-shared','--no-undefined',*[row['path'] for row in objects],
        candidate['candidate']['path'],'-L'+str(b.SDK/'lib'),'-lc','-lkernel',b.SDK/'lib/libclang_rt.builtins-x86_64.a','-o',linked]
    for argument in command:
        if Path(argument).is_file():bind(argument)
    run(command,'strict-link')
    symbols=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',linked],'symbols')
    for name in ('ps4jvm_nio_java_metadata','ps4jvm_nio_java_format','ps4jvm_zero_bootstrap_probe','ps4jvm_nio_java_report'):
        if name not in {line.split()[-1] for line in symbols.splitlines() if line.split()}:raise ValueError('Missing runner export '+name)
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'compiled_and_strict_linked','sourceCommit':b.PIN,
        'outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'source':b.binding(source),'header':b.binding(header),'objects':objects,
        'generatedBootstrap':b.binding(variant),'baselineBootstrap':b.binding(zero['source']),
        'embeddedClass':bytecode,'embeddedClassBytes':len(raw),'embeddedClassHeader':b.binding(class_header),
        'candidate':bind(linked),'nioRuntimeBuild':b.binding(candidate_path),
        'expectedResult':63,'requiredOptions':candidate['requiredMetadataJvmOptions'],
        'sameVmExtension':True,'destroyRunsAfterNioFailure':True,'baselineSourceUnmodified':True,
        'consoleTested':False,'targetJniExecuted':False,'javaNioMetadataVerified':False,
        'javaJarClasspathVerified':False,'nativePlay':False,
        'scope':'Compiled runner and generated same-VM bootstrap extension. Strict-linked against isolated NIO candidate. No PKG or target execution yet.'}
    target=b.ROOT/'artifacts/libnio-metadata-runner-build.json';target.write_text(json.dumps(report,indent=2)+'\n')
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'report':str(target),'sameVmExtension':True,'consoleTested':False}))
if __name__=='__main__':main()
