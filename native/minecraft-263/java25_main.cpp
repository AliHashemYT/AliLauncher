// AliLauncher by AliHashemYT. Isolated real Java25 JNI/C1 test, no game data.
#include "jni.h"
#include "zero_runtime_config.h"
#include "orbis_module_bridge.h"
#include "orbis_os_bridge.h"
#include "file_hash.hpp"
#include "java25_identity.h"
#include "jdk_util.h"
#include <orbis/libkernel.h>
#include <orbis/SystemService.h>
#include <orbis/Sysmodule.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/stat.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#ifndef ALI25_REQUIRE_C1
#define ALI25_REQUIRE_C1 0
#endif
#ifndef ALI25_MODULE_PATH
#define ALI25_MODULE_PATH "/app0/eboot.bin"
#endif
extern "C" int ps4jvm_register_compiled_java();
extern "C" jint JNICALL ali25_compiled_status(JNIEnv*,jclass);
extern "C" void ali25_fault_configure(int,uintptr_t);
extern "C" void ali25_fault_stage(unsigned);
extern "C" void ali25_console_configure(int);
namespace {
FILE* trace;FILE* vmout;char prefix[256];pthread_mutex_t log_lock=PTHREAD_MUTEX_INITIALIZER;
int completed,code=ECANCELED,vmCode=JNI_ERR,destroyCode=JNI_ERR,javaStage,compiledStatus;
int systemService=ENOSYS,faultFd=-1;uint64_t began,runId,stackBytes,vmBytes;
bool javaInvoked,javaPassed,vmCreated,vmDestroyed;long long checksum;
void event(const char* name,int value){
    pthread_mutex_lock(&log_lock);
    if(trace){fprintf(trace,"{\"elapsedUs\":%llu,\"stage\":\"%s\",\"value\":%d}\n",
        (unsigned long long)(sceKernelGetProcessTime()-began),name,value);fflush(trace);fsync(fileno(trace));}
    pthread_mutex_unlock(&log_lock);
}
int output(FILE*,const char* format,va_list args){
    char text[2048];int n=vsnprintf(text,sizeof(text),format,args);
    pthread_mutex_lock(&log_lock);
    size_t count=n>0?(size_t(n)<sizeof(text)?size_t(n):sizeof(text)-1):0;
    if(vmout&&vmBytes+count<=1024*1024){fwrite(text,1,count,vmout);fflush(vmout);vmBytes+=count;}
    pthread_mutex_unlock(&log_lock);return n;
}
void JNICALL stage(JNIEnv*,jclass,jint phase){javaStage=phase;event("java-phase",phase);}
jint JNICALL status(JNIEnv* env,jclass c){compiledStatus=ali25_compiled_status(env,c);event("compiled-method-flags",compiledStatus);return compiledStatus;}
int checkException(JNIEnv* env,const char* label){
    if(!env->ExceptionCheck())return 0;event(label,EPROTO);
    jthrowable failure=env->ExceptionOccurred();env->ExceptionClear();
    jclass c=env->GetObjectClass(failure);jmethodID toString=c?env->GetMethodID(c,"toString","()Ljava/lang/String;"):nullptr;
    jstring message=toString?static_cast<jstring>(env->CallObjectMethod(failure,toString)):nullptr;
    if(!env->ExceptionCheck()&&message){const char* chars=env->GetStringUTFChars(message,nullptr);
        if(chars){pthread_mutex_lock(&log_lock);fprintf(vmout,"JAVA25_EXCEPTION %.1800s\n",chars);fflush(vmout);fsync(fileno(vmout));pthread_mutex_unlock(&log_lock);env->ReleaseStringUTFChars(message,chars);}}
    if(env->ExceptionCheck())env->ExceptionClear();return EPROTO;
}
void summary(bool timeout){
    char path[280];snprintf(path,sizeof(path),"%s-summary.json",prefix);FILE* f=fopen(path,"wb");if(!f)return;
    Ps4jvmZeroRuntimeReport gate={};ps4jvm_get_zero_runtime_report(&gate);
    fprintf(f,"{\"executionMode\":\"%s\",",ALI25_REQUIRE_C1?"c1":"interpreter");
    fprintf(f,"\"schema\":1,\"buildId\":\"%s\",\"runId\":\"%llu\",\"appVersion\":\"0.06\",\"code\":%d,\"vmCode\":%d,\"destroyCode\":%d,\"timeout\":%s,\"javaInvoked\":%s,\"javaPassed\":%s,\"vmCreated\":%s,\"vmDestroyed\":%s,\"javaPhase\":%d,\"compiledStatus\":%d,\"checksum\":%lld,\"stackBytes\":%llu,\"elapsedUs\":%llu,\"imageSha256\":\"%s\",\"jarSha256\":\"%s\",\"gate\":{\"stage\":%u,\"configuration\":%d,\"limits\":%d,\"properties\":%d,\"mapping\":%d,\"image\":%d,\"signals\":%d,\"jump\":%d,\"posixSignals\":%d,\"minimumStack\":%d},\"canonicalizer\":{\"resolveCode\":%d,\"moduleId\":%d,\"adapterCode\":%d,\"nativeCalls\":%u,\"nativeReturned\":%u,\"nativeSucceeded\":%u,\"nativeErrnoAvailable\":false},\"minecraftExecuted\":false,\"sdlExecuted\":false}\n",
        ALI25_BUILD_ID,(unsigned long long)runId,code,vmCode,destroyCode,timeout?"true":"false",javaInvoked?"true":"false",javaPassed?"true":"false",vmCreated?"true":"false",vmDestroyed?"true":"false",javaStage,compiledStatus,checksum,(unsigned long long)stackBytes,(unsigned long long)(sceKernelGetProcessTime()-began),ALI25_IMAGE_SHA,ALI25_JAR_SHA,
        gate.stage,gate.configuration_code,gate.limits_code,gate.properties_code,gate.mapping_code,gate.image_code,gate.signal_code,gate.jump_code,gate.posix_signals_code,gate.minimum_stack_code,
        gate.canonicalizer_resolve_code,gate.canonicalizer_module_id,gate.canonicalizer_adapter_code,gate.canonicalizer_native_calls,gate.canonicalizer_native_returned,gate.canonicalizer_native_succeeded);
    fflush(f);fsync(fileno(f));fclose(f);
}
void* worker(void*){
    event("worker-entered",0);Ps4jvmStackBounds stack={};code=ps4jvm_current_stack_bounds(&stack);stackBytes=stack.bytes;
    if(code||stackBytes<8*1024*1024){code=code?code:EOVERFLOW;goto done;}
    {
    uint64_t observed=0;code=ps4java_entry_file_hash("/app0/jre25/lib/modules",ALI25_IMAGE_BYTES,ALI25_IMAGE_SHA,&observed);event("hash-java25-image",code);if(code)goto done;
    code=ps4java_entry_file_hash("/app0/native25-smoke.jar",ALI25_JAR_BYTES,ALI25_JAR_SHA,&observed);event("hash-major69-probe",code);if(code)goto done;
    code=ps4jvm_register_compiled_java();event("register-java25-JNI",code);if(code)goto done;
    char moduleName[256];int32_t module=-1;uintptr_t base=0;
    code=ps4jvm_address_module(reinterpret_cast<void*>(&JNI_CreateJavaVM),moduleName,sizeof(moduleName),&module,&base);
    event("identify-embedding-module",code);if(code)goto done;
    code=ps4jvm_set_bootstrap_module(module);event("register-embedding-module",code);if(code)goto done;
    ali25_fault_configure(faultFd,base);
    Ps4jvmPropertiesConfig properties={"/app0/jre25","/data/ps4java/port263/runtime25/tmp","/data/ps4java/port263/runtime25","AliLauncher","en",""};
    code=ps4jvm_configure_zero_runtime(&properties,ALI25_MODULE_PATH,ALI25_IMAGE_BYTES);event("configure-java25",code);if(code)goto done;
    // Check the exact linked canonicalizer before entering a VM with no Java
    // exception machinery yet. Failure returns a saved error, not a null name.
    char canonical[4096];errno=0;
    code=JDK_Canonicalize("/app0/jre25/lib/modules",canonical,sizeof(canonical));
    code=code<0?(errno>0?errno:EIO):code;event("canonicalize-runtime-image",code);if(code)goto done;
    errno=0;code=JDK_Canonicalize("/app0/native25-smoke.jar",canonical,sizeof(canonical));
    code=code<0?(errno>0?errno:EIO):code;event("canonicalize-probe-jar",code);if(code)goto done;
    const char* strings[]={"-Xms32m","-Xmx64m","-XX:MaxRAM=2048m","-XX:CompressedClassSpaceSize=16m","-XX:MaxMetaspaceSize=128m",
        "-XX:+UseSerialGC","-Xrs","-XX:-UseNUMA","-XX:-UseNUMAInterleaving","-XX:-UseLargePages","-XX:-MaxFDLimit","-XX:-PerfAllowAtExitRegistration",
        "-XX:ThreadPriorityPolicy=0","-XX:ActiveProcessorCount=2","-XX:CICompilerCount=1","-XX:CompileThreshold=100","-Xbatch","-XX:+DisableAttachMechanism",
        "-XX:CompileCommand=dontinline,Native25Smoke::arithmetic",
        "-XX:UseAVX=0","-XX:ReservedCodeCacheSize=32m","-Xss1m","-Djava.class.path=/app0/native25-smoke.jar","-Duser.timezone=UTC",
        "-Dsun.nio.fs.chdirAllowed=true"};
    JavaVMOption options[40]={};size_t count=0;for(auto s:strings)options[count++].optionString=const_cast<char*>(s);
    options[count++]={const_cast<char*>("vfprintf"),reinterpret_cast<void*>(&output)};
    options[count++].optionString=getenv("ALI25_ERROR_OPTION");
    if(!ALI25_REQUIRE_C1)options[count++].optionString=const_cast<char*>("-Xint");
    char startupLog[450];snprintf(startupLog,sizeof(startupLog),"-Xlog:os+thread=debug,class+init=info:file=%s-startup.log:uptime,level,tags:filecount=1,filesize=1m",prefix);
    options[count++].optionString=startupLog;
    JavaVMInitArgs args={JNI_VERSION_1_8,int(count),options,JNI_FALSE};JavaVM* vm=nullptr;JNIEnv* env=nullptr;
    event("JNI-CreateJavaVM-begin",0);vmCode=JNI_CreateJavaVM(&vm,reinterpret_cast<void**>(&env),&args);event("JNI-CreateJavaVM-return",vmCode);
    if(vmCode!=JNI_OK||!vm||!env){code=vmCode==JNI_OK?EPROTO:vmCode;goto done;}
    vmCreated=true;
    jclass c=env->FindClass("Native25Smoke");code=checkException(env,"find-class-failed");
    if(!code&&!c)code=EPROTO;
    if(!code){
        JNINativeMethod natives[]={{const_cast<char*>("stage"),const_cast<char*>("(I)V"),reinterpret_cast<void*>(&stage)},
            {const_cast<char*>("compiledStatus"),const_cast<char*>("()I"),reinterpret_cast<void*>(&status)}};
        code=env->RegisterNatives(c,natives,2);event("register-probe-natives",code);
        if(!code){jmethodID run=env->GetStaticMethodID(c,"run","(Z)J");code=checkException(env,"find-run-failed");if(!run&&!code)code=EPROTO;
            if(!code){javaInvoked=true;event("java25-probe-begin",0);checksum=env->CallStaticLongMethod(c,run,ALI25_REQUIRE_C1?JNI_TRUE:JNI_FALSE);code=checkException(env,"java25-exception");
                if(!code&&checksum!=620003808096LL)code=EPROTO;javaPassed=!code;event("java25-probe-return",code);}}
    }
    event("DestroyJavaVM-begin",0);destroyCode=vm->DestroyJavaVM();vmDestroyed=destroyCode==JNI_OK;event("DestroyJavaVM-return",destroyCode);
    if(!code&&destroyCode)code=destroyCode;
    }
done:
    summary(false);__atomic_store_n(&completed,1,__ATOMIC_RELEASE);return nullptr;
}
[[noreturn]] void finish(){
    event("shell-exit-request",systemService);
    if(!systemService){int result=sceSystemServiceLoadExec("exit",nullptr);event("shell-exit-returned",result);}
    for(;;)sceKernelUsleep(100000);
}
}
extern "C" void ps4jvm_zero_runtime_trace(unsigned stage){event("vm-gate-stage",int(stage));}
extern "C" void ps4jvm_zero_vm_trace(unsigned stage){event("vm-adapter-phase",int(stage));}
extern "C" void ali25_vm_stage(unsigned stage){ali25_fault_stage(stage);event("vm-startup-phase",int(stage));}
int main(){
    began=sceKernelGetProcessTime();runId=sceKernelGetProcessTimeCounter();
    systemService=int32_t(sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_SYSTEM_SERVICE));
    mkdir("/data/ps4java",0700);mkdir("/data/ps4java/port263",0700);mkdir("/data/ps4java/port263/runtime25",0700);mkdir("/data/ps4java/port263/runtime25/tmp",0700);
    snprintf(prefix,sizeof(prefix),"/data/ps4java/port263/j25-%llu",(unsigned long long)runId);char path[280];
    snprintf(path,sizeof(path),"%s-trace.jsonl",prefix);trace=fopen(path,"wb");
    snprintf(path,sizeof(path),"%s-vm.log",prefix);vmout=fopen(path,"wb");
    snprintf(path,sizeof(path),"%s-fault.jsonl",prefix);faultFd=open(path,O_CREAT|O_WRONLY|O_TRUNC,0600);ali25_fault_configure(faultFd,0);
    snprintf(path,sizeof(path),"%s-java.log",prefix);int javaOutputFd=open(path,O_CREAT|O_WRONLY|O_TRUNC,0600);ali25_console_configure(javaOutputFd);
    if(trace){fprintf(trace,"{\"buildId\":\"%s\",\"runId\":\"%llu\",\"appVersion\":\"0.06\"}\n",ALI25_BUILD_ID,(unsigned long long)runId);fflush(trace);}
    event("main-entered",systemService);event("execution-mode",ALI25_REQUIRE_C1);if(systemService||!trace||!vmout||faultFd<0)finish();
    event("java-console-capture",javaOutputFd>2?0:EIO);if(javaOutputFd<=2)finish();
    char errorFile[300];snprintf(errorFile,sizeof(errorFile),"-XX:ErrorFile=%s-hs-error.log",prefix);
    // Per-run native fatal errors use HotSpot's standard ErrorFile option below.
    setenv("ALI25_ERROR_OPTION",errorFile,1);
    pthread_attr_t attr={};int r=pthread_attr_init(&attr);bool attrReady=!r;
    if(!r)r=pthread_attr_setstacksize(&attr,8*1024*1024);pthread_t thread={};
    if(!r)r=pthread_create(&thread,&attr,worker,nullptr);int destroyed=attrReady?pthread_attr_destroy(&attr):0;
    event("worker-create",r);if(r||destroyed){code=r?r:destroyed;summary(false);finish();}
    for(unsigned i=0;i<1800&&!__atomic_load_n(&completed,__ATOMIC_ACQUIRE);++i)sceKernelUsleep(100000);
    if(!__atomic_load_n(&completed,__ATOMIC_ACQUIRE)){
        // No concurrent reads of worker/VM state while it may still be changing.
        event("bounded-runtime-test-timeout",ETIMEDOUT);snprintf(path,sizeof(path),"%s-timeout.json",prefix);
        FILE* f=fopen(path,"wb");if(f){fprintf(f,"{\"buildId\":\"%s\",\"runId\":\"%llu\",\"timeout\":true,\"workerStateRead\":false}\n",ALI25_BUILD_ID,(unsigned long long)runId);fflush(f);fsync(fileno(f));fclose(f);}finish();}
    r=pthread_join(thread,nullptr);event("worker-join",r);
    if(!ALI25_REQUIRE_C1&&!code&&!r){
        event("next-C1-process-request",0);
        int result=sceSystemServiceLoadExec("/app0/java25-c1.bin",nullptr);event("next-C1-process-returned",result);
        if(result<0)finish();for(;;)sceKernelUsleep(100000);
    }
    finish();
}
