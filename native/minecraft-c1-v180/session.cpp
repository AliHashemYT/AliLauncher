#include "session_policy.h"
extern "C" unsigned long long ps4java_mc_now_us(void);
#include <jni.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "file_hash.hpp"
#include "minecraft_inputs.h"

extern "C" void ps4java_gpu_finish_from_vm(int);
extern "C" int ps4java_shutdown_signal(void);
static jint JNICALL termination(JNIEnv*,jclass){return ps4java_shutdown_signal();}
namespace {
struct State {
    int started=0,code=ECANCELED,preflight=0,invoked=0,returned=0,result=-1;
    int pushed=0,popped=0,registered=0,unregistered=0,phase=0,phase_error=0;
    int vm_exit=0,vm_exit_code=-1;
    uint64_t submitted=0,acknowledged=0,video_opened=0,video_closed=0,video_errors=0;
    char exception[128]={};
} state;
void (*stage_callback)(const char*)=nullptr;
void stage(const char* text){if(stage_callback)stage_callback(text);}
void JNICALL checkpoint(JNIEnv* env,jclass,jint next){
    int current=__atomic_load_n(&state.phase,__ATOMIC_ACQUIRE);
    bool valid=(next==1&&current==0)||(next==2&&current==1)||(next==3&&current==2)||
        (next==4&&current==3)||(next==5&&current>=3)||(next>=6&&next<=8&&current>=3);
    if(!valid){
        __atomic_store_n(&state.phase_error,1,__ATOMIC_RELEASE);
        jclass error=env->FindClass("java/lang/IllegalStateException");
        if(error)env->ThrowNew(error,"Minecraft session phase order");return;
    }
    if(next<=5)__atomic_store_n(&state.phase,next,__ATOMIC_RELEASE);
    ps4java_session_phase(next,ps4java_mc_now_us());
    const char* names[]={"","Minecraft launch inputs opened","Minecraft actual Main invoked",
        "Minecraft actual render loop observed","Minecraft actual title screen stable","Minecraft original-game stop observed",
        "Minecraft world and player observed","Minecraft world and player cleared","Minecraft title first visible without overlay"};
    stage(names[next]);
}
bool exception(JNIEnv* env){
    if(!env->ExceptionCheck())return false;
    jthrowable error=env->ExceptionOccurred();
    env->ExceptionDescribe();env->ExceptionClear();
    jclass cls=error?env->GetObjectClass(error):nullptr;
    jclass kind=cls?env->FindClass("java/lang/Class"):nullptr;
    jmethodID name=kind&&!env->ExceptionCheck()?env->GetMethodID(kind,"getName","()Ljava/lang/String;"):nullptr;
    jstring text=name&&!env->ExceptionCheck()?static_cast<jstring>(env->CallObjectMethod(cls,name)):nullptr;
    const char* bytes=text&&!env->ExceptionCheck()?env->GetStringUTFChars(text,nullptr):nullptr;
    if(bytes){size_t n=strlen(bytes);bool valid=n<sizeof(state.exception);
        for(size_t i=0;valid&&i<n;++i){char c=bytes[i];valid=(c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_';}
        if(valid)memcpy(state.exception,bytes,n+1);env->ReleaseStringUTFChars(text,bytes);}
    if(env->ExceptionCheck())env->ExceptionClear();return true;
}
}
extern "C" int ps4java_mc_java(JNIEnv* env,void(*callback)(const char*),const char* config,const char* log){
    if(!env||!config||!log||state.started)return EINVAL;
    state.started=1;stage_callback=callback;stage("Minecraft complete input preflight begin");
    if(strcmp(config,MC_CONFIG_PATH))return state.code=EINVAL;
    for(size_t i=0;i<sizeof(mc_inputs)/sizeof(mc_inputs[0]);++i){
        uint64_t observed=0;int code=ps4java_entry_file_hash(mc_inputs[i].path,mc_inputs[i].bytes,mc_inputs[i].sha256,&observed);
        if(code){char text[96];snprintf(text,sizeof(text),"Minecraft input %u preflight failed code %d",unsigned(i),code);stage(text);return state.code=code;}
        ++state.preflight;
    }
    stage("Minecraft complete input preflight passed");
    if(env->PushLocalFrame(24)<0){exception(env);return state.code=ENOMEM;}state.pushed=1;
    jclass cls=env->FindClass("org/ps4java/launch/RealMinecraftStart");
    if(exception(env)||!cls)state.code=EPROTO;
    else {
        JNINativeMethod method[]={{const_cast<char*>("checkpoint"),const_cast<char*>("(I)V"),reinterpret_cast<void*>(&checkpoint)},{const_cast<char*>("terminationSignal"),const_cast<char*>("()I"),reinterpret_cast<void*>(&termination)}};
        int registration=env->RegisterNatives(cls,method,2);
        if(exception(env)||registration)state.code=EPROTO;
        else {
            state.registered=1;
            jmethodID run=env->GetStaticMethodID(cls,"run","(Ljava/lang/String;Ljava/lang/String;Z)I");
            jstring cfg=env->NewStringUTF(config),output=env->NewStringUTF(log);
            if(exception(env)||!run||!cfg||!output)state.code=EPROTO;
            else {
                __atomic_store_n(&state.invoked,1,__ATOMIC_RELEASE);ps4java_session_begin(ps4java_mc_now_us());stage("Minecraft isolated Java bridge invoke");
                state.result=env->CallStaticIntMethod(cls,run,cfg,output,JNI_TRUE);state.returned=1;
                state.code=exception(env)||state.result!=0||state.phase<3||state.phase_error?EPROTO:0;
                stage("Minecraft isolated Java bridge returned");
            }
            int unregistered=env->UnregisterNatives(cls);if(exception(env)||unregistered)state.code=EPROTO;else state.unregistered=1;
        }
    }
    env->PopLocalFrame(nullptr);state.popped=1;if(exception(env))state.code=EPROTO;
    stage_callback=nullptr;return state.code;
}
extern "C" int ps4java_mc_active(void){return state.started;}
extern "C" int ps4java_mc_invoked(void){return __atomic_load_n(&state.invoked,__ATOMIC_ACQUIRE);}
extern "C" int ps4java_mc_trace_keep(const char* operation,int code){
    if(!__atomic_load_n(&state.invoked,__ATOMIC_ACQUIRE))return 1;
    uint64_t* counter=nullptr;
    if(!strcmp(operation,"window-video-submit"))counter=&state.submitted;
    else if(!strcmp(operation,"window-video-acknowledged"))counter=&state.acknowledged;
    else if(!strcmp(operation,"window-video-open")){if(code>=0)__atomic_add_fetch(&state.video_opened,1,__ATOMIC_RELAXED);else __atomic_add_fetch(&state.video_errors,1,__ATOMIC_RELAXED);}
    else if(!strcmp(operation,"window-video-close")){if(!code)__atomic_add_fetch(&state.video_closed,1,__ATOMIC_RELAXED);else __atomic_add_fetch(&state.video_errors,1,__ATOMIC_RELAXED);}
    if(counter){uint64_t n=__atomic_add_fetch(counter,1,__ATOMIC_RELAXED);if(code)__atomic_add_fetch(&state.video_errors,1,__ATOMIC_RELAXED);return code||n<=4||(n&(n-1))==0;}
    // Preserve other failures and first4/powers-of2 of repeated successful driver
    // events. Counts for actual VideoOut submission/acknowledgment remain exact.
    static uint64_t samples[256]={};unsigned hash=2166136261U;
    for(const unsigned char* p=reinterpret_cast<const unsigned char*>(operation);*p;++p)hash=(hash^*p)*16777619U;
    uint64_t n=__atomic_add_fetch(&samples[hash&255],1,__ATOMIC_RELAXED);
    return code||n<=4||(n&(n-1))==0;
}
extern "C" void ps4java_mc_json(FILE* file){
    fprintf(file,",\"minecraftStartup\":{\"code\":%d,\"preflightFiles\":%d,\"expectedPreflightFiles\":%u,\"invoked\":%s,\"returned\":%s,\"result\":%d,\"localFramePushed\":%s,\"localFramePopped\":%s,\"checkpointRegistered\":%s,\"checkpointUnregistered\":%s,\"phase\":%d,\"phaseError\":%s,\"vmExitHookCalled\":%s,\"vmExitCode\":%d,\"submitted\":%llu,\"acknowledged\":%llu,\"videoOpened\":%llu,\"videoClosed\":%llu,\"videoErrors\":%llu,\"exceptionType\":\"%s\",\"demo\":true,\"authenticated\":false,\"nativePlay\":false}",
        state.code,state.preflight,unsigned(sizeof(mc_inputs)/sizeof(mc_inputs[0])),state.invoked?"true":"false",state.returned?"true":"false",state.result,
        state.pushed?"true":"false",state.popped?"true":"false",state.registered?"true":"false",state.unregistered?"true":"false",state.phase,state.phase_error?"true":"false",
        state.vm_exit?"true":"false",state.vm_exit_code,(unsigned long long)state.submitted,(unsigned long long)state.acknowledged,
        (unsigned long long)state.video_opened,(unsigned long long)state.video_closed,(unsigned long long)state.video_errors,state.exception);
}
extern "C" void ps4java_mc_jvm_exit(int code){
    state.vm_exit=1;state.vm_exit_code=code;
    // System.exit is the unmodified game's shutdown path. It does not return
    // through CallStaticIntMethod/DestroyJavaVM; report that path explicitly.
    Ps4JavaSessionStats sample;ps4java_session_stats(&sample);
    state.code=code==0&&__atomic_load_n(&state.phase,__ATOMIC_ACQUIRE)>=3&&!state.phase_error
        &&sample.frames>=5&&state.video_opened>=1&&state.video_opened==state.video_closed&&!state.video_errors?0:EPROTO;
    // The legacy acknowledgment observer remains0 on real camera-confirmed161;
    // retain it verbatim rather than fabricate a hardware acknowledgment.

    stage("Minecraft JVM exit hook invoked");
    ps4java_gpu_finish_from_vm(code);
    for(;;){} // JNI exit hooks must not return to the terminating VM.
}
