"""Compile the same-VM graphics runner and retain earlier working Java probes."""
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
    out=Path('D:/PS4-Java-Builds/lwjgl-opengl-runner')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);env=dict(os.environ)
        for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
        p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('GL runner build failed: '+str(log))
    bind(__file__)
    prior=read(ROOT/'artifacts/lwjgl-java-runner-build-1.33.json');java=read(ROOT/'artifacts/lwjgl-opengl-java-build.json')
    runtime=read(ROOT/'artifacts/openjdk-zero-opengl-candidate.json');base=read(ROOT/'artifacts/openjdk-runtime-image.json');unsupported=read(ROOT/'artifacts/openjdk-unsupported-image.json')
    for report in (prior,java,runtime):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    session=ROOT/'native/lwjgl/opengl/java/org/lwjgl/opengl/Ps4JavaGLSession.java';bind(session);classes=out/'classes';classes.mkdir()
    run([b.JDK/'bin/javac.exe','--system','none','--module-path',os.pathsep.join(map(str,(Path(base['directory'])/'classes',unsupported['sourceClassDirectory']))),
        '--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-XDstringConcat=inline','-cp',java['probeJar']['path'],'-d',classes,session],'compile-session')
    with zipfile.ZipFile(java['probeJar']['path']) as old:entries={i.filename:old.read(i.filename) for i in old.infolist() if not i.is_dir()}
    for path in classes.rglob('*.class'):entries[path.relative_to(classes).as_posix()]=path.read_bytes();bind(path)
    helper=out/'ps4-java-opengl-probe.jar'
    with zipfile.ZipFile(helper,'w') as target:
        for name in sorted(entries):
            info=zipfile.ZipInfo(name,(2026,7,21,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;target.writestr(info,entries[name])
    helper_row={**bind(helper),'bytes':helper.stat().st_size}
    # Generate the bounded runner from the checked core runner, retaining its
    # hash preflight, caller exception ownership and local-frame cleanup.
    old_source=Path(prior['source']['path']);bind(old_source,prior['source']['sha256']);text=old_source.read_text().split('extern "C" int ps4jvm_lwjgl_java_format',1)[0]
    text=text.replace('#include "java_runner.h"','#include "gl_runner.h"').replace('ps4jvm_lwjgl_java(','run_gl_helper(')
    text=text.replace('Ps4LwjglJavaReport* r,void(*trace)', 'Ps4LwjglJavaReport* r,const char* core,const char* gl,void(*trace)')
    text=text.replace('org.lwjgl.system.Ps4LwjglJavaProbe','org.lwjgl.opengl.Ps4JavaGLSession').replace('"runCore","(Ljava/lang/String;)I"','"run","(Ljava/lang/String;Ljava/lang/String;)I"')
    old='jstring path=env->NewStringUTF(jar);if(exception(env,r,4)||!path)break;\n        argument.l=path;'
    new='jstring core_path=env->NewStringUTF(core);if(exception(env,r,4)||!core_path)break;\n        jstring gl_path=env->NewStringUTF(gl);if(exception(env,r,4)||!gl_path)break;\n        jvalue paths[2]={};paths[0].l=core_path;paths[1].l=gl_path;'
    if text.count(old)!=1:raise ValueError('Unexpected JNI parameter anchor')
    text=text.replace(old,new).replace('env->CallStaticIntMethodA(probe,method,&argument)','env->CallStaticIntMethodA(probe,method,paths)').replace('r->result!=255','r->result!=511')
    text=text.replace('LWJGL system class loader begin','GL system class loader begin').replace('LWJGL actual Java core calls','GL actual Java render calls')
    text+='''
extern "C" int ps4jvm_java_gl(JNIEnv* env,const char* core,uint64_t core_bytes,const char* core_sha,
    const char* gl,uint64_t gl_bytes,const char* gl_sha,const char* helper,uint64_t helper_bytes,const char* helper_sha,
    Ps4JavaGLReport* r,void(*trace)(const char*)) {
    if(!r)return EINVAL;*r={};r->invocation.code=EINVAL;
    if(!env||!absolute(core)||!absolute(gl)||!absolute(helper)||!digest_shape(core_sha)||!digest_shape(gl_sha)||!digest_shape(helper_sha))return EINVAL;
    auto verify=[](const char* path,uint64_t expected_bytes,const char* expected_sha,char* output){
        if(!expected_bytes||expected_bytes>1048576)return EINVAL;
        FILE* f=fopen(path,"rb");if(!f)return errno?errno:EIO;
        Ps4ProbeSha256 hash;unsigned char buf[4096];uint64_t total=0;size_t n;
        while((n=fread(buf,1,sizeof(buf),f))){total+=n;if(total>expected_bytes)break;hash.update(buf,n);}
        bool error=ferror(f)!=0;int closed=fclose(f);hash.finish(output);
        return error||closed||total!=expected_bytes||strcmp(expected_sha,output)?EPROTO:0;
    };
    r->core_bytes=core_bytes;r->gl_bytes=gl_bytes;
    int code=verify(core,core_bytes,core_sha,r->core_sha);if(code)return r->invocation.code=code;
    code=verify(gl,gl_bytes,gl_sha,r->gl_sha);if(code)return r->invocation.code=code;
    r->fixtures_verified=1;
    return run_gl_helper(env,helper,helper_bytes,helper_sha,&r->invocation,core,gl,trace);
}
'''
    source=out/'gl_runner.cpp';source.write_text(text);bind(source)
    for name in ('zero_probe_inputs.h','nio_metadata_bytecode.h','archive_bytecode.h'):
        path=Path(prior['outputDirectory'])/name;bind(path);(out/name).write_bytes(path.read_bytes());bind(out/name)
    jars={'core':java['coreJar'],'gl':java['upstreamOpenGLJar'],'helper':helper_row}
    generated=out/'lwjgl_java_inputs.h';generated.write_text('#pragma once\n#define PS4JAVA_LWJGL_JAR_BYTES '+str(jars['core']['bytes'])+'ULL\n#define PS4JAVA_LWJGL_JAR_SHA256 "'+jars['core']['sha256']+'"\n'+''.join('#define PS4JAVA_GL_'+key.upper()+'_BYTES '+str(row['bytes'])+'ULL\n#define PS4JAVA_GL_'+key.upper()+'_SHA "'+row['sha256']+'"\n' for key,row in jars.items()));bind(generated)
    text=Path(prior['generatedBootstrap']['path']).read_text();bind(prior['generatedBootstrap']['path'],prior['generatedBootstrap']['sha256'])
    old='-Djava.class.path=/app0/runtime/ps4-java-archive-probe.jar:/app0/runtime/lwjgl-orbis-core-3.3.1.jar'
    if text.count(old)!=1:raise ValueError('Unexpected classpath')
    text=text.replace(old,old+':/app0/runtime/lwjgl-opengl-3.3.1.jar:/app0/runtime/ps4-java-opengl-probe.jar')
    old='    r->destroy_attempted=1;mark("Zero DestroyJavaVM begin");'
    extra='''    if(!r->code) {
        int gl_code=ps4jvm_java_gl(env,"/app0/runtime/lwjgl-orbis-core-3.3.1.jar",PS4JAVA_GL_CORE_BYTES,PS4JAVA_GL_CORE_SHA,
            "/app0/runtime/lwjgl-opengl-3.3.1.jar",PS4JAVA_GL_GL_BYTES,PS4JAVA_GL_GL_SHA,
            "/app0/runtime/ps4-java-opengl-probe.jar",PS4JAVA_GL_HELPER_BYTES,PS4JAVA_GL_HELPER_SHA,&ps4jvm_java_gl_report,stage);
        if(gl_code)r->code=gl_code;
    }
'''
    if text.count(old)!=1:raise ValueError('Unexpected destroy anchor')
    text=text.replace(old,extra+old)
    old='{const_cast<char*>("-Dorg.lwjgl.system.allocator=system"),nullptr},'
    text=text.replace(old,old+'\n        {const_cast<char*>("-Dorg.lwjgl.opengl.explicitInit=true"),nullptr},')
    bootstrap=out/'zero_bootstrap_gl.cpp';bootstrap.write_text('#include "gl_runner.h"\nPs4JavaGLReport ps4jvm_java_gl_report={};\n'+text);bind(bootstrap)
    command=prior['commands'][0]['command'];flags=command[1:command.index('-MD')]
    flags=['-I',str(out),*flags,'-I',str(ROOT/'native/lwjgl/opengl')]
    objects=[]
    for src,name in ((source,'gl-runner'),(ROOT/'native/lwjgl/opengl/gl_format.cpp','gl-format'),(bootstrap,'zero-bootstrap-gl')):
        bind(src);obj=out/(name+'.o');dep=out/(name+'.d');run([b.LLVM/'clang++.exe',*flags,'-MD','-MF',dep,'-c',src,'-o',obj],'compile-'+name)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        objects.append(bind(obj))
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'compiled_opengl_same_vm_runner','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'source':b.binding(source),'header':b.binding(ROOT/'native/lwjgl/opengl/gl_runner.h'),'formatSource':b.binding(ROOT/'native/lwjgl/opengl/gl_format.cpp'),
        'objects':objects,'generatedBootstrap':b.binding(bootstrap),'coreJar':jars['core'],'glJar':jars['gl'],'probeJar':helper_row,
        'coreRunnerBuild':b.binding(ROOT/'artifacts/lwjgl-java-runner-build-1.33.json'),'runtimeCandidateBuild':b.binding(ROOT/'artifacts/openjdk-zero-opengl-candidate.json'),
        'runtimeImage':runtime['runtimeImage'],'expectedResult':511,'workerJoinedBeforeDestroy':True,'consoleTested':False,'javaOpenGLVerified':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n';(out/'build-report.json').write_text(data);report=ROOT/'artifacts/lwjgl-opengl-runner-build-1.34.json';report.write_text(data)
    print(json.dumps({'status':result['status'],'report':str(report)}))
if __name__=='__main__':main()
