"""Append genuine Java STB calls after the same-VM frame probe."""
from datetime import datetime,timezone
import importlib.util,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)

def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected STB runner anchor '+old)
    return text.replace(old,new)

def main():
    out=Path('D:/PS4-Java-Builds/stb-java-runner')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting STB runner input '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('STB runner build failed '+str(log))
    bind(__file__);here=Path(__file__).parent
    prior=read(ROOT/'artifacts/glfw-java-frame-runner-build.json');glfw=read(ROOT/'artifacts/glfw-java-runner-build.json')
    reference=read(ROOT/'artifacts/stb-java-reference.json');runtime=read(ROOT/'artifacts/openjdk-zero-stb-candidate.json')
    for report in (prior,reference,runtime):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    jar=reference['fixtureJar'];core=reference['coreJar'];stb=reference['stbJar']
    text=Path(glfw['source']['path']).read_text().replace('#include "glfw_runner.h"','#include "stb_runner.h"').replace('ps4jvm_java_glfw(','ps4jvm_java_stb(')
    text=once(text,'org.lwjgl.glfw.Ps4JavaGlfwSession','org.lwjgl.stb.Ps4JavaSTBSession')
    text=text.replace('GLFW system class loader begin','STB system class loader begin').replace('GLFW actual Java callback calls','STB actual Java image calls')
    text=once(text,'r->result!=511','r->result!=255');source=out/'stb_runner.cpp';source.write_text(text);bind(source)
    for name in ('zero_probe_inputs.h','nio_metadata_bytecode.h','archive_bytecode.h','lwjgl_java_inputs.h','glfw_java_inputs.h','java_frame_fixture.h'):
        old=Path(prior['outputDirectory'])/name;bind(old);data=old.read_text()
        if name=='lwjgl_java_inputs.h':
            for name2 in ('PS4JAVA_LWJGL_JAR_BYTES','PS4JAVA_GL_CORE_BYTES'):
                data,count=re.subn(r'(#define '+name2+r' )\d+ULL',r'\g<1>'+str(core['bytes'])+'ULL',data)
                if count!=1:raise ValueError('Unexpected old core length macro '+name2)
            for name2 in ('PS4JAVA_LWJGL_JAR_SHA256','PS4JAVA_GL_CORE_SHA'):
                data,count=re.subn(r'(#define '+name2+r' ")[a-f0-9]{64}("\n)',r'\g<1>'+core['sha256']+r'\2',data)
                if count!=1:raise ValueError('Unexpected old core hash macro '+name2)
        (out/name).write_text(data);bind(out/name)
    header=out/'stb_fixture.h';header.write_text('#pragma once\n#define PS4JAVA_STB_PROBE_BYTES '+str(jar['bytes'])+'ULL\n#define PS4JAVA_STB_PROBE_SHA "'+jar['sha256']+'"\n#define PS4JAVA_STB_API_BYTES '+str(stb['bytes'])+'ULL\n#define PS4JAVA_STB_API_SHA "'+stb['sha256']+'"\n');bind(header)
    text=Path(prior['generatedBootstrap']['path']).read_text()
    text=once(text,':/app0/runtime/ps4-java-frame-probe.jar"',':/app0/runtime/ps4-java-frame-probe.jar:/app0/runtime/lwjgl-orbis-stb-3.3.1.jar:/app0/runtime/ps4-java-stb-probe.jar"')
    anchor='    r->configuration_code=semaphore_preflight();'
    text=once(text,anchor,'''    mark("STB API JAR preflight");uint64_t stb_api_bytes=0;char stb_api_sha[65]={};
    int stb_api_code=check_file("/app0/runtime/lwjgl-orbis-stb-3.3.1.jar",PS4JAVA_STB_API_BYTES,PS4JAVA_STB_API_SHA,&stb_api_bytes,stb_api_sha);
    if(stb_api_code)return r->code=stb_api_code;
    mark("STB probe JAR preflight");uint64_t stb_probe_bytes=0;char stb_probe_sha[65]={};
    int stb_probe_code=check_file("/app0/runtime/ps4-java-stb-probe.jar",PS4JAVA_STB_PROBE_BYTES,PS4JAVA_STB_PROBE_SHA,&stb_probe_bytes,stb_probe_sha);
    if(stb_probe_code)return r->code=stb_probe_code;
'''+anchor)
    anchor='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");'
    text=once(text,anchor,'''    if(!r->code){
        int stb_code=ps4jvm_java_stb(env,"/app0/runtime/ps4-java-stb-probe.jar",PS4JAVA_STB_PROBE_BYTES,PS4JAVA_STB_PROBE_SHA,&ps4jvm_java_stb_report,stage);
        /* Preserve prior proofs and record the STB result independently. */
        char outcome[80];snprintf(outcome,sizeof(outcome),"STB probe returned code %d result %d",stb_code,ps4jvm_java_stb_report.result);mark(outcome);
    }
'''+anchor)
    bootstrap=out/'zero_bootstrap_stb.cpp';bootstrap.write_text('#include "stb_runner.h"\n#include "stb_fixture.h"\nPs4LwjglJavaReport ps4jvm_java_stb_report={};\n'+text);bind(bootstrap)
    cmd=next(row['command'] for row in prior['commands'] if '-MD' in row['command']);flags=cmd[1:cmd.index('-MD')]
    flags=['-I',str(out),'-I',str(here),*flags];objects=[]
    for src,name in ((source,'stb-runner'),(here/'stb_format.cpp','stb-format'),(bootstrap,'zero-bootstrap-stb')):
        bind(src);obj=out/(name+'.o');dep=out/(name+'.d')
        run([b.LLVM/'clang++.exe',*flags,'-MD','-MF',dep,'-c',src,'-o',obj],'compile-'+name)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        objects.append(bind(obj))
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'compiled_same_vm_java_stb_runner','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'source':b.binding(source),'formatSource':b.binding(here/'stb_format.cpp'),'header':b.binding(here/'stb_runner.h'),'objects':objects,'generatedBootstrap':b.binding(bootstrap),
        'fixtureJar':jar,'coreJar':core,'stbJar':stb,'baselineFrameRunnerBuild':b.binding(ROOT/'artifacts/glfw-java-frame-runner-build.json'),
        'runtimeCandidateBuild':b.binding(ROOT/'artifacts/openjdk-zero-stb-candidate.json'),'runtimeImage':runtime['runtimeImage'],'expectedResult':255,
        'allCoreJarChecksumsUpdated':True,'previousFrameWorkerPreserved':True,'consoleTested':False,'javaStbVerified':False,'completeLwjglRuntime':False,'nativePlay':False}
    data=json.dumps(report,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/stb-java-runner-build.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'report':str(target)}))
if __name__=='__main__':main()
