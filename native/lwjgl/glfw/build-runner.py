"""Retain all verified Java/GL probes and append genuine GLFW/libffi execution."""
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def main():
    out=Path('D:/PS4-Java-Builds/glfw-java-runner')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);env=dict(os.environ)
        for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
        p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('GLFW runner build failed '+str(log))
    bind(__file__);prior=read(ROOT/'artifacts/lwjgl-opengl-runner-build-1.34.json');core=read(ROOT/'artifacts/lwjgl-java-runner-build-1.33.json');java=read(ROOT/'artifacts/glfw-java-port-build.json');runtime=read(ROOT/'artifacts/openjdk-zero-glfw-candidate.json');base=read(ROOT/'artifacts/openjdk-runtime-image.json');unsupported=read(ROOT/'artifacts/openjdk-unsupported-image.json')
    for report in (prior,java,runtime):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    session=ROOT/'native/lwjgl/glfw/java/org/lwjgl/glfw/Ps4JavaGlfwSession.java';bind(session);classes=out/'classes';classes.mkdir()
    run([b.JDK/'bin/javac.exe','--system','none','--module-path',os.pathsep.join((str(Path(base['directory'])/'classes'),unsupported['sourceClassDirectory'])),
        '--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-XDstringConcat=inline','-cp',java['jar']['path'],'-d',classes,session],'compile-session')
    with zipfile.ZipFile(java['jar']['path']) as old:entries={i.filename:old.read(i.filename) for i in old.infolist() if not i.is_dir()}
    for path in classes.rglob('*.class'):entries[path.relative_to(classes).as_posix()]=path.read_bytes();bind(path)
    jar=out/'lwjgl-orbis-glfw-3.3.1.jar'
    with zipfile.ZipFile(jar,'w') as target:
        for name in sorted(entries):info=zipfile.ZipInfo(name,(2026,7,21,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;target.writestr(info,entries[name])
    jar_row={**bind(jar),'bytes':jar.stat().st_size}
    text=Path(core['source']['path']).read_text().split('extern "C" int ps4jvm_lwjgl_java_format',1)[0];bind(core['source']['path'],core['source']['sha256'])
    text=text.replace('#include "java_runner.h"','#include "glfw_runner.h"').replace('ps4jvm_lwjgl_java(','ps4jvm_java_glfw(').replace('org.lwjgl.system.Ps4LwjglJavaProbe','org.lwjgl.glfw.Ps4JavaGlfwSession').replace('"runCore"','"run"').replace('r->result!=255','r->result!=511').replace('LWJGL system class loader begin','GLFW system class loader begin').replace('LWJGL actual Java core calls','GLFW actual Java callback calls')
    source=out/'glfw_runner.cpp';source.write_text(text);bind(source)
    for name in ('zero_probe_inputs.h','nio_metadata_bytecode.h','archive_bytecode.h','lwjgl_java_inputs.h'):
        old=Path(prior['outputDirectory'])/name;bind(old);(out/name).write_bytes(old.read_bytes());bind(out/name)
    header=out/'glfw_java_inputs.h';header.write_text('#pragma once\n#define PS4JAVA_GLFW_JAR_BYTES '+str(jar_row['bytes'])+'ULL\n#define PS4JAVA_GLFW_JAR_SHA "'+jar_row['sha256']+'"\n');bind(header)
    text=Path(prior['generatedBootstrap']['path']).read_text();bind(prior['generatedBootstrap']['path'],prior['generatedBootstrap']['sha256'])
    old=':/app0/runtime/ps4-java-opengl-probe.jar"'
    if text.count(old)!=1:raise ValueError('Unexpected bootstrap classpath')
    text=text.replace(old,':/app0/runtime/ps4-java-opengl-probe.jar:/app0/runtime/lwjgl-orbis-glfw-3.3.1.jar"')
    old='    r->configuration_code=semaphore_preflight();'
    if text.count(old)!=1:raise ValueError('Unexpected preflight anchor')
    text=text.replace(old,'''    mark("GLFW JAR fixture preflight");uint64_t glfw_bytes=0;char glfw_sha[65]={};
    int glfw_code=check_file("/app0/runtime/lwjgl-orbis-glfw-3.3.1.jar",PS4JAVA_GLFW_JAR_BYTES,PS4JAVA_GLFW_JAR_SHA,&glfw_bytes,glfw_sha);
    if(glfw_code)return r->code=glfw_code;
'''+old)
    old='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");'
    text=text.replace(old,'''    if(!r->code){int glfw_code=ps4jvm_java_glfw(env,"/app0/runtime/lwjgl-orbis-glfw-3.3.1.jar",PS4JAVA_GLFW_JAR_BYTES,PS4JAVA_GLFW_JAR_SHA,&ps4jvm_java_glfw_report,stage);if(glfw_code)r->code=glfw_code;}
'''+old)
    bootstrap=out/'zero_bootstrap_glfw.cpp';bootstrap.write_text('#include "glfw_runner.h"\n#include "glfw_java_inputs.h"\nPs4LwjglJavaReport ps4jvm_java_glfw_report={};\n'+text);bind(bootstrap)
    command=prior['commands'][1]['command'] if '-MD' in prior['commands'][1]['command'] else next(row['command'] for row in prior['commands'] if '-MD' in row['command'])
    flags=command[1:command.index('-MD')];flags=['-I',str(out),*flags,'-I',str(ROOT/'native/lwjgl/glfw')]
    objects=[]
    for src,name in ((source,'glfw-runner'),(ROOT/'native/lwjgl/glfw/glfw_format.cpp','glfw-format'),(bootstrap,'zero-bootstrap-glfw')):
        bind(src);obj=out/(name+'.o');dep=out/(name+'.d');run([b.LLVM/'clang++.exe',*flags,'-MD','-MF',dep,'-c',src,'-o',obj],'compile-'+name)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        objects.append(bind(obj))
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'compiled_same_vm_glfw_runner','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'source':b.binding(source),'formatSource':b.binding(ROOT/'native/lwjgl/glfw/glfw_format.cpp'),'header':b.binding(ROOT/'native/lwjgl/glfw/glfw_runner.h'),'objects':objects,'generatedBootstrap':b.binding(bootstrap),
        'fixtureJar':jar_row,'baselineRunnerBuild':b.binding(ROOT/'artifacts/lwjgl-opengl-runner-build-1.34.json'),'runtimeCandidateBuild':b.binding(ROOT/'artifacts/openjdk-zero-glfw-candidate.json'),
        'runtimeImage':runtime['runtimeImage'],'expectedResult':511,'consoleTested':False,'javaGlfwVerified':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/glfw-java-runner-build.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'report':str(target)}))
if __name__=='__main__':main()
