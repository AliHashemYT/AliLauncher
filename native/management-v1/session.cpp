#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>

static struct {
    int code=ECANCELED, result=0, invoked=0, returned=0, pushed=0, popped=0;
    char exception[128]={};
} state;

static bool exception(JNIEnv* env) {
    if(!env->ExceptionCheck())return false;
    jthrowable thrown=env->ExceptionOccurred(); env->ExceptionClear();
    if(thrown) {
        jclass type=env->GetObjectClass(thrown);
        jclass klass=!env->ExceptionCheck()?env->FindClass("java/lang/Class"):nullptr;
        jmethodID name=klass&&!env->ExceptionCheck()?env->GetMethodID(klass,"getName","()Ljava/lang/String;"):nullptr;
        jstring value=name&&!env->ExceptionCheck()?static_cast<jstring>(env->CallObjectMethod(type,name)):nullptr;
        if(value&&!env->ExceptionCheck()) {
            const char* raw=env->GetStringUTFChars(value,nullptr);
            if(raw) {
                unsigned i=0;
                for(;i<sizeof(state.exception)-1&&raw[i];++i) {
                    char c=raw[i];
                    if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_'))break;
                    state.exception[i]=c;
                }
                state.exception[i]=0; env->ReleaseStringUTFChars(value,raw);
            }
        }
    }
    if(env->ExceptionCheck())env->ExceptionClear();
    return true;
}

extern "C" int ps4java_gpu_java_management(JNIEnv* env,void (*stage)(const char*)) {
    if(!env||state.invoked)return EINVAL;
    if(stage)stage("Java management local frame begin");
    if(env->PushLocalFrame(32)<0) { exception(env); return state.code=ENOMEM; }
    state.pushed=1;
    jclass cls=env->FindClass("ManagementProbe");
    if(exception(env)||!cls)state.code=EPROTO;
    else {
        jmethodID method=env->GetStaticMethodID(cls,"run","()I");
        if(exception(env)||!method)state.code=EPROTO;
        else {
            state.invoked=1; if(stage)stage("Java management invoke");
            state.result=env->CallStaticIntMethod(cls,method); state.returned=1;
            state.code=exception(env)||state.result!=19?EPROTO:0;
            if(stage)stage("Java management returned");
        }
    }
    env->PopLocalFrame(nullptr); state.popped=1;
    if(exception(env))state.code=EPROTO;
    if(stage)stage("Java management local frame end");
    return state.code;
}

extern "C" void ps4java_gpu_java_management_json(FILE* file) {
    fprintf(file,",\"javaManagement\":{\"code\":%d,\"result\":%d,\"invoked\":%s,\"returned\":%s,\"localFramePushed\":%s,\"localFramePopped\":%s,\"exceptionType\":\"%s\"}",
        state.code,state.result,state.invoked?"true":"false",state.returned?"true":"false",state.pushed?"true":"false",state.popped?"true":"false",state.exception);
}
