"""Execute the production runner using real desktop JNI and explicit Java fixtures."""
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import subprocess

spec=importlib.util.spec_from_file_location('nio_builder',Path(__file__).with_name('build.py'))
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
FIXTURE=r'''
#include <windows.h>
#include "metadata_runner.h"
#include "../openjdk/probe_sha256.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int checks,markers;
static void check(bool value,const char* label) {
 if(!value){fprintf(stderr,"FAIL %s\n",label);exit(40);}++checks;
}
static void trace(const char*){++markers;}
int main(int argc,char** argv) {
 check(argc==4,"arguments");const char* scenario=argv[3];
 FILE* f=fopen(argv[2],"rb");check(f,"bytecode fixture opened");
 unsigned char data[65536]={};size_t length=fread(data,1,sizeof(data),f);check(!ferror(f)&&fclose(f)==0,"bytecode read");
 Ps4ProbeSha256 hash;char digest[65];hash.update(data,length);hash.finish(digest);
 HMODULE library=LoadLibraryA(argv[1]);check(library,"actual JVM loaded");
 auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(library,"JNI_CreateJavaVM"));check(create,"real VM export");
 JavaVMOption options[]={ {const_cast<char*>("-Dsun.nio.fs.chdirAllowed=true"),nullptr},
     {const_cast<char*>("-Duser.dir=C:/"),nullptr},{const_cast<char*>("-Xcheck:jni"),nullptr} };
 JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;args.nOptions=3;args.options=options;
 JavaVM* vm=nullptr;JNIEnv* env=nullptr;check(create(&vm,(void**)&env,&args)==0&&vm&&env,"actual VM creation");
 Ps4NioJavaReport r={};const char *a="/first.bin",*c="/second.bin",*expected=digest;int64_t n=8193;
 if(!strcmp(scenario,"sha"))digest[0]=digest[0]=='0'?'1':'0';
 if(!strcmp(scenario,"digest"))expected="short";
 if(!strcmp(scenario,"magic"))data[0]=0;
 if(!strcmp(scenario,"version"))data[7]=62;
 if(!strcmp(scenario,"magic")||!strcmp(scenario,"version")) {
  Ps4ProbeSha256 changed;changed.update(data,length);changed.finish(digest);
 }
 if(!strcmp(scenario,"length"))length=7;
 if(!strcmp(scenario,"oversize"))length=65537;
 if(!strcmp(scenario,"zero"))n=0;
 if(!strcmp(scenario,"relative"))a="first.bin";
 if(!strcmp(scenario,"same"))c=a;
 if(!strcmp(scenario,"pending"))env->ThrowNew(env->FindClass("java/lang/AssertionError"),"retained caller exception");
 int code=ps4jvm_nio_java_metadata(!strcmp(scenario,"noenv")?nullptr:env,data,length,expected,a,c,n,4097,
     !strcmp(scenario,"noreport")?nullptr:&r,trace);
 bool success=!strcmp(scenario,"success");
 check(success?code==0:code!=0,"expected outcome");
 if(success) {
  check(r.result==63&&r.stage==7&&r.attempted&&r.returned,"real JNI invocation mask");
  check(r.frame_pushed&&r.frame_popped&&!r.exception_stage,"frame success cleanup");
  check(markers==3,"actual invocation stage traces");
  char output[1024];check(!ps4jvm_nio_java_format(&r,0,output,sizeof(output))&&strstr(output,"\"javaNioMetadataVerified\":false"),"no proof before destroy");
  // The formatter's destroyed argument is an injected proof state here, not hardware evidence.
  check(!ps4jvm_nio_java_format(&r,1,output,sizeof(output))&&strstr(output,"\"javaNioMetadataVerified\":true"),"formatter complete fixture state");
  auto reject=[&](Ps4NioJavaReport broken){check(!ps4jvm_nio_java_format(&broken,1,output,sizeof(output))&&
    strstr(output,"\"javaNioMetadataVerified\":false"),"partial proof rejected");};
  Ps4NioJavaReport broken=r;broken.input_verified=0;reject(broken);
  broken=r;broken.attempted=0;reject(broken);broken=r;broken.returned=0;reject(broken);
  broken=r;broken.result=62;reject(broken);broken=r;broken.code=1;reject(broken);
  broken=r;broken.frame_pushed=0;reject(broken);broken=r;broken.frame_popped=0;reject(broken);
  broken=r;broken.exception_stage=6;reject(broken);broken=r;broken.exception_cleared=1;reject(broken);
  broken=r;broken.stage=6;reject(broken);
  check(ps4jvm_nio_java_format(&r,1,output,8)==ERANGE&&output[0]==0,"short output discarded");
  check(ps4jvm_nio_java_format(&r,1,nullptr,0)==EINVAL,"null output refused");
  check(ps4jvm_nio_java_format(nullptr,1,output,sizeof(output))==EINVAL&&output[0]==0,"null report refused");
  // Defining the same named class again must be reported, cleared, and locally cleaned up.
  Ps4NioJavaReport again={};check(ps4jvm_nio_java_metadata(env,data,length,expected,a,c,n,4097,&again,trace)!=0&&
    again.exception_stage==3&&again.exception_cleared&&again.frame_popped&&!again.attempted,"duplicate class failure cleanup");
 } else if(!strcmp(scenario,"pending")) {
  check(code==EBUSY&&env->ExceptionCheck()&&!r.frame_pushed&&!markers,"caller's pending exception preserved");env->ExceptionClear();
 } else if(!strcmp(scenario,"throw")||!strcmp(scenario,"production")) {
  check(r.exception_stage==6&&r.exception_cleared&&r.attempted&&r.returned&&r.frame_popped,"Java exception surfaced and cleaned");
 } else if(!strcmp(scenario,"missingmethod")) {
  check(r.exception_stage==4&&r.exception_cleared&&r.frame_popped&&!r.attempted,"bad descriptor refused");
 } else if(!strcmp(scenario,"wrongname")) {
  check(r.exception_stage==3&&r.exception_cleared&&r.frame_popped&&!r.attempted,"wrong class identity refused");
 } else if(!strcmp(scenario,"wrongmask")) {
  check(r.result==62&&r.stage==6&&r.attempted&&r.returned&&r.frame_popped&&!r.exception_stage,"partial mask refused");
 } else { check(!r.attempted&&!markers,"invalid input never invoked Java"); }
 check(!env->ExceptionCheck(),"no residual runner exception");
 check(vm->DestroyJavaVM()==JNI_OK,"real VM destroyed on all outcomes");
 printf("NIO_RUNNER_PASS %s checks=%d create=0 destroy=0\n",scenario,checks);return 0;
}
'''
def main():
    out=Path('D:/PS4-Java-Builds/libnio-runner-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True);inputs={};commands=[]
    def bind(path,sha=None):
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    bind(__file__)
    build_path=b.ROOT/'artifacts/libnio-metadata-runner-build.json';build=json.loads(build_path.read_text());bind(build_path)
    for row in build['inputs']:bind(row['path'],row['sha256'])
    for key in ('source','header','generatedBootstrap','candidate'):bind(build[key]['path'],build[key]['sha256'])
    env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(b.JDK/'bin')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH']
    def run(command,name):
        command=list(map(str,command));p=subprocess.run(command,env=env,capture_output=True,text=True,timeout=45)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'command':command,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('Runner reference failed: '+str(log))
        return p.stdout
    image_path=b.ROOT/'artifacts/openjdk-runtime-image.json';bind(image_path);image=json.loads(image_path.read_text())
    javac=b.JDK/'bin/javac.exe';bind(javac);bind(b.JDK/'bin/server/jvm.dll')
    fixtures={}
    for name,body in {
        'success':'if(!a.equals("/first.bin") || !b.equals("/second.bin") || x!=8193 || y!=4097) throw new AssertionError(); return 63;',
        'wrongmask':'return 62;', 'throw':'throw new AssertionError("fixture");',
        'missingmethod':'return 63;', 'wrongname':'return 63;'}.items():
        directory=out/name;directory.mkdir();class_name='WrongName' if name=='wrongname' else 'Ps4NioMetadataProbe'
        descriptor='String a, String b, int x, int y' if name=='missingmethod' else 'String a, String b, long x, long y'
        source=directory/(class_name+'.java')
        source.write_text('class '+class_name+' {public static int runMetadata('+descriptor+'){'+body+'}}\n');bind(source)
        run([javac,'--system','none','--module-path',Path(image['directory'])/'classes','--add-modules','java.base',
            '-source','17','-target','17','-d',directory,source],'compile-'+name)
        fixtures[name]=directory/(class_name+'.class');bind(fixtures[name])
    native=out/'fixture.cpp';native.write_text(FIXTURE);bind(native)
    exe=out/'fixture.exe';compiler=b.LLVM/'clang++.exe';bind(compiler)
    includes=[b.ROOT/'native/libnio',b.JDK/'include',b.JDK/'include/win32']
    for header in (b.JDK/'include/jni.h',b.JDK/'include/win32/jni_md.h'):bind(header)
    run([compiler,'-std=c++17','-O2',*[arg for path in includes for arg in ('-I',path)],
        build['source']['path'],native,'-o',exe],'compile-runner-fixture');bind(exe)
    cases=['success','wrongmask','throw','missingmethod','wrongname','production','sha','digest','magic','version',
        'length','oversize','zero','relative','same','pending','noenv','noreport']
    total=0
    import re
    for name in cases:
        path=Path(build['embeddedClass']['path']) if name=='production' else fixtures.get(name,fixtures['success'])
        bind(path)
        output=run([exe,b.JDK/'bin/server/jvm.dll',path,name],'execute-'+name)
        match=re.search(r'NIO_RUNNER_PASS '+name+r' checks=(\d+) create=0 destroy=0',output)
        if not match or 'WARNING in native method' in output:raise ValueError('Missing successful JNI reference '+name)
        total+=int(match[1])
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_jni_runner','buildReport':b.binding(build_path),
        'source':build['source'],'inputs':list(inputs.values()),'commands':commands,
        'casesPassed':len(cases),'checks':total,'actualDesktopJniExecuted':True,'actualCreateCode':0,'actualDestroyCode':0,
        'successJavaBodyInjected':True,'productionMetadataFailureHandledOnWindows':True,
        'callerPendingExceptionPreserved':True,'exceptionAndLocalFrameCleanupVerified':True,
        'invalidBytecodeNeverExecuted':True,'partialProofFormatterRejected':True,
        'consoleTested':False,'targetJniExecuted':False,'javaNioMetadataVerified':False,
        'javaJarClasspathVerified':False,
        'scope':'Actual production runner and real Windows JVM create/invoke/destroy on 18 paths. Java success body explicitly injected; production metadata body fails under Windows and is cleaned up. No target provider or game execution evidence.'}
    target=b.ROOT/'artifacts/libnio-metadata-runner-reference.json';target.write_text(json.dumps(report,indent=2)+'\n')
    (out/'reference-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'cases':len(cases),'checks':total,'consoleTested':False,'report':str(target)}))
if __name__=='__main__':main()
