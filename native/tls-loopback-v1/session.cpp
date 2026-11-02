#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
namespace {
struct State {
    int code=ECANCELED,result=0,checks=0,started=0,invoked=0,returned=0,pushed=0,popped=0;
    int registered=0,unregistered=0,checkpoint_count=0,checkpoint_error=0;
    char type[128]={};void(*stage)(const char*)=nullptr;
} state;
bool exception(JNIEnv* env) {
    if(!env->ExceptionCheck())return false;
    jthrowable value=env->ExceptionOccurred();env->ExceptionClear();
    jclass cls=value?env->GetObjectClass(value):nullptr;
    jclass klass=cls&&!env->ExceptionCheck()?env->FindClass("java/lang/Class"):nullptr;
    jmethodID name=klass&&!env->ExceptionCheck()?env->GetMethodID(klass,"getName","()Ljava/lang/String;"):nullptr;
    jstring text=name&&!env->ExceptionCheck()?static_cast<jstring>(env->CallObjectMethod(cls,name)):nullptr;
    const char* bytes=text&&!env->ExceptionCheck()?env->GetStringUTFChars(text,nullptr):nullptr;
    if(bytes) {
        size_t n=0;while(n<sizeof(state.type)-1&&bytes[n]) {
            char c=bytes[n];if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_'))break;++n;
        }
        if(!bytes[n]&&!state.type[0])memcpy(state.type,bytes,n+1);
        env->ReleaseStringUTFChars(text,bytes);
    }
    if(env->ExceptionCheck())env->ExceptionClear();return true;
}
void JNICALL checkpoint(JNIEnv*,jclass,jint phase) {
    if(!state.registered||!state.invoked||state.returned||phase!=state.checkpoint_count+1||phase<1||phase>15)state.checkpoint_error=1;
    else ++state.checkpoint_count;
    if(state.stage){char text[80];snprintf(text,sizeof(text),"Java TLS checkpoint %d",static_cast<int>(phase));state.stage(text);}
}
}
extern "C" int ps4java_gpu_java_tls(JNIEnv* env,void(*stage)(const char*)) {
    if(!env||state.started)return EINVAL;state.started=1;state.stage=stage;
    if(stage)stage("Java TLS local frame begin");
    if(env->PushLocalFrame(24)<0){exception(env);state.stage=nullptr;return state.code=ENOMEM;}state.pushed=1;
    jclass cls=env->FindClass("TlsLoopbackProbe");
    if(exception(env)||!cls)state.code=EPROTO;
    else {
        JNINativeMethod method={const_cast<char*>("checkpoint"),const_cast<char*>("(I)V"),reinterpret_cast<void*>(&checkpoint)};
        int code=env->RegisterNatives(cls,&method,1);
        if(exception(env)||code)state.code=EPROTO;
        else {
            state.registered=1;if(stage)stage("Java TLS checkpoint registered");
            jmethodID run=env->GetStaticMethodID(cls,"run","()I");
            bool lookup_error=exception(env)||!run;
            jmethodID counts=lookup_error?nullptr:env->GetStaticMethodID(cls,"checks","()I");
            if(exception(env)||lookup_error||!counts)state.code=EPROTO;
            else {
                state.invoked=1;if(stage)stage("Java TLS invoke");
                state.result=env->CallStaticIntMethod(cls,run);state.returned=1;
                bool failed=exception(env);if(stage)stage("Java TLS returned");
                state.checks=env->CallStaticIntMethod(cls,counts);failed=exception(env)||failed;
                state.code=failed||state.result!=127||state.checks!=53||state.checkpoint_count!=15||state.checkpoint_error?EPROTO:0;
            }
            int cleanup=env->UnregisterNatives(cls);state.unregistered=cleanup==0;
            if(exception(env)||cleanup)state.code=EPROTO;
            if(stage)stage("Java TLS checkpoint unregistered");
        }
    }
    env->PopLocalFrame(nullptr);state.popped=1;if(exception(env))state.code=EPROTO;
    if(stage)stage("Java TLS local frame end");state.stage=nullptr;return state.code;
}
extern "C" void ps4java_gpu_java_tls_json(FILE* file) {
    fprintf(file,",\"javaTls\":{\"code\":%d,\"result\":%d,\"checks\":%d,\"invoked\":%s,\"returned\":%s,\"localFramePushed\":%s,\"localFramePopped\":%s,\"checkpointRegistered\":%s,\"checkpointUnregistered\":%s,\"checkpoints\":%d,\"checkpointError\":%s,\"exceptionType\":\"%s\"}",state.code,state.result,state.checks,state.invoked?"true":"false",state.returned?"true":"false",state.pushed?"true":"false",state.popped?"true":"false",state.registered?"true":"false",state.unregistered?"true":"false",state.checkpoint_count,state.checkpoint_error?"true":"false",state.type);
}
