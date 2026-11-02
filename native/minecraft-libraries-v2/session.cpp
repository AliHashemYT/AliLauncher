#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>

static struct {
    int code=ECANCELED, result=0, checks=0, started=0, invoked=0, returned=0, pushed=0, popped=0;
    char exception[128]={};
    char failure_types[8][128]={};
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

extern "C" int ps4java_gpu_java_minecraft_libraries(JNIEnv* env,void (*stage)(const char*)) {
    if(!env||state.started)return EINVAL;
    state.started=1;
    if(stage)stage("Java Minecraft libraries local frame begin");
    if(env->PushLocalFrame(32)<0) { exception(env); return state.code=ENOMEM; }
    state.pushed=1;
    jclass cls=env->FindClass("MinecraftLibrariesProbe");
    if(exception(env)||!cls)state.code=EPROTO;
    else {
        jmethodID method=env->GetStaticMethodID(cls,"run","()I");
        if(exception(env)||!method)state.code=EPROTO;
        else {
            state.invoked=1; if(stage)stage("Java Minecraft libraries invoke");
            state.result=env->CallStaticIntMethod(cls,method); state.returned=1;
            state.code=exception(env)||state.result!=255?EPROTO:0;
            if(!env->ExceptionCheck()&&state.exception[0]==0) {
                jfieldID checks=env->GetStaticFieldID(cls,"checks","I");
                jfieldID mask=!env->ExceptionCheck()?env->GetStaticFieldID(cls,"passedMask","I"):nullptr;
                jfieldID failures=!env->ExceptionCheck()?env->GetStaticFieldID(cls,"failureTypes","[Ljava/lang/String;"):nullptr;
                if(exception(env)||!checks||!mask||!failures)state.code=EPROTO;
                else {
                    state.checks=env->GetStaticIntField(cls,checks);
                    jint stored_mask=env->GetStaticIntField(cls,mask);
                    jobjectArray array=static_cast<jobjectArray>(env->GetStaticObjectField(cls,failures));
                    if(exception(env)||!array||env->GetArrayLength(array)!=8)state.code=EPROTO;
                    else for(unsigned i=0;i<8;++i) {
                        jstring value=static_cast<jstring>(env->GetObjectArrayElement(array,i));
                        if(exception(env)||!value) {state.code=EPROTO;break;}
                        const char* raw=env->GetStringUTFChars(value,nullptr);
                        if(exception(env)||!raw) {state.code=EPROTO;break;}
                        unsigned length=0;
                        for(;length<sizeof(state.failure_types[i])-1&&raw[length];++length) {
                            char c=raw[length];
                            if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_'))break;
                        }
                        if(raw[length])state.code=EPROTO;
                        else {
                            memcpy(state.failure_types[i],raw,length);
                            state.failure_types[i][length]=0;
                            if(length)state.code=EPROTO;
                        }
                        env->ReleaseStringUTFChars(value,raw);env->DeleteLocalRef(value);
                    }
                    if(exception(env)||stored_mask!=255||state.checks!=41)state.code=EPROTO;
                }
            }
            if(stage)stage("Java Minecraft libraries returned");
        }
    }
    env->PopLocalFrame(nullptr); state.popped=1;
    if(exception(env))state.code=EPROTO;
    if(stage)stage("Java Minecraft libraries local frame end");
    return state.code;
}

extern "C" void ps4java_gpu_java_minecraft_libraries_json(FILE* file) {
    fprintf(file,",\"minecraftLibraries\":{\"code\":%d,\"result\":%d,\"checks\":%d,\"invoked\":%s,\"returned\":%s,\"localFramePushed\":%s,\"localFramePopped\":%s,\"exceptionType\":\"%s\",\"failureTypes\":[",
        state.code,state.result,state.checks,state.invoked?"true":"false",state.returned?"true":"false",state.pushed?"true":"false",state.popped?"true":"false",state.exception);
    for(unsigned i=0;i<8;++i)fprintf(file,"%s\"%s\"",i?",":"",state.failure_types[i]);
    fputs("]}",file);
}
