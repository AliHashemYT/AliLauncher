#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
namespace {
struct State { int code=ECANCELED,checks=0,started=0,invoked=0,returned=0,pushed=0,popped=0; char type[128]={}; } state;
bool exception(JNIEnv* env) {
    if(!env->ExceptionCheck())return false;
    jthrowable value=env->ExceptionOccurred();env->ExceptionClear();
    jclass cls=value?env->GetObjectClass(value):nullptr;
    jclass klass=cls&&!env->ExceptionCheck()?env->FindClass("java/lang/Class"):nullptr;
    jmethodID name=klass&&!env->ExceptionCheck()?env->GetMethodID(klass,"getName","()Ljava/lang/String;"):nullptr;
    jstring text=name&&!env->ExceptionCheck()?static_cast<jstring>(env->CallObjectMethod(cls,name)):nullptr;
    const char* bytes=text&&!env->ExceptionCheck()?env->GetStringUTFChars(text,nullptr):nullptr;
    if(bytes) {
        size_t n=0;
        while(n<sizeof(state.type)-1 && bytes[n]) {
            char c=bytes[n];if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_'))break;++n;
        }
        if(!bytes[n])memcpy(state.type,bytes,n+1);
        env->ReleaseStringUTFChars(text,bytes);
    }
    if(env->ExceptionCheck())env->ExceptionClear();return true;
}
}
extern "C" int ps4java_gpu_java_durability(JNIEnv* env,void(*stage)(const char*)) {
    if(!env||state.started)return EINVAL;state.started=1;
    if(stage)stage("Java file durability local frame begin");
    if(env->PushLocalFrame(16)<0){exception(env);return state.code=ENOMEM;}state.pushed=1;
    jclass cls=env->FindClass("DurabilityProbe");
    if(exception(env)||!cls)state.code=EPROTO;
    else {
        jmethodID run=env->GetStaticMethodID(cls,"run","(Ljava/lang/String;)I");
        if(exception(env)||!run)state.code=EPROTO;
        else {
            jstring root=env->NewStringUTF("/data/ps4java/gpu-probe");
            if(exception(env)||!root){env->PopLocalFrame(nullptr);state.popped=1;return state.code=ENOMEM;}
            state.invoked=1;if(stage)stage("Java file durability invoke");
            state.checks=env->CallStaticIntMethod(cls,run,root);state.returned=1;
            state.code=exception(env)||state.checks!=31?EPROTO:0;
            if(!state.code){jmethodID count=env->GetStaticMethodID(cls,"checks","()I");
                if(exception(env)||!count)state.code=EPROTO;
                else {state.checks=env->CallStaticIntMethod(cls,count);if(exception(env)||state.checks!=39)state.code=EPROTO;}}
            if(stage)stage("Java file durability returned");
        }
    }
    env->PopLocalFrame(nullptr);state.popped=1;if(exception(env))state.code=EPROTO;
    if(stage)stage("Java file durability local frame end");return state.code;
}
extern "C" void ps4java_gpu_java_durability_json(FILE* file) {
    fprintf(file,",\"javaDurability\":{\"code\":%d,\"result\":%d,\"invoked\":%s,\"returned\":%s,\"localFramePushed\":%s,\"localFramePopped\":%s,\"exceptionType\":\"%s\"}",state.code,state.checks,state.invoked?"true":"false",state.returned?"true":"false",state.pushed?"true":"false",state.popped?"true":"false",state.type);
}
