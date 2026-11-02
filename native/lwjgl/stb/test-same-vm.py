"""Verify frame then STB workers in one real desktop VM using the new core JAR."""
from datetime import datetime,timezone
import importlib.util,json,os,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
FIXTURE=r'''
#include <windows.h>
#include "stb_runner.h"
#include "java_frame_runner.h"
#include "../../openjdk/probe_sha256.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int checks,frame_marks,stb_marks;
static void check(bool pass,const char* name){if(!pass){fprintf(stderr,"FAIL %s\n",name);exit(49);}++checks;}
static void frame_trace(const char*){++frame_marks;}
static void stb_trace(const char*){++stb_marks;}
static void identity(const char* path,uint64_t* bytes,char* sha){
 FILE* f=fopen(path,"rb");check(f,"fixture opened");Ps4ProbeSha256 hash;unsigned char data[4096];size_t size;*bytes=0;
 while((size=fread(data,1,sizeof(data),f))){*bytes+=size;hash.update(data,size);}check(!ferror(f)&&!fclose(f),"fixture read");hash.finish(sha);
}
int main(int argc,char** argv){
 check(argc==6,"arguments");uint64_t frame_bytes,stb_bytes;char frame_sha[65],stb_sha[65];
 identity(argv[4],&frame_bytes,frame_sha);identity(argv[5],&stb_bytes,stb_sha);
 HMODULE dll=LoadLibraryA(argv[1]);check(dll,"real JVM loaded");
 auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(dll,"JNI_CreateJavaVM"));check(create,"create export");
 char cp[18000],lib[4096];check(snprintf(cp,sizeof(cp),"-Djava.class.path=%s",argv[2])<(int)sizeof(cp),"bounded classpath");
 check(snprintf(lib,sizeof(lib),"-Djava.library.path=%s",argv[3])<(int)sizeof(lib),"bounded library path");
 JavaVMOption options[]={{cp,nullptr},{lib,nullptr},{const_cast<char*>("-Xcheck:jni"),nullptr},{const_cast<char*>("-Xmx128m"),nullptr},
 {const_cast<char*>("-Dos.name=Orbis"),nullptr},{const_cast<char*>("-Dos.arch=amd64"),nullptr},
 {const_cast<char*>("-Dorg.lwjgl.system.allocator=system"),nullptr},{const_cast<char*>("-Dorg.lwjgl.opengl.explicitInit=true"),nullptr},
 {const_cast<char*>("-Dps4java.frameHoldMillis=0"),nullptr}};
 JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;args.nOptions=9;args.options=options;JavaVM* vm=nullptr;JNIEnv* env=nullptr;
 int created=create(&vm,(void**)&env,&args);check(created==0&&vm&&env,"real VM creation");
 auto api=env->FindClass("org/lwjgl/glfw/Ps4JavaFrame");check(api&&!env->ExceptionCheck(),"frame API loaded");
 auto driver=env->FindClass("JavaFrameSessionReference");check(driver&&!env->ExceptionCheck(),"explicit desktop kernel type");
 auto prepare=env->GetStaticMethodID(driver,"prepare","(I)I");check(prepare&&!env->ExceptionCheck(),"desktop source setup method");
 check(env->CallStaticIntMethod(driver,prepare,0)==0,"desktop kernel configured");check(!env->ExceptionCheck(),"desktop setup exception status");
 Ps4LwjglJavaReport frame={},stb={};check(ps4jvm_java_frame(env,argv[4],frame_bytes,frame_sha,&frame,frame_trace)==0,"actual frame runner");
 check(frame.stage==6&&frame.result==31&&frame.input_verified==1&&frame.frame_pushed==1&&frame.frame_popped==1&&frame.call_attempted==1&&frame.call_returned==1,"actual complete frame worker");
 check(!frame.exception_stage&&!frame.exception_cleared&&!frame.exception_type[0]&&frame_marks==3&&!env->ExceptionCheck(),"clean frame JNI state");
 auto metric=env->GetStaticMethodID(api,"metric","(I)J");check(metric&&!env->ExceptionCheck(),"frame native metric method");
 const struct Expected {int item;jlong value;} expected[]={{0,0},{1,1},{2,0},{3,0},{4,4},{5,0},{6,0},{7,0},{100,4},{101,0},{102,5},{103,0}};
 for(auto value:expected){check(env->CallStaticLongMethod(api,metric,value.item)==value.value,"frame consumer metrics");check(!env->ExceptionCheck(),"metric exception status");}
 check(ps4jvm_java_stb(env,argv[5],stb_bytes,stb_sha,&stb,stb_trace)==0,"actual STB runner after frame");
 check(stb.stage==6&&stb.result==255&&stb.input_verified==1&&stb.frame_pushed==1&&stb.frame_popped==1&&stb.call_attempted==1&&stb.call_returned==1,"actual complete STB worker");
 check(!stb.exception_stage&&!stb.exception_cleared&&!stb.exception_type[0]&&stb_marks==3&&!env->ExceptionCheck(),"clean STB JNI state");
 auto source=env->FindClass("org/lwjgl/stb/Ps4JavaSTBSession");check(source&&!env->ExceptionCheck(),"STB session type");
 auto count=env->GetStaticMethodID(source,"checks","()I");check(count&&!env->ExceptionCheck(),"STB Java check method");
 int image_checks=env->CallStaticIntMethod(source,count);check(image_checks>=300,"actual image checks");check(!env->ExceptionCheck(),"image check exception status");
 int destroyed=vm->DestroyJavaVM();check(destroyed==0,"real VM destruction");
 char output[1500];check(!ps4jvm_java_stb_format(&stb,1,output,sizeof(output))&&strstr(output,"\"javaStbVerified\":true")&&strstr(output,"\"nativePlay\":false"),"bounded STB reference scope");
 printf("STB_SAME_VM_PASS frame=%d stb=%d checks=%d imageChecks=%d create=%d destroy=%d\n",frame.result,stb.result,checks,image_checks,created,destroyed);
 return 0;
}
'''

def main():
    out=Path('D:/PS4-Java-Builds/stb-same-vm-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH'];env['GALLIUM_DRIVER']='softpipe';env['LIBGL_ALWAYS_SOFTWARE']='true'
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting same-VM binding '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('Same-VM STB integration failed '+str(log))
        return p.stdout
    bind(__file__);here=Path(__file__).parent;frame=read(ROOT/'artifacts/glfw-java-frame-runner-build.json');frame_ref=read(ROOT/'artifacts/glfw-java-frame-session-reference.json')
    stb=read(ROOT/'artifacts/stb-java-runner-build.json');stb_ref=read(ROOT/'artifacts/stb-java-reference.json');glfw=read(ROOT/'artifacts/glfw-java-runner-build.json');gl=read(ROOT/'artifacts/glfw-java-port-build.json')
    for report in (frame,frame_ref,stb,stb_ref):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    for report,names in [(frame_ref,('lwjgl.dll','lwjgl_opengl.dll','lwjgl_glfw.dll')),(stb_ref,('lwjgl_stb.dll',))]:
        for name in names:
            source=Path(report['outputDirectory'])/name;bind(source);shutil.copyfile(source,out/name);bind(out/name)
    fixture=out/'fixture.cpp';fixture.write_text(FIXTURE);bind(fixture);exe=out/'fixture.exe'
    run([b.LLVM/'clang++.exe','-std=c++17','-O2','-I',here,'-I',ROOT/'native/lwjgl/glfw','-I',ROOT/'native/lwjgl/glfw/devices',
        '-I',b.JDK/'include','-I',b.JDK/'include/win32',frame['source']['path'],stb['source']['path'],stb['formatSource']['path'],fixture,'-o',exe],'compile-same-vm-fixture');bind(exe)
    cp=os.pathsep.join((str(Path(frame_ref['outputDirectory'])/'reference-classes'),stb_ref['coreJar']['path'],gl['glJar']['path'],glfw['fixtureJar']['path'],frame['fixtureJar']['path'],stb_ref['stbJar']['path'],stb['fixtureJar']['path']))
    output=run([exe,b.JDK/'bin/server/jvm.dll',cp,out,Path(frame['fixtureJar']['path']).as_posix(),Path(stb['fixtureJar']['path']).as_posix()],'execute-same-vm')
    import re
    match=re.search(r'STB_SAME_VM_PASS frame=31 stb=255 checks=(\d+) imageChecks=(\d+) create=0 destroy=0',output)
    if not match:raise ValueError('Actual frame+STB same-VM result missing')
    bind(b.JDK/'bin/server/jvm.dll');bind(ROOT/'.deps/mesa-25.0.7/x64/osmesa.dll')
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_same_vm_frame_and_stb','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'frameBuild':b.binding(ROOT/'artifacts/glfw-java-frame-runner-build.json'),'stbBuild':b.binding(ROOT/'artifacts/stb-java-runner-build.json'),
        'coreJar':stb_ref['coreJar'],'stbJar':stb_ref['stbJar'],'fixtureJar':stb['fixtureJar'],'frameFixtureJar':frame['fixtureJar'],
        'actualFrameResult':31,'actualStbResult':255,'actualCreateCode':0,'actualDestroyCode':0,'checks':int(match[1]),'actualJavaImageChecks':int(match[2]),
        'oneVm':True,'realJniRunnersExecuted':True,'frameThenStbWorkersExecuted':True,'newCoreJarExecuted':True,'nativeCleanupVerified':True,'injectedSuccessJava':False,
        'suppliedVideoOutKernel':True,'consoleTested':False,'videoOutPresented':False,'javaStbVerified':False,'completeLwjglRuntime':False,'nativePlay':False}
    data=json.dumps(report,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/stb-same-vm-reference.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'checks':report['checks'],'frame':31,'stb':255,'report':str(target)}))
if __name__=='__main__':main()
