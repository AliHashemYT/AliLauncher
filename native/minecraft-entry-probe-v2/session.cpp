#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include "file_hash.hpp"
namespace {
struct State {
    int code=ECANCELED, checks=0, started=0, invoked=0, returned=0, pushed=0, popped=0;
    char type[128]={};
} state;
const char* active_client=nullptr;
void (*active_stage)(const char*)=nullptr;
int phase=0, hash_calls=0;
bool checkpoint_failed=false;
void JNICALL checkpoint(JNIEnv* env,jclass,jint next) {
    if(!active_client || next!=phase+1 || next<1 || next>8) {
        checkpoint_failed=true;
        jclass error=env->FindClass("java/lang/IllegalStateException");
        if(error)env->ThrowNew(error,"Entry checkpoint order");
        return;
    }
    phase=next;
    const char* names[]={"", "Minecraft entry path begin", "Minecraft entry hash begin",
        "Minecraft entry hash complete", "Minecraft entry loader begin",
        "Minecraft entry class resolved", "Minecraft entry Main invoke",
        "Minecraft entry required options verified", "Minecraft entry loader closed"};
    if(active_stage)active_stage(names[next]);
}
jboolean JNICALL verify_client(JNIEnv* env,jclass,jstring filename) {
    if(!active_client || !filename || phase!=2 || hash_calls++)return JNI_FALSE;
    const char* path=env->GetStringUTFChars(filename,nullptr);
    if(!path)return JNI_FALSE;
    uint64_t observed=0;
    int code=strcmp(path,active_client)?EINVAL:ps4java_entry_file_hash(path,23028853,
        "56b71336d2b4fdffd197f56595b0da93e32a946f78f382a299b8f4b92758bb0f",&observed);
    env->ReleaseStringUTFChars(filename,path);
    return !env->ExceptionCheck() && !code && observed==23028853?JNI_TRUE:JNI_FALSE;
}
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
        JNINativeMethod methods[]={
            {const_cast<char*>("verifyClient"),const_cast<char*>("(Ljava/lang/String;)Z"),reinterpret_cast<void*>(&verify_client)},
            {const_cast<char*>("checkpoint"),const_cast<char*>("(I)V"),reinterpret_cast<void*>(&checkpoint)}
        };
        int registered=env->RegisterNatives(cls,methods,2);
        if(exception(env)||registered) {state.code=EPROTO;env->PopLocalFrame(nullptr);state.popped=1;
            if(stage)stage("Java MINECRAFT ENTRY local frame end");return state.code;}
        active_client=client;active_stage=stage;
        jmethodID run=env->GetStaticMethodID(cls,"run","(Ljava/lang/String;)I");
        if(exception(env)||!run)state.code=EPROTO;
        else {
            jstring path=env->NewStringUTF(client);
            if(exception(env)||!path)state.code=ENOMEM;
            else {
                state.invoked=1;if(stage)stage("Java MINECRAFT ENTRY invoke");
                state.checks=env->CallStaticIntMethod(cls,run,path);state.returned=1;
                state.code=exception(env)||state.checks!=8||phase!=8||hash_calls!=1||checkpoint_failed?EPROTO:0;
                if(stage)stage("Java MINECRAFT ENTRY returned");
            }
        }
        active_client=nullptr;active_stage=nullptr;
        int unregistered=env->UnregisterNatives(cls);
        if(exception(env)||unregistered)state.code=EPROTO;
    }
    env->PopLocalFrame(nullptr);state.popped=1;if(exception(env))state.code=EPROTO;
    if(stage)stage("Java MINECRAFT ENTRY local frame end");return state.code;
}
extern "C" void ps4java_gpu_java_minecraft_entry_json(FILE* file) {
    fprintf(file,",\"javaMinecraftEntry\":{\"code\":%d,\"result\":%d,\"invoked\":%s,\"returned\":%s,\"localFramePushed\":%s,\"localFramePopped\":%s,\"exceptionType\":\"%s\"}",state.code,state.checks,state.invoked?"true":"false",state.returned?"true":"false",state.pushed?"true":"false",state.popped?"true":"false",state.type);
}
