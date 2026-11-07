// AliLauncher — created and maintained by AliHashemYT.
// Fresh-process native C2 validation. No account data or worlds are opened.
#include <orbis/libkernel.h>
#include <orbis/SystemService.h>
#include <orbis/Sysmodule.h>
#include <jni.h>
#include <pthread.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include "c2_identity.h"
#include "file_hash.hpp"
extern "C" size_t sceLibcHeapSize=64u*1024u*1024u;
static FILE*logfile;static int outcome=1;static char prefix[240];
static void stage(const char*s,int c){if(logfile){fprintf(logfile,"{\"build\":\"c2-252\",\"elapsedUs\":%llu,\"stage\":\"%s\",\"code\":%d}\n",(unsigned long long)sceKernelGetProcessTime(),s,c);fflush(logfile);}}
static bool executable(void*p){void*lo=nullptr,*hi=nullptr;int prot=0;return p&&!sceKernelQueryMemoryProtection(p,&lo,&hi,&prot)&&(prot&4)&&uintptr_t(p)>=uintptr_t(lo)&&uintptr_t(p)<uintptr_t(hi);}
template<class F>static F symbol(int module,const char*name){void*p=nullptr;int c=sceKernelDlsym(module,name,&p);stage(name,c);return !c&&executable(p)?reinterpret_cast<F>(p):nullptr;}
static void*run(void*){
 uint64_t observed=0;for(auto&i:c2_inputs){int c=ps4java_entry_file_hash(i.path,i.bytes,i.sha,&observed);if(c){stage("runtime-preflight-failed",c);outcome=c;return nullptr;}}
 stage("runtime-preflight-passed",0);int start=0;int module=sceKernelLoadStartModule("/app0/runtime-c2/jdk17/lib/server/libjvm.prx",0,nullptr,0,nullptr,&start);stage("load-start-C2-module",module);stage("module-start-result",start);if(module<0)return nullptr;
 auto configure=symbol<int(*)(const char*,const char*,const char*)>(module,"orbis_configure_runtime_v2");
 auto initialize=symbol<int(*)()>(module,"orbis_run_initializers");auto create=symbol<jint(*)(JavaVM**,void**,void*)>(module,"JNI_CreateJavaVM");
 auto debug=symbol<int(*)(const char*)>(module,"orbis_set_debug_log");
 if(!configure||!initialize||!create||!debug)return nullptr;
 int c=configure("/app0/runtime-c2/jdk17","/data/ps4java/launcher/v1/runtime-tests","/data/ps4java/launcher/v1/runtime-tests");stage("configure-module-runtime",c);if(c)return nullptr;
 char nativeLog[300];snprintf(nativeLog,sizeof(nativeLog),"%s-native.log",prefix);c=debug(nativeLog);stage("configure-native-log",c);if(c)return nullptr;
 c=initialize();stage("run-module-initializers",c);if(c<0)return nullptr;
 // Hot-path tracing produced 8MiB of synchronous writes in the failed251
 // run. Retain this driver's stages and bounded VM/JIT/GC/error logs instead.
 c=debug("");stage("disable-verbose-native-IO-trace",c);if(c)return nullptr;
 char vmLog[512],errorLog[350];snprintf(vmLog,sizeof(vmLog),"-Xlog:jit+compilation=debug,gc*=info:file=%s-vm.log:uptime,level,tags:filecount=2,filesize=1m",prefix);snprintf(errorLog,sizeof(errorLog),"-XX:ErrorFile=%s-hs-error.log",prefix);
 const char*args[]={"-Djava.home=/app0/runtime-c2/jdk17","-Djava.class.path=/app0/runtime-c2/bench.jar","-Duser.dir=/data/ps4java/launcher/v1/runtime-tests","-Xms64m","-Xmx384m","-Xss2m","-XX:+UseParallelGC","-XX:ParallelGCThreads=2","-XX:ActiveProcessorCount=4","-XX:CICompilerCount=2","-XX:-TieredCompilation","-XX:CompileThreshold=500","-XX:ReservedCodeCacheSize=64m","-XX:CompileCommand=dontinline,C2Benchmark252::kernel","-XX:CompileCommand=dontinline,C2Benchmark252::exception","-XX:CompileCommand=dontinline,C2Benchmark252::longDivide","-XX:CompileCommand=dontinline,C2Benchmark252::remainder",vmLog,errorLog};
 JavaVMOption options[24]={};for(unsigned n=0;n<sizeof(args)/sizeof(args[0]);n++)options[n].optionString=const_cast<char*>(args[n]);
 JavaVMInitArgs init={};init.version=JNI_VERSION_1_8;init.nOptions=sizeof(args)/sizeof(args[0]);init.options=options;init.ignoreUnrecognized=JNI_FALSE;
 JavaVM*vm=nullptr;JNIEnv*env=nullptr;stage("JNI_CreateJavaVM-begin",0);c=create(&vm,reinterpret_cast<void**>(&env),&init);stage("JNI_CreateJavaVM-return",c);if(c||!vm||!env){outcome=c?c:1;return nullptr;}
 bool invoked=false;jclass cls=env->FindClass("C2Benchmark252");if(cls&&!env->ExceptionCheck()){jmethodID method=env->GetStaticMethodID(cls,"run","()V");if(method&&!env->ExceptionCheck()){stage("compiled-Java-workload-begin",0);invoked=true;env->CallStaticVoidMethod(cls,method);}}
 if(env->ExceptionCheck()){env->ExceptionDescribe();env->ExceptionClear();outcome=2;stage("Java-exception",outcome);}else if(!invoked){outcome=3;stage("missing-benchmark-entry",outcome);}else{outcome=0;stage("Java-workload-returned",0);}
 c=vm->DestroyJavaVM();stage("DestroyJavaVM-return",c);if(c)outcome=c;return nullptr;
}
int main(){
 sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_SYSTEM_SERVICE);
 mkdir("/data/ps4java/launcher/v1/runtime-tests",0700);
 snprintf(prefix,sizeof(prefix),"/data/ps4java/launcher/v1/runtime-tests/c2-252-%llu",(unsigned long long)sceKernelGetProcessTime());char path[300];snprintf(path,sizeof(path),"%s.jsonl",prefix);logfile=fopen(path,"wx");stage("main-entered",0);
 // Only this separate test process redirects its output; no credentials exist.
 snprintf(path,sizeof(path),"%s-java.log",prefix);int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);if(fd>=0){dup2(fd,1);dup2(fd,2);close(fd);}
 pthread_attr_t attr;int c=pthread_attr_init(&attr);if(!c){c=pthread_attr_setstacksize(&attr,8*1024*1024);pthread_t worker={};if(!c)c=pthread_create(&worker,&attr,run,nullptr);pthread_attr_destroy(&attr);if(!c)c=pthread_join(worker,nullptr);}
 stage("worker-finished",c?c:outcome);if(logfile)fclose(logfile);
 int result=sceSystemServiceLoadExec("/app0/eboot.bin",nullptr);return result?result:outcome;
}
