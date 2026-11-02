"""Append the bounded physical-input worker to the existing same-VM probes."""
from datetime import datetime,timezone
import importlib.util,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected input runner anchor '+old)
    return text.replace(old,new)
def main():
    out=Path('D:/PS4-Java-Builds/java-input-runner')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting input hash '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('Java input runner failed '+str(log))
    bind(__file__);here=Path(__file__).parent
    prior=read(ROOT/'artifacts/glfw-java-runner-build.json');reference=read(ROOT/'artifacts/glfw-java-input-reference.json')
    runtime=read(ROOT/'artifacts/openjdk-zero-java-input-candidate.json')
    for report in (prior,reference,runtime):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    jar=reference['fixtureJar'];text=Path(prior['source']['path']).read_text()
    text=text.replace('#include "glfw_runner.h"','#include "java_input_runner.h"').replace('ps4jvm_java_glfw(','ps4jvm_java_physical_input(')
    text=once(text,'org.lwjgl.glfw.Ps4JavaGlfwSession','org.lwjgl.glfw.Ps4JavaPhysicalInputSession')
    text=text.replace('GLFW system class loader begin','Java input system class loader begin').replace('GLFW actual Java callback calls','Java input actual Java callback calls')
    text=once(text,'r->result!=511','r->result<0||r->result>255')
    # Parentheses preserve exception-or-invalid-result precedence.
    text=once(text,'if(exception(env,r,5)||r->result<0||r->result>255)break;','if(exception(env,r,5)||r->result<0||r->result>255)break;')
    source=out/'java_input_runner.cpp';source.write_text(text);bind(source)
    for name in ('zero_probe_inputs.h','nio_metadata_bytecode.h','archive_bytecode.h','lwjgl_java_inputs.h','glfw_java_inputs.h'):
        old=Path(prior['outputDirectory'])/name;bind(old);(out/name).write_bytes(old.read_bytes());bind(out/name)
    header=out/'java_input_fixture.h';header.write_text('#pragma once\n#define PS4JAVA_INPUT_JAR_BYTES '+str(jar['bytes'])+'ULL\n#define PS4JAVA_INPUT_JAR_SHA "'+jar['sha256']+'"\n');bind(header)
    text=Path(prior['generatedBootstrap']['path']).read_text()
    text=once(text,':/app0/runtime/lwjgl-orbis-glfw-3.3.1.jar"',':/app0/runtime/lwjgl-orbis-glfw-3.3.1.jar:/app0/runtime/ps4-java-input-probe.jar"')
    anchor='    r->configuration_code=semaphore_preflight();'
    text=once(text,anchor,'''    mark("Java input JAR fixture preflight");uint64_t input_bytes=0;char input_sha[65]={};
    int input_code=check_file("/app0/runtime/ps4-java-input-probe.jar",PS4JAVA_INPUT_JAR_BYTES,PS4JAVA_INPUT_JAR_SHA,&input_bytes,input_sha);
    if(input_code)return r->code=input_code;
'''+anchor)
    anchor='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");'
    text=once(text,anchor,'''    if(!r->code){
        int physical_input_code=ps4jvm_java_physical_input(env,"/app0/runtime/ps4-java-input-probe.jar",PS4JAVA_INPUT_JAR_BYTES,PS4JAVA_INPUT_JAR_SHA,&ps4jvm_java_input_report,stage);
        /* A partial interactive test is its own result, preserving prior proofs. */
        char outcome[80];snprintf(outcome,sizeof(outcome),"Java input probe returned code %d result %d",physical_input_code,ps4jvm_java_input_report.result);mark(outcome);
    }
'''+anchor)
    bootstrap=out/'zero_bootstrap_java_input.cpp';bootstrap.write_text('#include "java_input_runner.h"\n#include "java_input_fixture.h"\nPs4LwjglJavaReport ps4jvm_java_input_report={};\n'+text);bind(bootstrap)
    cmd=next(row['command'] for row in prior['commands'] if '-MD' in row['command']);flags=cmd[1:cmd.index('-MD')]
    flags=['-I',str(out),'-I',str(here),*flags];objects=[]
    for src,name in ((source,'java-input-runner'),(here/'java_input_format.cpp','java-input-format'),(bootstrap,'zero-bootstrap-java-input')):
        bind(src);obj=out/(name+'.o');dep=out/(name+'.d')
        run([b.LLVM/'clang++.exe',*flags,'-MD','-MF',dep,'-c',src,'-o',obj],'compile-'+name)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        objects.append(bind(obj))
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'compiled_same_vm_java_input_runner','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'source':b.binding(source),'formatSource':b.binding(here/'java_input_format.cpp'),'header':b.binding(here/'java_input_runner.h'),'objects':objects,
        'generatedBootstrap':b.binding(bootstrap),'fixtureJar':jar,'baselineRunnerBuild':b.binding(ROOT/'artifacts/glfw-java-runner-build.json'),
        'runtimeCandidateBuild':b.binding(ROOT/'artifacts/openjdk-zero-java-input-candidate.json'),'runtimeImage':runtime['runtimeImage'],'expectedResult':255,
        'consoleTested':False,'physicalJavaInputVerified':False,'nativePlay':False}
    data=json.dumps(report,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/glfw-java-input-runner-build.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'report':str(target)}))
if __name__=='__main__':main()
