"""Real JVM execution and bounded-output tests for the production GL JNI runner."""
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
FIXTURE=r'''
#include <windows.h>
#include "gl_runner.h"
#include "../../openjdk/probe_sha256.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int checks,markers;
static void check(bool pass,const char* what){if(!pass){fprintf(stderr,"FAIL %s\n",what);exit(41);}++checks;}
static void trace(const char*){++markers;}
int main(int argc,char** argv){
 check(argc==7,"arguments");const char* scenario=argv[6];
 uint64_t bytes[3]={};char sha[3][65]={};
 for(int i=0;i<3;++i){FILE* f=fopen(argv[i+2],"rb");check(f,"jar opened");Ps4ProbeSha256 hash;unsigned char buf[4096];size_t n;
  while((n=fread(buf,1,sizeof(buf),f))){hash.update(buf,n);bytes[i]+=n;}check(!ferror(f)&&!fclose(f),"jar read");hash.finish(sha[i]);}
 HMODULE dll=LoadLibraryA(argv[1]);check(dll,"real JVM loaded");
 auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(dll,"JNI_CreateJavaVM"));check(create,"real create export");
 char cp[16000],lib[4096];check(snprintf(cp,sizeof(cp),"-Djava.class.path=%s;%s;%s",argv[2],argv[3],argv[4])<(int)sizeof(cp),"bounded classpath");
 check(snprintf(lib,sizeof(lib),"-Djava.library.path=%s",argv[5])<(int)sizeof(lib),"bounded library path");
 JavaVMOption opts[]={{cp,nullptr},{lib,nullptr},{const_cast<char*>("-Xcheck:jni"),nullptr},{const_cast<char*>("-Xmx128m"),nullptr},
 {const_cast<char*>("-Dos.name=Orbis"),nullptr},{const_cast<char*>("-Dos.arch=amd64"),nullptr},{const_cast<char*>("-Dorg.lwjgl.system.allocator=system"),nullptr},
 {const_cast<char*>("-Dorg.lwjgl.opengl.explicitInit=true"),nullptr}};
 JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;args.nOptions=8;args.options=opts;JavaVM* vm=nullptr;JNIEnv* env=nullptr;
 check(create(&vm,(void**)&env,&args)==0&&vm&&env,"real VM created");
 Ps4LwjglJavaReport core={};check(!ps4jvm_lwjgl_java(env,argv[2],bytes[0],sha[0],&core,nullptr)&&core.result==255,"actual core prerequisite");
 if(!strcmp(scenario,"corehash"))sha[0][0]=sha[0][0]=='0'?'1':'0';
 if(!strcmp(scenario,"glhash"))sha[1][0]=sha[1][0]=='0'?'1':'0';
 if(!strcmp(scenario,"helperhash"))sha[2][0]=sha[2][0]=='0'?'1':'0';
 if(!strcmp(scenario,"length"))++bytes[1];
 if(!strcmp(scenario,"pending")){jclass type=env->FindClass("java/lang/AssertionError");check(type&&!env->ExceptionCheck(),"caller exception type");env->ThrowNew(type,"caller-owned");}
 Ps4JavaGLReport report={};int code=ps4jvm_java_gl(env,!strcmp(scenario,"relative")?"relative.jar":argv[2],bytes[0],sha[0],
   argv[3],bytes[1],sha[1],argv[4],bytes[2],sha[2],&report,trace);
 bool success=!strcmp(scenario,"success");check(success?code==0:code!=0,"expected runner outcome");
 auto& r=report.invocation;char out[1800];
 if(success){
  check(r.stage==6&&r.result==511&&report.fixtures_verified&&r.input_verified&&r.frame_pushed&&r.frame_popped,"real GL worker result");
  check(r.call_attempted&&r.call_returned&&!r.exception_stage&&!r.exception_cleared&&!r.exception_type[0]&&markers==3,"clean JNI call/return");
  check(!ps4jvm_java_gl_format(&report,0,out,sizeof(out))&&strstr(out,"\"javaOpenGLVerified\":false"),"no proof before destruction");
  auto reject=[&](Ps4JavaGLReport x){check(!ps4jvm_java_gl_format(&x,1,out,sizeof(out))&&strstr(out,"\"javaOpenGLVerified\":false"),"partial proof rejected");};
  auto x=report;x.fixtures_verified=0;reject(x);x=report;x.invocation.result=510;reject(x);x=report;x.invocation.code=1;reject(x);
  x=report;x.invocation.stage=5;reject(x);x=report;x.invocation.frame_pushed=0;reject(x);x=report;x.invocation.frame_popped=0;reject(x);
  x=report;x.invocation.call_attempted=0;reject(x);x=report;x.invocation.call_returned=0;reject(x);x=report;x.invocation.input_verified=0;reject(x);
  x=report;x.invocation.exception_stage=5;reject(x);x=report;x.invocation.exception_cleared=1;reject(x);
  x=report;strcpy(x.invocation.exception_type,"java.lang.Error");reject(x);
  x=report;strcpy(x.invocation.exception_type,"bad\"json");check(ps4jvm_java_gl_format(&x,1,out,sizeof(out))==EINVAL,"malformed exception rejected");
  check(ps4jvm_java_gl_format(&report,1,out,8)==ERANGE&&!out[0],"short output cleared");
  struct Guard{unsigned a;char out[1800];unsigned z;}guard={0x13579bdf,{},0x2468ace0};
  check(!ps4jvm_java_gl_format(&report,1,guard.out,sizeof(guard.out))&&guard.a==0x13579bdf&&guard.z==0x2468ace0,"output canaries");
 }else if(!strcmp(scenario,"pending")){
  check(code==EBUSY&&env->ExceptionCheck()&&!r.frame_pushed&&!markers,"caller exception preserved");env->ExceptionClear();
 }else check(!r.call_attempted&&!r.frame_pushed&&!markers,"invalid fixture never invokes Java GL");
 check(!env->ExceptionCheck(),"no remaining JNI exception");check(vm->DestroyJavaVM()==0,"real VM destroyed");
 if(success)check(!ps4jvm_java_gl_format(&report,1,out,sizeof(out))&&strstr(out,"\"javaOpenGLVerified\":true"),"complete actual reference proof");
 printf("GL_RUNNER_PASS %s checks=%d result=%d create=0 destroy=0\n",scenario,checks,r.result);return 0;
}
'''
def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-opengl-runner-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH'];env['GALLIUM_DRIVER']='softpipe';env['LIBGL_ALWAYS_SOFTWARE']='true'
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('GL JNI reference failed: '+str(log))
        return p.stdout
    bind(__file__);runner=read(ROOT/'artifacts/lwjgl-opengl-runner-build-1.34.json');desktop=read(ROOT/'artifacts/lwjgl-opengl-desktop-reference.json');core=read(ROOT/'artifacts/lwjgl-java-runner-build-1.33.json')
    for report in (runner,desktop):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    fixture=out/'fixture.cpp';fixture.write_text(FIXTURE);bind(fixture)
    flags=['-std=c++17','-O2','-I',ROOT/'native/lwjgl/opengl','-I',b.JDK/'include','-I',b.JDK/'include/win32']
    exe=out/'fixture.exe';bind(core['source']['path'],core['source']['sha256'])
    run([b.LLVM/'clang++.exe',*flags,runner['source']['path'],runner['formatSource']['path'],core['source']['path'],fixture,'-o',exe],'compile-fixture');bind(exe)
    cases=['success','corehash','glhash','helperhash','length','relative','pending'];checks=0
    for case in cases:
        output=run([exe,b.JDK/'bin/server/jvm.dll',*[Path(runner[key]['path']).as_posix() for key in ('coreJar','glJar','probeJar')],desktop['outputDirectory'],case],'execute-'+case)
        match=re.search(r'GL_RUNNER_PASS '+case+r' checks=(\d+) result=(\d+) create=0 destroy=0',output)
        if not match or (case=='success' and int(match[2])!=511):raise ValueError('Missing GL runner execution result')
        checks+=int(match[1])
    bind(b.JDK/'bin/server/jvm.dll')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'passed_desktop_jni_gl_runner','buildReport':b.binding(ROOT/'artifacts/lwjgl-opengl-runner-build-1.34.json'),
        'inputs':list(inputs.values()),'commands':commands,'casesPassed':len(cases),'checks':checks,'actualResult':511,'actualCreateCode':0,'actualDestroyCode':0,
        'productionJavaGLWorkerExecuted':True,'injectedSuccessJava':False,'realJniRunnerExecuted':True,'partialProofRejected':True,
        'callerPendingExceptionPreserved':True,'consoleTested':False,'javaOpenGLVerified':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/lwjgl-opengl-runner-reference-1.34.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'cases':len(cases),'checks':checks,'report':str(target)}))
if __name__=='__main__':main()
