"""Run production GLFW JNI/formatter against a real desktop VM, including failure paths."""
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
FIXTURE=r'''
#include <windows.h>
#include "glfw_runner.h"
#include "../../openjdk/probe_sha256.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int checks,markers;
static void check(bool pass,const char* name){if(!pass){fprintf(stderr,"FAIL %s\n",name);exit(48);}++checks;}
static void trace(const char*){++markers;}
int main(int argc,char**argv){
 check(argc==7,"arguments");const char* scenario=argv[6];FILE*f=fopen(argv[2],"rb");check(f,"jar opened");
 Ps4ProbeSha256 hash;unsigned char buf[4096];size_t n;uint64_t bytes=0;while((n=fread(buf,1,sizeof(buf),f))){bytes+=n;hash.update(buf,n);}check(!ferror(f)&&!fclose(f),"jar read");char sha[65];hash.finish(sha);
 HMODULE dll=LoadLibraryA(argv[1]);check(dll,"real JVM loaded");auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(dll,"JNI_CreateJavaVM"));check(create,"create export");
 char cp[16000],lib[4096];check(snprintf(cp,sizeof(cp),"-Djava.class.path=%s",argv[3])<(int)sizeof(cp),"bounded classpath");check(snprintf(lib,sizeof(lib),"-Djava.library.path=%s",argv[4])<(int)sizeof(lib),"bounded library path");
 JavaVMOption opts[]={{cp,nullptr},{lib,nullptr},{const_cast<char*>("-Xcheck:jni"),nullptr},{const_cast<char*>("-Xmx128m"),nullptr},
 {const_cast<char*>("-Dos.name=Orbis"),nullptr},{const_cast<char*>("-Dos.arch=amd64"),nullptr},{const_cast<char*>("-Dorg.lwjgl.system.allocator=system"),nullptr},{const_cast<char*>("-Dorg.lwjgl.opengl.explicitInit=true"),nullptr}};
 JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;args.nOptions=8;args.options=opts;JavaVM*vm=nullptr;JNIEnv*env=nullptr;check(create(&vm,(void**)&env,&args)==0&&vm&&env,"real VM created");
 if(!strcmp(scenario,"sha"))sha[0]=sha[0]=='0'?'1':'0';if(!strcmp(scenario,"length"))++bytes;
 if(!strcmp(scenario,"pending")){auto cls=env->FindClass("java/lang/AssertionError");check(cls&&!env->ExceptionCheck(),"caller type");env->ThrowNew(cls,"caller-owned");}
 Ps4LwjglJavaReport r={};int code=ps4jvm_java_glfw(env,!strcmp(scenario,"relative")?"relative.jar":argv[2],bytes,sha,&r,trace);bool pass=!strcmp(scenario,"success");check(pass?code==0:code!=0,"expected result");char out[1500];
 if(pass){
  check(r.stage==6&&r.result==511&&r.input_verified&&r.frame_pushed&&r.frame_popped&&r.call_attempted&&r.call_returned,"actual Java GLFW worker");
  check(!r.exception_stage&&!r.exception_type[0]&&!r.exception_cleared&&markers==3,"clean JNI frames");
  check(!ps4jvm_java_glfw_format(&r,0,out,sizeof(out))&&strstr(out,"\"javaGlfwVerified\":false"),"no proof before destroy");
  auto refuse=[&](Ps4LwjglJavaReport x){check(!ps4jvm_java_glfw_format(&x,1,out,sizeof(out))&&strstr(out,"\"javaGlfwVerified\":false"),"partial proof rejected");};
  auto x=r;x.code=1;refuse(x);x=r;x.stage=5;refuse(x);x=r;x.result=510;refuse(x);x=r;x.input_verified=0;refuse(x);x=r;x.frame_pushed=0;refuse(x);x=r;x.frame_popped=0;refuse(x);
  x=r;x.call_attempted=0;refuse(x);x=r;x.call_returned=0;refuse(x);x=r;x.exception_stage=5;refuse(x);x=r;x.exception_cleared=1;refuse(x);
  x=r;strcpy(x.exception_type,"java.lang.Error");refuse(x);x=r;strcpy(x.exception_type,"bad\"json");check(ps4jvm_java_glfw_format(&x,1,out,sizeof(out))==EINVAL,"malformed exception rejected");
  check(ps4jvm_java_glfw_format(&r,1,out,8)==ERANGE&&!out[0],"short output cleared");
  struct Guard{unsigned a;char out[1500];unsigned z;}g={0x12345678,{},0x87654321};check(!ps4jvm_java_glfw_format(&r,1,g.out,sizeof(g.out))&&g.a==0x12345678&&g.z==0x87654321,"format canaries");
 }else if(!strcmp(scenario,"pending")){check(code==EBUSY&&env->ExceptionCheck()&&!r.frame_pushed&&!markers,"caller exception preserved");env->ExceptionClear();}
 else if(!strcmp(scenario,"sha")||!strcmp(scenario,"length")||!strcmp(scenario,"relative"))check(!r.call_attempted&&!r.frame_pushed&&!markers,"invalid input never invokes Java");
 else check(r.frame_pushed&&r.frame_popped&&r.exception_stage&&r.exception_cleared&&r.exception_type[0],"Java failure cleared and reported");
 check(!env->ExceptionCheck(),"no residual exception");check(vm->DestroyJavaVM()==0,"real VM destruction");
 if(pass)check(!ps4jvm_java_glfw_format(&r,1,out,sizeof(out))&&strstr(out,"\"javaGlfwVerified\":true")&&strstr(out,"\"controllerEventsVerified\":false"),"complete bounded reference scope");
 printf("GLFW_RUNNER_PASS %s checks=%d result=%d create=0 destroy=0\n",scenario,checks,r.result);return 0;
}
'''
def main():
    out=Path('D:/PS4-Java-Builds/glfw-runner-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH'];env['GALLIUM_DRIVER']='softpipe';env['LIBGL_ALWAYS_SOFTWARE']='true'
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('GLFW JNI reference failed '+str(log))
        return p.stdout
    bind(__file__);runner=read(ROOT/'artifacts/glfw-java-runner-build.json');desktop=read(ROOT/'artifacts/glfw-java-desktop-reference.json');java=read(ROOT/'artifacts/glfw-java-port-build.json')
    for report in (runner,desktop):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    fixture=out/'fixture.cpp';fixture.write_text(FIXTURE);bind(fixture);exe=out/'fixture.exe'
    run([b.LLVM/'clang++.exe','-std=c++17','-O2','-I',ROOT/'native/lwjgl/glfw','-I',b.JDK/'include','-I',b.JDK/'include/win32',runner['source']['path'],runner['formatSource']['path'],fixture,'-o',exe],'compile-fixture');bind(exe)
    wrong=out/'wrong-origin.jar';shutil.copyfile(runner['fixtureJar']['path'],wrong);bind(wrong)
    absent=out/'missing-native';absent.mkdir()
    for name in ('lwjgl.dll','lwjgl_opengl.dll'):shutil.copyfile(Path(desktop['outputDirectory'])/name,absent/name);bind(absent/name)
    cases=['success','sha','length','relative','pending','wrongorigin','missingnative'];checks=0
    for case in cases:
        cp=os.pathsep.join((java['coreJar']['path'],java['glJar']['path'],str(wrong) if case=='wrongorigin' else runner['fixtureJar']['path']))
        output=run([exe,b.JDK/'bin/server/jvm.dll',Path(runner['fixtureJar']['path']).as_posix(),cp,str(absent) if case=='missingnative' else desktop['outputDirectory'],'unused',case],'execute-'+case)
        match=re.search(r'GLFW_RUNNER_PASS '+case+r' checks=(\d+) result=(\d+) create=0 destroy=0',output)
        if not match or (case=='success' and int(match[2])!=511):raise ValueError('Actual JNI result missing')
        checks+=int(match[1])
    bind(b.JDK/'bin/server/jvm.dll')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'passed_desktop_jni_glfw_runner','buildReport':b.binding(ROOT/'artifacts/glfw-java-runner-build.json'),'inputs':list(inputs.values()),'commands':commands,
        'casesPassed':len(cases),'checks':checks,'actualResult':511,'actualCreateCode':0,'actualDestroyCode':0,'productionJavaGlfwWorkerExecuted':True,
        'realJniRunnerExecuted':True,'injectedSuccessJava':False,'officialDesktopCoreJniUsed':True,'consoleTested':False,'javaGlfwVerified':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/glfw-java-runner-reference.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'cases':len(cases),'checks':checks,'report':str(target)}))
if __name__=='__main__':main()
