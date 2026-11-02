#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
namespace {
struct State {
    int code=ECANCELED, checks=0, started=0, invoked=0, returned=0, pushed=0, popped=0;
    char type[128]={};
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
extern "C" int ps4java_gpu_java_minecraft_entry(JNIEnv* env,void(*stage)(const char*),const char* client) {
    if(!env||!client||state.started)return EINVAL;state.started=1;
    if(stage)stage("Java MINECRAFT ENTRY local frame begin");
    if(env->PushLocalFrame(16)<0){exception(env);return state.code=ENOMEM;}state.pushed=1;
    jclass cls=env->FindClass("MinecraftEntryProbe");
    if(exception(env)||!cls)state.code=EPROTO;
    else {
        jmethodID run=env->GetStaticMethodID(cls,"run","(Ljava/lang/String;)I");
        if(exception(env)||!run)state.code=EPROTO;
        else {
            jstring path=env->NewStringUTF(client);
            if(exception(env)||!path)state.code=ENOMEM;
            else {
                state.invoked=1;if(stage)stage("Java MINECRAFT ENTRY invoke");
                state.checks=env->CallStaticIntMethod(cls,run,path);state.returned=1;
                state.code=exception(env)||state.checks!=8?EPROTO:0;
                if(stage)stage("Java MINECRAFT ENTRY returned");
            }
        }
    }
    env->PopLocalFrame(nullptr);state.popped=1;if(exception(env))state.code=EPROTO;
    if(stage)stage("Java MINECRAFT ENTRY local frame end");return state.code;
}
extern "C" void ps4java_gpu_java_minecraft_entry_json(FILE* file) {
    fprintf(file,",\"javaMinecraftEntry\":{\"code\":%d,\"result\":%d,\"invoked\":%s,\"returned\":%s,\"localFramePushed\":%s,\"localFramePopped\":%s,\"exceptionType\":\"%s\"}",state.code,state.checks,state.invoked?"true":"false",state.returned?"true":"false",state.pushed?"true":"false",state.popped?"true":"false",state.type);
}
