"""Execute the production JAR runner through real JNI, including cleanup failures."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import zipfile
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('builder',ROOT/'native/libnio/build.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
FIXTURE=r'''
#include <windows.h>
#include "archive_runner.h"
#include "../openjdk/probe_sha256.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int checks,markers;
static void check(bool yes,const char* name){if(!yes){fprintf(stderr,"FAIL %s\n",name);exit(40);}++checks;}
static void trace(const char*){++markers;}
int main(int argc,char** argv) {
 check(argc==6,"arguments");const char* scenario=argv[5];
 FILE* file=fopen(argv[2],"rb");check(file,"class opened");unsigned char bytes[65536]={};
 size_t length=fread(bytes,1,sizeof(bytes),file);check(!ferror(file)&&!fclose(file),"class read");
 Ps4ProbeSha256 class_hash;char sha[65];class_hash.update(bytes,length);class_hash.finish(sha);
 file=fopen(argv[3],"rb");check(file,"jar opened");unsigned char buf[4096];size_t n;uint64_t jar_bytes=0;
 Ps4ProbeSha256 jar_hash;while((n=fread(buf,1,sizeof(buf),file))){jar_bytes+=n;jar_hash.update(buf,n);}
 check(!ferror(file)&&!fclose(file),"jar read");char jar_sha[65];jar_hash.finish(jar_sha);
 HMODULE library=LoadLibraryA(argv[1]);check(library,"real JVM loaded");
 auto create=reinterpret_cast<jint(JNICALL*)(JavaVM**,void**,void*)>(GetProcAddress(library,"JNI_CreateJavaVM"));check(create,"real VM export");
 char classpath[4096];check(snprintf(classpath,sizeof(classpath),"-Djava.class.path=%s",argv[4])<sizeof(classpath),"classpath bounded");
 JavaVMOption options[]={{classpath,nullptr},{const_cast<char*>("-Xcheck:jni"),nullptr}};
 JavaVMInitArgs args={};args.version=JNI_VERSION_1_8;args.nOptions=2;args.options=options;
 JavaVM* vm=nullptr;JNIEnv* env=nullptr;check(create(&vm,(void**)&env,&args)==0&&vm&&env,"actual VM created");
 if(!strcmp(scenario,"sha"))sha[0]=sha[0]=='0'?'1':'0';
 if(!strcmp(scenario,"jarsha"))jar_sha[0]=jar_sha[0]=='0'?'1':'0';
 if(!strcmp(scenario,"length"))++jar_bytes;
 if(!strcmp(scenario,"version")){bytes[7]=62;Ps4ProbeSha256 h;h.update(bytes,length);h.finish(sha);}
 if(!strcmp(scenario,"pending"))env->ThrowNew(env->FindClass("java/lang/AssertionError"),"caller-owned");
 Ps4ArchiveJavaReport r={};
 int code=ps4jvm_archive_java(env,bytes,length,sha,!strcmp(scenario,"relative")?"relative.jar":argv[3],jar_bytes,jar_sha,&r,trace);
 const bool success=!strcmp(scenario,"success");check(success?code==0:code!=0,"expected result");
 if(success) {
  check(r.input_verified&&r.stage==9&&r.read_result==8192&&r.load_result==900,"original Java read/classpath methods");
  check(r.read_attempted&&r.read_returned&&r.load_attempted&&r.load_returned,"both Java methods invoked");
  check(r.frame_pushed&&r.frame_popped&&!r.exception_stage&&!r.exception_cleared,"clean frame");check(markers==5,"trace order length");
  char output[1400];check(!ps4jvm_archive_java_format(&r,0,output,sizeof(output))&&strstr(output,"\"javaJarClasspathVerified\":false"),"no claim before destruction");
  auto reject=[&](Ps4ArchiveJavaReport wrong){check(!ps4jvm_archive_java_format(&wrong,1,output,sizeof(output))&&strstr(output,"\"javaJarClasspathVerified\":false"),"partial proof rejected");};
  auto wrong=r;wrong.code=1;reject(wrong);wrong=r;wrong.stage=7;reject(wrong);wrong=r;wrong.exception_stage=7;reject(wrong);
  wrong=r;wrong.exception_cleared=1;reject(wrong);wrong=r;wrong.input_verified=0;reject(wrong);wrong=r;wrong.frame_pushed=0;reject(wrong);
  wrong=r;wrong.frame_popped=0;reject(wrong);wrong=r;wrong.read_attempted=0;reject(wrong);wrong=r;wrong.read_returned=0;reject(wrong);
  wrong=r;wrong.read_result=8191;reject(wrong);wrong=r;wrong.load_attempted=0;reject(wrong);wrong=r;wrong.load_returned=0;reject(wrong);
  wrong=r;wrong.load_result=899;reject(wrong);wrong=r;strcpy(wrong.exception_type,"java.lang.AssertionError");reject(wrong);
  wrong=r;strcpy(wrong.exception_type,"bad\"json");check(ps4jvm_archive_java_format(&wrong,1,output,sizeof(output))==EINVAL,"unsafe exception string rejected");
  check(ps4jvm_archive_java_format(&r,1,output,8)==ERANGE&&!output[0],"short buffer discarded");
  check(ps4jvm_archive_java_format(nullptr,1,output,sizeof(output))==EINVAL&&!output[0],"null report rejected");
  struct Guard {unsigned a;char text[1400];unsigned z;} guard={0x12345678,{},0x87654321};
  check(!ps4jvm_archive_java_format(&r,1,guard.text,sizeof(guard.text))&&guard.a==0x12345678&&guard.z==0x87654321,"formatter canaries preserved");
  auto again=r;check(ps4jvm_archive_java(env,bytes,length,sha,argv[3],jar_bytes,jar_sha,&again,trace)!=0&&
   again.exception_stage==3&&again.exception_cleared&&again.frame_popped&&!again.read_attempted,"repeat class definition cleaned");
 }else if(!strcmp(scenario,"pending")){
  check(code==EBUSY&&env->ExceptionCheck()&&!r.frame_pushed&&!markers,"caller exception preserved");env->ExceptionClear();
 }else if(!strcmp(scenario,"missingdep")||!strcmp(scenario,"offclasspath")||!strcmp(scenario,"wrongorigin")) {
  check(r.read_result==8192&&r.read_returned&&r.load_attempted&&r.load_returned&&r.exception_stage==7&&r.exception_cleared&&r.frame_popped,"class loading failure cleaned");
  check(!strcmp(r.exception_type,!strcmp(scenario,"wrongorigin")?"java.lang.AssertionError":"java.lang.ClassNotFoundException"),"exact exception type");
 }else if(!strcmp(scenario,"malformed")||!strcmp(scenario,"badpayload")){
  check(r.read_attempted&&r.read_returned&&!r.load_attempted&&r.exception_stage==6&&r.exception_cleared&&r.frame_popped,"archive failure stops class loading");
  check(!strcmp(r.exception_type,!strcmp(scenario,"malformed")?"java.util.zip.ZipException":"java.lang.AssertionError"),"archive exception type");
 }else{check(!r.read_attempted&&!r.load_attempted&&!markers,"invalid inputs never execute Java");}
 check(!env->ExceptionCheck(),"no residual exception");check(vm->DestroyJavaVM()==JNI_OK,"actual VM destroyed");
 if(success){char output[1400];check(!ps4jvm_archive_java_format(&r,1,output,sizeof(output))&&strstr(output,"\"javaJarClasspathVerified\":true"),"proof after actual destruction");}
 printf("ARCHIVE_RUNNER_PASS %s checks=%d create=0 destroy=0\n",scenario,checks);return 0;
}
'''
def main():
    out=Path('D:/PS4-Java-Builds/libjar-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True);inputs={};commands=[]
    def bind(path,sha=None):
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    def run(command,name):
        command=list(map(str,command));p=subprocess.run(command,capture_output=True,text=True,timeout=90)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'command':command,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('JNI test failed: '+str(log))
        if 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('JNI correctness warning: '+str(log))
        return p.stdout
    bind(__file__);build_path=ROOT/'artifacts/libjar-runner-build.json';bind(build_path);build=json.loads(build_path.read_text())
    for row in build['inputs']:bind(row['path'],row['sha256'])
    jar=Path(build['fixtureJar']['path']);probe=Path(build['embeddedClass']['path'])
    fixture=out/'fixture.cpp';fixture.write_text(FIXTURE);bind(fixture)
    exe=out/'fixture.exe';compiler=b.LLVM/'clang++.exe';bind(compiler)
    run([compiler,'-std=c++17','-O2','-I',ROOT/'native/libjar','-I',b.JDK/'include','-I',b.JDK/'include/win32',
        build['source']['path'],fixture,'-o',exe],'compile');bind(exe);bind(b.JDK/'bin/server/jvm.dll')
    malformed=out/'malformed.jar';malformed.write_bytes(b'not an archive');bind(malformed)
    with zipfile.ZipFile(jar) as z:entries=[(info,z.read(info.filename)) for info in z.infolist()]
    missing=out/'missing.jar';bad=out/'bad.jar';wrong=out/'wrong-origin.jar'
    for target in (missing,bad,wrong):
        with zipfile.ZipFile(target,'w') as z:
            for info,data in entries:
                if target==missing and info.filename=='Ps4ArchiveDependency.class':continue
                if target==bad and info.filename=='payload/stored.bin':data=bytes([data[0]^1])+data[1:]
                z.writestr(info,data)
            # Preserve four entries so absence is detected by actual class loading.
            if target==missing:z.writestr('absent-placeholder',b'')
        bind(target)
    cases=['success','sha','jarsha','length','version','relative','pending','missingdep','offclasspath','wrongorigin','malformed','badpayload']
    total=0
    for name in cases:
        input_jar={'missingdep':missing,'malformed':malformed,'badpayload':bad}.get(name,jar)
        cp=wrong if name=='wrongorigin' else out/'absent.jar' if name=='offclasspath' else input_jar
        output=run([exe,b.JDK/'bin/server/jvm.dll',probe,input_jar.as_posix(),cp.as_posix(),name],'execute-'+name)
        match=re.search(r'ARCHIVE_RUNNER_PASS '+name+r' checks=(\d+) create=0 destroy=0',output)
        if not match:raise ValueError('Missing outcome '+name)
        total+=int(match[1])
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_jni_archive_runner','buildReport':b.binding(build_path),
        'inputs':list(inputs.values()),'commands':commands,'casesPassed':len(cases),'checks':total,
        'originalProductionJavaExecuted':True,'injectedSuccessJava':False,'actualDesktopJniExecuted':True,
        'readResult':8192,'classpathResult':900,'actualCreateCode':0,'actualDestroyCode':0,
        'callerPendingExceptionPreserved':True,'exceptionAndFrameCleanupVerified':True,'partialProofRejected':True,
        'consoleTested':False,'javaJarClasspathVerified':False,'nativePlay':False,
        'scope':'Production JNI runner invokes unchanged source-built Java API probe on Windows Java 17. Stored/deflated read and system classloader/code-source proof execute, not injected. PS4 result remains pending.'}
    target=ROOT/'artifacts/libjar-runner-reference.json';target.write_text(json.dumps(report,indent=2)+'\n')
    (out/'reference-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'cases':len(cases),'checks':total,'report':str(target)}))
if __name__=='__main__':main()
