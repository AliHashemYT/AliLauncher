"""Real desktop JVM, production frame runner, and proof formatter failure checks."""
from datetime import datetime, timezone
import importlib.util, json, os, re, shutil, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
s = importlib.util.spec_from_file_location('b', ROOT/'native/libnio/build.py')
b = importlib.util.module_from_spec(s); s.loader.exec_module(b)

FIXTURE = r'''
#include <windows.h>
#include "java_frame_runner.h"
#include "../../openjdk/probe_sha256.h"
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int checks,markers;
static jlong (JNICALL *metric_fn)(JNIEnv*,jclass,jint);
static bool supplied_formatter_hardware_flag=false;
static int override_item=-1;
static int64_t override_value;
extern "C" int64_t ps4java_java_frame_metric(int item) {
 if(item==override_item)return override_value;
 if(item==0&&supplied_formatter_hardware_flag)return 1; // formatter unit case, never console proof
 return metric_fn?metric_fn(nullptr,nullptr,item):-ENODEV;
}
static void check(bool pass,const char* name){if(!pass){fprintf(stderr,"FAIL %s\n",name);exit(48);}++checks;}
static void trace(const char*){++markers;}
static bool proof_false(const Ps4LwjglJavaReport* r,int destroyed,char* out,size_t bytes) {
 return !ps4jvm_java_frame_format(r,destroyed,out,bytes)&&strstr(out,"\"videoOutPresented\":false");
}
int main(int argc,char** argv) {
 check(argc==7,"arguments");const char* scenario=argv[6];FILE* f=fopen(argv[2],"rb");check(f,"jar opened");
 Ps4ProbeSha256 hash;unsigned char buf[4096];size_t n;uint64_t bytes=0;
 while((n=fread(buf,1,sizeof(buf),f))){bytes+=n;hash.update(buf,n);}check(!ferror(f)&&!fclose(f),"jar read");char sha[65];hash.finish(sha);
 HMODULE dll=LoadLibraryA(argv[1]);check(dll,"real JVM loaded");
 auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(dll,"JNI_CreateJavaVM"));check(create,"create export");
 char cp[16000],lib[4096];check(snprintf(cp,sizeof(cp),"-Djava.class.path=%s",argv[3])<(int)sizeof(cp),"bounded classpath");
 check(snprintf(lib,sizeof(lib),"-Djava.library.path=%s",argv[4])<(int)sizeof(lib),"bounded library path");
 JavaVMOption opts[]={{cp,nullptr},{lib,nullptr},{const_cast<char*>("-Xcheck:jni"),nullptr},{const_cast<char*>("-Xmx128m"),nullptr},
 {const_cast<char*>("-Dos.name=Orbis"),nullptr},{const_cast<char*>("-Dos.arch=amd64"),nullptr},
 {const_cast<char*>("-Dorg.lwjgl.system.allocator=system"),nullptr},{const_cast<char*>("-Dorg.lwjgl.opengl.explicitInit=true"),nullptr},
 {const_cast<char*>("-Dps4java.frameHoldMillis=0"),nullptr}};
 JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;args.nOptions=9;args.options=opts;JavaVM* vm=nullptr;JNIEnv* env=nullptr;
 check(create(&vm,(void**)&env,&args)==0&&vm&&env,"real VM created");
 char provider[4096];check(snprintf(provider,sizeof(provider),"%s/lwjgl_glfw.dll",argv[4])<(int)sizeof(provider),"provider path");
 HMODULE frame=LoadLibraryA(provider);
 if(frame)metric_fn=reinterpret_cast<jlong(JNICALL*)(JNIEnv*,jclass,jint)>(GetProcAddress(frame,"Java_org_lwjgl_glfw_Ps4JavaFrame_metric"));
 if(strcmp(scenario,"missingnative")){
  check(frame&&metric_fn,"reference JNI metric export");
  auto api=env->FindClass("org/lwjgl/glfw/Ps4JavaFrame");check(api&&!env->ExceptionCheck(),"native lifecycle API initialized");
  auto driver=env->FindClass("JavaFrameSessionReference");check(driver&&!env->ExceptionCheck(),"supplied desktop source type");
  auto prepare=env->GetStaticMethodID(driver,"prepare","(I)I");check(prepare&&!env->ExceptionCheck(),"supplied source method");
  int mode=!strcmp(scenario,"timeout")?1:!strcmp(scenario,"submitfail")?2:!strcmp(scenario,"openfail")?3:0;
  check(env->CallStaticIntMethod(driver,prepare,mode)==0,"supplied source configured");check(!env->ExceptionCheck(),"source configuration exception check");
 }
 if(!strcmp(scenario,"sha"))sha[0]=sha[0]=='0'?'1':'0';if(!strcmp(scenario,"length"))++bytes;
 if(!strcmp(scenario,"pending")){auto cls=env->FindClass("java/lang/AssertionError");check(cls&&!env->ExceptionCheck(),"caller type");env->ThrowNew(cls,"caller-owned");}
 Ps4LwjglJavaReport r={};int code=ps4jvm_java_frame(env,!strcmp(scenario,"relative")?"relative.jar":argv[2],bytes,sha,&r,trace);
 const bool pass=!strcmp(scenario,"success"),partial=!strcmp(scenario,"timeout")||!strcmp(scenario,"submitfail");
 check((pass||partial)?code==0:code!=0,"expected result");char out[1800];
 if(pass||partial){
  check(r.stage==6&&r.input_verified==1&&r.frame_pushed==1&&r.frame_popped==1&&r.call_attempted==1&&r.call_returned==1,"actual Java frame worker");
  check(!r.exception_stage&&!r.exception_type[0]&&!r.exception_cleared&&markers==3,"clean JNI frames");
  check(pass?r.result==31:r.result>=0&&r.result<31,"actual complete or partial Java result");
  check(proof_false(&r,0,out,sizeof(out)),"no proof before destroy");
  check(proof_false(&r,1,out,sizeof(out)),"supplied PC kernel never console proof");
  check(strstr(out,"\"hardwareSource\":false")&&strstr(out,"\"nativePlay\":false")&&strstr(out,"\"completeLwjglRuntime\":false"),"honest PC and compatibility scope");
  if(partial){check(ps4java_java_frame_metric(5)>0,"presentation failure recorded");}
  else {
   check(ps4java_java_frame_metric(4)==4&&ps4java_java_frame_metric(100)==4&&ps4java_java_frame_metric(101)==0,"four acknowledged frames");
   supplied_formatter_hardware_flag=true;
   check(!ps4jvm_java_frame_format(&r,1,out,sizeof(out))&&strstr(out,"\"videoOutPresented\":true"),"formatter positive unit case only");
   auto refuse=[&](Ps4LwjglJavaReport x){check(proof_false(&x,1,out,sizeof(out)),"partial or malformed JNI proof rejected");};
   auto x=r;x.code=1;refuse(x);x=r;x.stage=5;refuse(x);x=r;x.result=30;refuse(x);
   const int values[]={0,2,-1};
   for(int value:values){x=r;x.input_verified=value;refuse(x);x=r;x.frame_pushed=value;refuse(x);x=r;x.frame_popped=value;refuse(x);x=r;x.call_attempted=value;refuse(x);x=r;x.call_returned=value;refuse(x);}
   const int exceptions[]={1,2,-1};for(int value:exceptions){x=r;x.exception_stage=value;refuse(x);x=r;x.exception_cleared=value;refuse(x);}
   x=r;strcpy(x.exception_type,"java.lang.Error");refuse(x);
   check(proof_false(&r,2,out,sizeof(out))&&proof_false(&r,-1,out,sizeof(out)),"nonboolean destruction rejected");
   const struct Mutation {int item;int64_t value;} mutations[]={
    {0,0},{0,2},{0,-1},{1,0},{1,2},{1,-1},{2,EIO},{3,EIO},{4,3},{4,10001},
    {5,1},{5,-1},{6,EIO},{7,1},{8,-1},{100,3},{100,5},{101,1},{101,-1},
    {102,4},{102,LLONG_MAX},{103,-1},{103,2},{104,0},{104,1921},{105,0},{105,1081},
    {106,1279},{106,8193},{107,0},{107,-1}};
   for(auto mutation:mutations){override_item=mutation.item;override_value=mutation.value;check(proof_false(&r,1,out,sizeof(out)),"malformed frame metric rejected");override_item=-1;}
   x=r;strcpy(x.exception_type,"bad\"json");check(ps4jvm_java_frame_format(&x,1,out,sizeof(out))==EINVAL,"malformed exception rejected");
   x=r;memset(x.exception_type,'A',sizeof(x.exception_type));check(ps4jvm_java_frame_format(&x,1,out,sizeof(out))==EINVAL,"unterminated exception rejected");
   x=r;x.jar_sha256[3]='G';check(ps4jvm_java_frame_format(&x,1,out,sizeof(out))==EINVAL,"malformed digest rejected");
   x=r;x.jar_sha256[64]='x';check(ps4jvm_java_frame_format(&x,1,out,sizeof(out))==EINVAL,"unterminated digest rejected");
   x=r;x.jar_bytes=0;check(ps4jvm_java_frame_format(&x,1,out,sizeof(out))==EINVAL,"empty jar rejected");
   x=r;x.jar_bytes=1048577;check(ps4jvm_java_frame_format(&x,1,out,sizeof(out))==EINVAL,"oversized jar rejected");
   check(ps4jvm_java_frame_format(&r,1,out,8)==ERANGE&&!out[0],"short output cleared");
   check(ps4jvm_java_frame_format(nullptr,1,out,sizeof(out))==EINVAL&&!out[0],"null report cleared");
   check(ps4jvm_java_frame_format(&r,1,nullptr,8)==EINVAL,"null output rejected");
   check(ps4jvm_java_frame_format(&r,1,out,0)==EINVAL,"empty output rejected");
   struct Guard {unsigned a;char out[1800];unsigned z;} g={0x12345678,{},0x87654321};
   check(!ps4jvm_java_frame_format(&r,1,g.out,sizeof(g.out))&&g.a==0x12345678&&g.z==0x87654321,"format canaries");
   supplied_formatter_hardware_flag=false;
  }
 }else if(!strcmp(scenario,"pending")){check(code==EBUSY&&env->ExceptionCheck()&&!r.frame_pushed&&!markers,"caller exception preserved");env->ExceptionClear();}
 else if(!strcmp(scenario,"sha")||!strcmp(scenario,"length")||!strcmp(scenario,"relative"))check(!r.call_attempted&&!r.frame_pushed&&!markers,"invalid input never invokes Java");
 else check(r.frame_pushed&&r.frame_popped&&r.exception_stage&&r.exception_cleared&&r.exception_type[0],"Java failure cleared and reported");
 check(!env->ExceptionCheck(),"no residual exception");check(vm->DestroyJavaVM()==0,"real VM destruction");
 if(pass||partial)check(proof_false(&r,1,out,sizeof(out)),"PC source stays unverified after VM destruction");
 printf("JAVA_FRAME_RUNNER_PASS %s checks=%d result=%d create=0 destroy=0\n",scenario,checks,r.result);return 0;
}
'''

def main():
    out = Path('D:/PS4-Java-Builds/java-frame-runner-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True); inputs={}; commands=[]; env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH']
    env['GALLIUM_DRIVER']='softpipe';env['LIBGL_ALWAYS_SOFTWARE']='true'
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting reference binding '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('Java frame JNI reference failed '+str(log))
        return p.stdout
    bind(__file__);here=Path(__file__).parent
    runner=read(ROOT/'artifacts/glfw-java-frame-runner-build.json');desktop=read(ROOT/'artifacts/glfw-java-frame-session-reference.json')
    java=read(ROOT/'artifacts/glfw-java-port-build.json');glfw=read(ROOT/'artifacts/glfw-java-runner-build.json')
    for report in (runner,desktop):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    fixture=out/'fixture.cpp';fixture.write_text(FIXTURE);bind(fixture);exe=out/'fixture.exe'
    run([b.LLVM/'clang++.exe','-std=c++17','-O2','-I',here,'-I',ROOT/'native/lwjgl/glfw','-I',b.JDK/'include','-I',b.JDK/'include/win32',runner['source']['path'],runner['formatSource']['path'],fixture,'-o',exe],'compile-real-jni-fixture');bind(exe)
    wrong=out/'wrong-origin.jar';shutil.copyfile(runner['fixtureJar']['path'],wrong);bind(wrong)
    absent=out/'missing-native';absent.mkdir()
    for name in ('lwjgl.dll','lwjgl_opengl.dll'):
        old=Path(desktop['outputDirectory'])/name;bind(old);shutil.copyfile(old,absent/name);bind(absent/name)
    cases=['success','sha','length','relative','pending','wrongorigin','missingnative','timeout','submitfail','openfail'];checks=0;results={}
    for case in cases:
        cp=os.pathsep.join((str(Path(desktop['outputDirectory'])/'reference-classes'),java['coreJar']['path'],java['glJar']['path'],glfw['fixtureJar']['path'],str(wrong) if case=='wrongorigin' else runner['fixtureJar']['path']))
        output=run([exe,b.JDK/'bin/server/jvm.dll',Path(runner['fixtureJar']['path']).as_posix(),cp,str(absent) if case=='missingnative' else desktop['outputDirectory'],'unused',case],'execute-'+case)
        match=re.search(r'JAVA_FRAME_RUNNER_PASS '+case+r' checks=(\d+) result=(-?\d+) create=0 destroy=0',output)
        if not match or (case=='success' and int(match[2])!=31):raise ValueError('Actual Java frame JNI result missing')
        checks+=int(match[1]);results[case]={'checks':int(match[1]),'actualResult':int(match[2])}
    bind(b.JDK/'bin/server/jvm.dll')
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_jni_java_frame_runner','buildReport':b.binding(ROOT/'artifacts/glfw-java-frame-runner-build.json'),
        'inputs':list(inputs.values()),'commands':commands,'casesPassed':len(cases),'checks':checks,'cases':results,
        'actualResult':31,'actualCreateCode':0,'actualDestroyCode':0,'realJniRunnerExecuted':True,'productionJavaFrameWorkerExecuted':True,'actualJavaRenderCallsExecuted':True,
        'injectedSuccessJava':False,'suppliedVideoOutKernel':True,'formatterPositiveCaseUsesSuppliedHardwareFlag':True,
        'consoleTested':False,'videoOutPresented':False,'completeLwjglRuntime':False,'nativePlay':False}
    data=json.dumps(report,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/glfw-java-frame-runner-reference.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'cases':len(cases),'checks':checks,'report':str(target)}))
if __name__=='__main__':main()
