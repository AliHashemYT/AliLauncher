#include "java_runner.h"
#include "../../openjdk/probe_sha256.h"
#include <errno.h>
#include <stdio.h>
#include <string.h>
// Validation and bounded exception reporting follow the tested archive runner.
namespace {
bool digest_shape(const char* value) {
    if (!value) return false;
    for(unsigned i=0;i<64;++i)
        if(!((value[i]>='0'&&value[i]<='9')||(value[i]>='a'&&value[i]<='f')))return false;
    return value[64]==0;
}
bool absolute(const char* path) {
    if(!path)return false;
    bool root=path[0]=='/' && path[1];
#ifdef _WIN32
    root=root || (((path[0]>='A'&&path[0]<='Z')||(path[0]>='a'&&path[0]<='z'))&&path[1]==':'&&path[2]=='/');
#endif
    if(!root)return false;
    for(unsigned i=1;i<4096;++i)if(!path[i])return true;
    return false;
}
bool exception(JNIEnv* env, Ps4LwjglJavaReport* r, int stage) {
    if(!env->ExceptionCheck())return false;
    jthrowable thrown=env->ExceptionOccurred(); env->ExceptionClear();
    r->exception_stage=stage;
    // Export the exception's class name only, never its message or stack contents.
    if(thrown) {
        jclass cls=env->GetObjectClass(thrown);
        jclass type=nullptr; jmethodID method=nullptr; jstring name=nullptr;
        if(!env->ExceptionCheck()&&cls)type=env->FindClass("java/lang/Class");
        if(!env->ExceptionCheck()&&type)method=env->GetMethodID(type,"getName","()Ljava/lang/String;");
        if(!env->ExceptionCheck()&&method)name=static_cast<jstring>(env->CallObjectMethod(cls,method));
        if(!env->ExceptionCheck()&&name) {
            const char* raw=env->GetStringUTFChars(name,nullptr);
            if(raw) {
                unsigned i=0;for(;i<sizeof(r->exception_type)-1&&raw[i];++i) {
                    const char ch=raw[i];
                    if(!((ch>='A'&&ch<='Z')||(ch>='a'&&ch<='z')||(ch>='0'&&ch<='9')||ch=='.'||ch=='$'||ch=='_'))break;
                    r->exception_type[i]=ch;
                }
                r->exception_type[i]=0;env->ReleaseStringUTFChars(name,raw);
            }
        }
    }
    if(env->ExceptionCheck())env->ExceptionClear();
    r->exception_cleared=!env->ExceptionCheck();return true;
}
}

extern "C" int ps4jvm_lwjgl_java(JNIEnv* env,const char* jar,uint64_t bytes,const char* expected,
    Ps4LwjglJavaReport* r,void(*trace)(const char*)) {
    if(!r)return EINVAL;*r={};r->code=EINVAL;
    if(!env||!absolute(jar)||!bytes||bytes>1048576||!digest_shape(expected))return r->code;
    r->stage=1;r->jar_bytes=bytes;
    FILE* file=fopen(jar,"rb");if(!file)return r->code=errno?errno:EIO;
    Ps4ProbeSha256 hash;unsigned char buffer[4096];uint64_t total=0;size_t count;
    while((count=fread(buffer,1,sizeof(buffer),file))!=0){total+=count;if(total>bytes)break;hash.update(buffer,count);}
    bool failed=ferror(file)!=0;int closed=fclose(file);hash.finish(r->jar_sha256);
    if(failed||closed||total!=bytes||strcmp(expected,r->jar_sha256))return r->code=EPROTO;
    r->input_verified=1;
    if(env->ExceptionCheck())return r->code=EBUSY;
    r->stage=2;if(env->PushLocalFrame(16)!=JNI_OK){exception(env,r,2);return r->code=ENOMEM;}
    r->frame_pushed=1;r->code=EPROTO;
    do {
        r->stage=3;if(trace)trace("LWJGL system class loader begin");
        jclass loader_class=env->FindClass("java/lang/ClassLoader");if(exception(env,r,3)||!loader_class)break;
        jmethodID get_loader=env->GetStaticMethodID(loader_class,"getSystemClassLoader","()Ljava/lang/ClassLoader;");
        if(exception(env,r,3)||!get_loader)break;
        jobject loader=env->CallStaticObjectMethod(loader_class,get_loader);if(exception(env,r,3)||!loader)break;
        jmethodID load=env->GetMethodID(loader_class,"loadClass","(Ljava/lang/String;)Ljava/lang/Class;");
        if(exception(env,r,3)||!load)break;
        jstring name=env->NewStringUTF("org.lwjgl.system.Ps4LwjglJavaProbe");if(exception(env,r,3)||!name)break;
        jvalue argument={};argument.l=name;
        jclass probe=static_cast<jclass>(env->CallObjectMethodA(loader,load,&argument));if(exception(env,r,3)||!probe)break;
        r->stage=4;jmethodID method=env->GetStaticMethodID(probe,"runCore","(Ljava/lang/String;)I");
        if(exception(env,r,4)||!method)break;
        jstring path=env->NewStringUTF(jar);if(exception(env,r,4)||!path)break;
        argument.l=path;r->stage=5;r->call_attempted=1;if(trace)trace("LWJGL actual Java core calls begin");
        r->result=env->CallStaticIntMethodA(probe,method,&argument);r->call_returned=1;
        if(trace)trace("LWJGL actual Java core calls returned");
        if(exception(env,r,5)||r->result!=255)break;
        r->stage=6;r->code=0;
    }while(false);
    env->PopLocalFrame(nullptr);r->frame_popped=1;
    if(exception(env,r,7)){r->code=EPROTO;r->stage=7;}
    return r->code;
}
extern "C" int ps4jvm_lwjgl_java_format(const Ps4LwjglJavaReport* r,const Ps4LwjglHookReport* hook,int destroyed,char* out,size_t capacity) {
    if(!out||!capacity)return EINVAL;out[0]=0;
    if(!r||!hook||!digest_shape(r->jar_sha256)||!r->jar_bytes||r->jar_bytes>1048576)return EINVAL;
    for(unsigned i=0;i<sizeof(r->exception_type);++i){char ch=r->exception_type[i];if(!ch)break;
        if(i==sizeof(r->exception_type)-1||!((ch>='A'&&ch<='Z')||(ch>='a'&&ch<='z')||(ch>='0'&&ch<='9')||ch=='.'||ch=='$'||ch=='_'))return EINVAL;}
    bool passed=r->code==0&&r->stage==6&&!r->exception_stage&&!r->exception_cleared&&!r->exception_type[0]&&
        r->input_verified==1&&r->frame_pushed==1&&r->frame_popped==1&&r->call_attempted==1&&r->call_returned==1&&r->result==255&&
        hook->load_calls==1&&hook->env_code==JNI_OK&&hook->env_valid==1&&hook->load_returned==1&&hook->load_code==JNI_VERSION_1_8&&hook->upstream_code==JNI_VERSION_1_6&&destroyed==1;
    int n=snprintf(out,capacity,"{\"code\":%d,\"stage\":%d,\"exceptionStage\":%d,\"exceptionType\":\"%s\",\"inputVerified\":%s,"
        "\"localFramePushed\":%s,\"localFramePopped\":%s,\"exceptionCleared\":%s,\"callAttempted\":%s,\"callReturned\":%s,\"result\":%d,"
        "\"jarBytes\":%llu,\"jarSha256\":\"%s\",\"onLoadCalls\":%d,\"onLoadEnvCode\":%d,\"onLoadEnvValid\":%s,"
        "\"onLoadReturned\":%s,\"onLoadCode\":%d,\"onLoadUpstreamCode\":%d,\"onUnloadCalls\":%d,\"javaLwjglCoreVerified\":%s,\"completeLwjglRuntime\":false}",
        r->code,r->stage,r->exception_stage,r->exception_type,r->input_verified==1?"true":"false",r->frame_pushed==1?"true":"false",
        r->frame_popped==1?"true":"false",r->exception_cleared==1?"true":"false",r->call_attempted==1?"true":"false",r->call_returned==1?"true":"false",
        r->result,static_cast<unsigned long long>(r->jar_bytes),r->jar_sha256,hook->load_calls,hook->env_code,hook->env_valid==1?"true":"false",
        hook->load_returned==1?"true":"false",hook->load_code,hook->upstream_code,hook->unload_calls,passed?"true":"false");
    if(n<0||static_cast<size_t>(n)>=capacity){out[0]=0;return ERANGE;}return 0;
}
