#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>

namespace {
struct State {
    int code=ECANCELED,mask=0,counts[3]={},started=0,invoked=0,returned=0,pushed=0,popped=0;
    char exception[128]={},errors[3][128]={};
} state;
bool copy_type(JNIEnv* env,jstring value,char* output,size_t capacity) {
    if(!value)return false;
    const char* text=env->GetStringUTFChars(value,nullptr);
    if(!text)return false;
    size_t length=0;
    while(length<capacity-1 && text[length]) {
        char c=text[length];
        if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_'))break;
        ++length;
    }
    const bool valid=!text[length];
    if(valid){memcpy(output,text,length);output[length]=0;}
    env->ReleaseStringUTFChars(value,text);return valid;
}
bool exception(JNIEnv* env) {
    if(!env->ExceptionCheck())return false;
    jthrowable thrown=env->ExceptionOccurred();env->ExceptionClear();
    jclass type=thrown?env->GetObjectClass(thrown):nullptr;
    jclass klass=type&&!env->ExceptionCheck()?env->FindClass("java/lang/Class"):nullptr;
    jmethodID name=klass&&!env->ExceptionCheck()?env->GetMethodID(klass,"getName","()Ljava/lang/String;"):nullptr;
    jstring value=name&&!env->ExceptionCheck()?static_cast<jstring>(env->CallObjectMethod(type,name)):nullptr;
    if(value&&!env->ExceptionCheck())copy_type(env,value,state.exception,sizeof(state.exception));
    if(env->ExceptionCheck())env->ExceptionClear();
    return true;
}
}
extern "C" int ps4java_gpu_java_nio_filesystem(JNIEnv* env,const char* home,const char* output,void (*stage)(const char*)) {
    if(!env||!home||!output||state.started)return EINVAL;
    state.started=1;
    if(stage)stage("Java NIO filesystem local frame begin");
    if(env->PushLocalFrame(32)<0){exception(env);return state.code=ENOMEM;}
    state.pushed=1;
    jclass cls=env->FindClass("NioFilesystemProbe");
    if(exception(env)||!cls)state.code=EPROTO;
    else {
        jmethodID run=env->GetStaticMethodID(cls,"run","(Ljava/lang/String;Ljava/lang/String;)I");
        jmethodID count=!env->ExceptionCheck()?env->GetStaticMethodID(cls,"count","(I)I"):nullptr;
        jmethodID error=!env->ExceptionCheck()?env->GetStaticMethodID(cls,"error","(I)Ljava/lang/String;"):nullptr;
        if(exception(env)||!run||!count||!error)state.code=EPROTO;
        else {
            jstring java_home=env->NewStringUTF(home);
            jstring java_output=!env->ExceptionCheck()?env->NewStringUTF(output):nullptr;
            if(exception(env)||!java_home||!java_output)state.code=ENOMEM;
            else {
                state.invoked=1;if(stage)stage("Java NIO filesystem invoke");
                state.mask=env->CallStaticIntMethod(cls,run,java_home,java_output);state.returned=1;
                state.code=exception(env)||state.mask!=7?EPROTO:0;
                if(!state.exception[0]) {
                    const int expected[3]={7,20,8};
                    for(unsigned i=0;i<3;++i) {
                        state.counts[i]=env->CallStaticIntMethod(cls,count,static_cast<jint>(i));
                        if(exception(env)){state.code=EPROTO;break;}
                        jstring value=static_cast<jstring>(env->CallStaticObjectMethod(cls,error,static_cast<jint>(i)));
                        if(exception(env)||!value){state.code=EPROTO;break;}
                        if(!copy_type(env,value,state.errors[i],sizeof(state.errors[i]))||state.errors[i][0]||state.counts[i]!=expected[i])state.code=EPROTO;
                        env->DeleteLocalRef(value);
                        if(exception(env)){state.code=EPROTO;break;}
                    }
                }
                if(stage)stage("Java NIO filesystem returned");
            }
        }
    }
    env->PopLocalFrame(nullptr);state.popped=1;
    if(exception(env))state.code=EPROTO;
    if(stage)stage("Java NIO filesystem local frame end");
    return state.code;
}
extern "C" void ps4java_gpu_java_nio_filesystem_json(FILE* file) {
    fprintf(file,",\"nioFilesystem\":{\"code\":%d,\"mask\":%d,\"directoryChecks\":%d,\"streamChecks\":%d,\"cryptoChecks\":%d,\"invoked\":%s,\"returned\":%s,\"localFramePushed\":%s,\"localFramePopped\":%s,\"exceptionType\":\"%s\",\"failureTypes\":[\"%s\",\"%s\",\"%s\"]}",
        state.code,state.mask,state.counts[0],state.counts[1],state.counts[2],state.invoked?"true":"false",state.returned?"true":"false",state.pushed?"true":"false",state.popped?"true":"false",state.exception,state.errors[0],state.errors[1],state.errors[2]);
}
