"""Real desktop VM/core JNI tests, including the production typed OnLoad hook."""
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
BRIDGE=r'''
#include "java_runner.h"
extern "C" jint JNICALL JNI_OnLoad_lwjgl(JavaVM*,void*);
extern "C" void JNICALL JNI_OnUnload_lwjgl(JavaVM*,void*);
extern "C" JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM* vm,void* arg){jint code=JNI_OnLoad_lwjgl(vm,arg);return code>=JNI_VERSION_1_8?code:JNI_ERR;}
extern "C" JNIEXPORT void JNICALL JNI_OnUnload(JavaVM* vm,void* arg){JNI_OnUnload_lwjgl(vm,arg);}
extern "C" __declspec(dllexport) Ps4LwjglHookReport* lwjgl_reference_hook(){return &ps4jvm_lwjgl_hook_report;}
'''
FIXTURE=r'''
#include <windows.h>
#include "java_runner.h"
#include "../../openjdk/probe_sha256.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int checks,markers;
static void check(bool value,const char* name){if(!value){fprintf(stderr,"FAIL %s\n",name);exit(40);}++checks;}
static void trace(const char*){++markers;}
int main(int argc,char** argv){
 check(argc==7,"arguments");const char* scenario=argv[6];
 // Keep the rejected legacy DLL mapped so its actual hook result can be read.
 HMODULE held=nullptr;if(!strcmp(scenario,"builtinminimum")){held=LoadLibraryA(argv[5]);check(held,"legacy DLL retained for failure evidence");}
 FILE* file=fopen(argv[2],"rb");check(file,"jar opened");unsigned char buffer[4096];size_t count;uint64_t bytes=0;
 Ps4ProbeSha256 hash;while((count=fread(buffer,1,sizeof(buffer),file))){bytes+=count;hash.update(buffer,count);}
 check(!ferror(file)&&!fclose(file),"jar read");char sha[65];hash.finish(sha);
 HMODULE jvm=LoadLibraryA(argv[1]);check(jvm,"actual JVM loaded");
 auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(jvm,"JNI_CreateJavaVM"));check(create,"VM export");
 char cp[4096],lib[4096];check(snprintf(cp,sizeof(cp),"-Djava.class.path=%s",argv[3])<sizeof(cp),"bounded classpath");
 check(snprintf(lib,sizeof(lib),"-Djava.library.path=%s",argv[4])<sizeof(lib),"bounded library path");
 JavaVMOption options[]={{cp,nullptr},{lib,nullptr},{const_cast<char*>("-Xcheck:jni"),nullptr},
  {const_cast<char*>(!strcmp(scenario,"platform")?"-Dos.name=Windows 10":"-Dos.name=Orbis"),nullptr},
  {const_cast<char*>("-Dos.arch=amd64"),nullptr},{const_cast<char*>(!strcmp(scenario,"allocator")?"-Dorg.lwjgl.system.allocator=missing.Allocator":"-Dorg.lwjgl.system.allocator=system"),nullptr}};
 JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;args.nOptions=6;args.options=options;
 JavaVM* vm=nullptr;JNIEnv* env=nullptr;check(create(&vm,(void**)&env,&args)==0&&vm&&env,"VM created");
 if(!strcmp(scenario,"sha"))sha[0]=sha[0]=='0'?'1':'0';if(!strcmp(scenario,"length"))++bytes;
 if(!strcmp(scenario,"pending")){auto cls=env->FindClass("java/lang/AssertionError");check(cls&&!env->ExceptionCheck(),"exception class");env->ThrowNew(cls,"caller-owned");}
 Ps4LwjglJavaReport r={};int code=ps4jvm_lwjgl_java(env,!strcmp(scenario,"relative")?"relative.jar":argv[2],bytes,sha,&r,trace);
 bool success=!strcmp(scenario,"success");check(success?code==0:code!=0,"expected outcome");
 Ps4LwjglHookReport hook={};
 HMODULE library=GetModuleHandleA(argv[5]);
 if(library){auto get=reinterpret_cast<Ps4LwjglHookReport*(*)()>(GetProcAddress(library,"lwjgl_reference_hook"));check(get,"hook export");hook=*get();}
 char output[1500];
 if(success){
  check(r.stage==6&&r.result==255&&r.input_verified&&r.frame_pushed&&r.frame_popped&&r.call_attempted&&r.call_returned,"actual unchanged Java memory methods");
  check(!r.exception_stage&&!r.exception_cleared&&!r.exception_type[0]&&markers==3,"clean JNI execution");
  check(hook.load_calls==1&&hook.env_code==JNI_OK&&hook.env_valid&&hook.load_returned&&hook.load_code==JNI_VERSION_1_8&&hook.upstream_code==JNI_VERSION_1_6,"actual typed hook forwarded real VM to upstream initialization");
  check(!ps4jvm_lwjgl_java_format(&r,&hook,0,output,sizeof(output))&&strstr(output,"\"javaLwjglCoreVerified\":false"),"no success before destruction");
  auto reject=[&](Ps4LwjglJavaReport wrong){check(!ps4jvm_lwjgl_java_format(&wrong,&hook,1,output,sizeof(output))&&strstr(output,"\"javaLwjglCoreVerified\":false"),"partial proof rejected");};
  auto wrong=r;wrong.code=1;reject(wrong);wrong=r;wrong.stage=5;reject(wrong);wrong=r;wrong.result=254;reject(wrong);
  wrong=r;wrong.exception_stage=5;reject(wrong);wrong=r;wrong.exception_cleared=1;reject(wrong);wrong=r;wrong.frame_popped=0;reject(wrong);
  wrong=r;wrong.frame_pushed=0;reject(wrong);wrong=r;wrong.input_verified=0;reject(wrong);wrong=r;wrong.call_attempted=0;reject(wrong);wrong=r;wrong.call_returned=0;reject(wrong);
  wrong=r;strcpy(wrong.exception_type,"java.lang.AssertionError");reject(wrong);wrong=r;strcpy(wrong.exception_type,"bad\"json");
  check(ps4jvm_lwjgl_java_format(&wrong,&hook,1,output,sizeof(output))==EINVAL,"malformed exception rejected");
  auto reject_hook=[&](Ps4LwjglHookReport h){check(!ps4jvm_lwjgl_java_format(&r,&h,1,output,sizeof(output))&&strstr(output,"\"javaLwjglCoreVerified\":false"),"partial hook rejected");};
  auto h=hook;h.load_calls=0;reject_hook(h);h=hook;h.load_calls=2;reject_hook(h);h=hook;h.env_code=JNI_ERR;reject_hook(h);
  h=hook;h.env_valid=0;reject_hook(h);h=hook;h.load_returned=0;reject_hook(h);h=hook;h.load_code=JNI_ERR;reject_hook(h);h=hook;h.upstream_code=0;reject_hook(h);h=hook;h.upstream_code=JNI_ERR;reject_hook(h);
  check(ps4jvm_lwjgl_java_format(&r,&hook,1,output,8)==ERANGE&&!output[0],"short buffer cleared");
  struct Guard{unsigned a;char text[1500];unsigned z;}g={0x12345678,{},0x87654321};
  check(!ps4jvm_lwjgl_java_format(&r,&hook,1,g.text,sizeof(g.text))&&g.a==0x12345678&&g.z==0x87654321,"formatter canaries");
  Ps4LwjglJavaReport again={};check(!ps4jvm_lwjgl_java(env,argv[2],bytes,sha,&again,trace)&&again.result==255,"repeat system class load valid");
 }else if(!strcmp(scenario,"pending")){
  check(code==EBUSY&&env->ExceptionCheck()&&!r.frame_pushed&&!markers,"caller exception preserved");env->ExceptionClear();
 }else if(!strcmp(scenario,"sha")||!strcmp(scenario,"length")||!strcmp(scenario,"relative")){
  check(!r.call_attempted&&!r.frame_pushed&&!markers&&!library,"invalid inputs do not initialize JNI library");
 }else{
  check(r.exception_stage&&r.exception_cleared&&r.frame_pushed&&r.frame_popped,"failure cleaned JNI exception/frame");
  check(r.exception_type[0],"bounded exception type captured");
  if(!strcmp(scenario,"builtinminimum"))check(hook.load_calls==1&&hook.load_code==JNI_VERSION_1_6&&r.exception_stage==5,"original built-in JNI minimum failure reproduced");
 }
 check(!env->ExceptionCheck(),"no residual exception");check(vm->DestroyJavaVM()==JNI_OK,"real VM destruction");
 if(success)check(!ps4jvm_lwjgl_java_format(&r,&hook,1,output,sizeof(output))&&strstr(output,"\"javaLwjglCoreVerified\":true"),"evidence after real VM destruction");
 if(held)check(FreeLibrary(held)!=0,"legacy DLL reference released");
 printf("LWJGL_RUNNER_PASS %s checks=%d create=0 destroy=0\n",scenario,checks);return 0;
}
'''
def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-java-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('Reference failed: '+str(log))
        return p.stdout
    bind(__file__);build=read(ROOT/'artifacts/lwjgl-java-runner-build-1.33.json');native=read(ROOT/'artifacts/lwjgl-native-build.json')
    for row in build['inputs']:bind(row['path'],row['sha256'])
    # Recompile only upstream common_tools with renamed hooks. Other desktop JNI units stay byte-identical.
    common=out/'common_tools.o';cmd=list(next(row['command'] for row in native['commands'] if row['name']=='host-compile-common_tools'))
    cmd[cmd.index('-o')+1]=str(common);cmd[1:1]=['-DJNI_OnLoad=ps4jvm_lwjgl_core_onload','-DJNI_OnUnload=ps4jvm_lwjgl_core_onunload'];run(cmd,'compile-native-common-tools');bind(common)
    bridge=out/'bridge.cpp';bridge.write_text(BRIDGE);bind(bridge);hook=out/'hook.o';bridge_obj=out/'bridge.o'
    flags=['-std=c++17','-O2','-I',ROOT/'native/lwjgl/v133','-I',b.JDK/'include','-I',b.JDK/'include/win32']
    for src,obj in ((ROOT/'native/lwjgl/v133/builtin_hook.cpp',hook),(bridge,bridge_obj)):
        bind(src);run([b.LLVM/'clang++.exe',*flags,'-c',src,'-o',obj],'compile-'+obj.stem);bind(obj)
    link=list(next(row['command'] for row in native['commands'] if row['name']=='host-link-core'));link[0]=str(b.LLVM/'clang++.exe')
    old_common=str(ROOT/'build/lwjgl-ps4/host-reference/common_tools.o');link[link.index(old_common)]=str(common)
    library=out/'lwjgl.dll';link[link.index('-o')+1]=str(library);link[link.index('-o'):link.index('-o')]=[str(hook),str(bridge_obj)]
    for value in link:
        if Path(value).is_file():bind(value)
    run(link,'link-real-core');bind(library)
    # Reproduce 1.32: unchanged old adapter returns upstream JNI 1.6, rejected
    # by the same minimum-version rule as pinned NativeLibraries.c.
    legacy=out/'legacy';legacy.mkdir();old_hook=ROOT/'native/lwjgl/builtin_hook.cpp';bind(old_hook)
    legacy_source=out/'legacy_hook.cpp';legacy_source.write_bytes(old_hook.read_bytes());bind(legacy_source)
    legacy_obj=out/'legacy_hook.o';run([b.LLVM/'clang++.exe',*flags,'-c',legacy_source,'-o',legacy_obj],'compile-original-hook');bind(legacy_obj)
    old_link=list(link);old_link[old_link.index(str(hook))]=str(legacy_obj);old_link[old_link.index('-o')+1]=str(legacy/'lwjgl.dll')
    run(old_link,'link-original-hook');bind(legacy/'lwjgl.dll')
    fixture=out/'fixture.cpp';fixture.write_text(FIXTURE);bind(fixture);exe=out/'fixture.exe'
    run([b.LLVM/'clang++.exe',*flags,build['source']['path'],fixture,'-o',exe],'compile-jni-fixture');bind(exe);bind(b.JDK/'bin/server/jvm.dll')
    jar=Path(build['fixtureJar']['path']);wrong=out/'wrong-origin.jar';wrong.write_bytes(jar.read_bytes());bind(wrong)
    malformed=out/'malformed.jar';malformed.write_bytes(b'not a jar');bind(malformed)
    cases=['success','sha','length','relative','pending','offclasspath','wrongorigin','malformed','platform','allocator','missingnative','builtinminimum'];checks=0
    for name in cases:
        input_jar=malformed if name=='malformed' else jar
        cp=out/'absent.jar' if name=='offclasspath' else wrong if name=='wrongorigin' else input_jar
        libpath=out/'absent' if name=='missingnative' else legacy if name=='builtinminimum' else out
        text=run([exe,b.JDK/'bin/server/jvm.dll',input_jar.as_posix(),cp.as_posix(),libpath.as_posix(),(libpath/'lwjgl.dll').as_posix(),name],'execute-'+name)
        match=re.search(r'LWJGL_RUNNER_PASS '+name+r' checks=(\d+) create=0 destroy=0',text)
        if not match:raise ValueError('Outcome missing: '+name)
        checks+=int(match[1])
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_jni_lwjgl_runner','buildReport':b.binding(ROOT/'artifacts/lwjgl-java-runner-build-1.33.json'),
        'inputs':list(inputs.values()),'commands':commands,'casesPassed':len(cases),'checks':checks,'actualDesktopJniExecuted':True,
        'originalProductionJavaExecuted':True,'injectedSuccessJava':False,'productionTypedOnLoadExecutedWithRealVm':True,'originalBuiltinVersionFailureReproduced':True,
        'expectedResult':255,'actualCreateCode':0,'actualDestroyCode':0,'partialProofRejected':True,
        'exceptionAndFrameCleanupVerified':True,'callerPendingExceptionPreserved':True,'consoleTested':False,'javaLwjglCoreVerified':False,'nativePlay':False,
        'scope':'Windows Java 17 executes the production JNI runner and actual LWJGL core classes/wrappers. Desktop bridge calls the unchanged production typed hook and renamed upstream initializer. PS4 execution pending.'}
    target=ROOT/'artifacts/lwjgl-java-runner-reference-1.33.json';target.write_text(json.dumps(report,indent=2)+'\n');(out/'reference-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'cases':len(cases),'checks':checks,'report':str(target)}))
if __name__=='__main__':main()
