#include "archive_runner.h"
#include "../openjdk/probe_sha256.h"
#include <errno.h>
#include <stdio.h>
#include <string.h>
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
bool exception(JNIEnv* env, Ps4ArchiveJavaReport* r, int stage) {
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
extern "C" int ps4jvm_archive_java(JNIEnv* env,const unsigned char* bytes,size_t length,const char* expected,
    const char* jar,uint64_t jar_bytes,const char* jar_sha,Ps4ArchiveJavaReport* r,void(*trace)(const char*)) {
    if(!r)return EINVAL;*r={};r->code=EINVAL;
    if(!env||!bytes||length<8||length>65536||!digest_shape(expected)||!digest_shape(jar_sha)||
        !absolute(jar)||!jar_bytes||jar_bytes>1048576)return r->code;
    r->stage=1;r->class_bytes=length;r->jar_bytes=jar_bytes;
    Ps4ProbeSha256 hash;hash.update(bytes,length);hash.finish(r->class_sha256);
    if(strcmp(expected,r->class_sha256)||memcmp(bytes,"\xca\xfe\xba\xbe",4)||
        bytes[4]||bytes[5]||bytes[6]||bytes[7]!=61)return r->code=EPROTO;
    FILE* file=fopen(jar,"rb");if(!file)return r->code=errno?errno:EIO;
    Ps4ProbeSha256 archive;unsigned char buffer[4096];uint64_t total=0;size_t count=0;
    while((count=fread(buffer,1,sizeof(buffer),file))!=0) {
        total+=count;if(total>jar_bytes)break;archive.update(buffer,count);
    }
    const bool failed=ferror(file)!=0;const int close=fclose(file);
    archive.finish(r->jar_sha256);
    if(failed||close||total!=jar_bytes||strcmp(jar_sha,r->jar_sha256))return r->code=EPROTO;
    r->input_verified=1;
    if(env->ExceptionCheck())return r->code=EBUSY;
    r->stage=2;
    if(env->PushLocalFrame(16)!=JNI_OK){exception(env,r,2);return r->code=ENOMEM;}
    r->frame_pushed=1;r->code=EPROTO;
    do {
        r->stage=3;if(trace)trace("JAR define verified Java archive probe");
        jclass probe=env->DefineClass("Ps4JavaArchiveProbe",nullptr,reinterpret_cast<const jbyte*>(bytes),static_cast<jsize>(length));
        if(exception(env,r,3)||!probe)break;
        r->stage=4;
        jmethodID read=env->GetStaticMethodID(probe,"runArchiveRead","(Ljava/lang/String;)I");
        if(exception(env,r,4)||!read)break;
        jmethodID load=env->GetStaticMethodID(probe,"runClasspathLoad","(Ljava/lang/String;)I");
        if(exception(env,r,4)||!load)break;
        r->stage=5;jstring path=env->NewStringUTF(jar);if(exception(env,r,5)||!path)break;
        jvalue arg={};arg.l=path;
        r->stage=6;r->read_attempted=1;if(trace)trace("JAR Java ZipFile read begin");
        r->read_result=env->CallStaticIntMethodA(probe,read,&arg);r->read_returned=1;
        if(trace)trace("JAR Java ZipFile read returned");
        if(exception(env,r,6)||r->read_result!=8192)break;
        r->stage=7;r->load_attempted=1;if(trace)trace("JAR system class loader begin");
        r->load_result=env->CallStaticIntMethodA(probe,load,&arg);r->load_returned=1;
        if(trace)trace("JAR system class loader returned");
        if(exception(env,r,7)||r->load_result!=900)break;
        r->stage=9;r->code=0;
    }while(false);
    env->PopLocalFrame(nullptr);r->frame_popped=1;
    if(exception(env,r,10)){r->code=EPROTO;r->stage=10;}
    return r->code;
}
extern "C" int ps4jvm_archive_java_format(const Ps4ArchiveJavaReport* r,int destroyed,char* output,size_t capacity) {
    if(!output||!capacity)return EINVAL;output[0]=0;
    if(!r||!digest_shape(r->class_sha256)||!digest_shape(r->jar_sha256)||
        r->class_bytes<8||r->class_bytes>65536||!r->jar_bytes||r->jar_bytes>1048576)return EINVAL;
    // Only formatter-safe exception class names can appear in the JSON string.
    for(unsigned i=0;i<sizeof(r->exception_type);++i) {
        char ch=r->exception_type[i];if(!ch)break;
        if(i==sizeof(r->exception_type)-1||!((ch>='A'&&ch<='Z')||(ch>='a'&&ch<='z')||(ch>='0'&&ch<='9')||ch=='.'||ch=='$'||ch=='_'))return EINVAL;
    }
    const bool passed=r->code==0&&r->stage==9&&r->exception_stage==0&&r->exception_cleared==0&&
        r->exception_type[0]==0&&r->input_verified==1&&r->frame_pushed==1&&r->frame_popped==1&&
        r->read_attempted==1&&r->read_returned==1&&r->read_result==8192&&
        r->load_attempted==1&&r->load_returned==1&&r->load_result==900&&destroyed==1;
    int n=snprintf(output,capacity,"{\"code\":%d,\"stage\":%d,\"exceptionStage\":%d,\"exceptionType\":\"%s\","
        "\"inputVerified\":%s,\"localFramePushed\":%s,\"localFramePopped\":%s,\"exceptionCleared\":%s,"
        "\"readAttempted\":%s,\"readReturned\":%s,\"readResult\":%d,\"loadAttempted\":%s,\"loadReturned\":%s,\"loadResult\":%d,"
        "\"classBytes\":%llu,\"classSha256\":\"%s\",\"jarBytes\":%llu,\"jarSha256\":\"%s\",\"javaJarClasspathVerified\":%s}",
        r->code,r->stage,r->exception_stage,r->exception_type,r->input_verified==1?"true":"false",
        r->frame_pushed==1?"true":"false",r->frame_popped==1?"true":"false",r->exception_cleared==1?"true":"false",
        r->read_attempted==1?"true":"false",r->read_returned==1?"true":"false",r->read_result,
        r->load_attempted==1?"true":"false",r->load_returned==1?"true":"false",r->load_result,
        static_cast<unsigned long long>(r->class_bytes),r->class_sha256,static_cast<unsigned long long>(r->jar_bytes),r->jar_sha256,passed?"true":"false");
    if(n<0||static_cast<size_t>(n)>=capacity){output[0]=0;return ERANGE;}return 0;
}
