#include "metadata_runner.h"
#include "../openjdk/probe_sha256.h"
#include <errno.h>
#include <stdio.h>
#include <string.h>

namespace {
bool absolute(const char* path) {
    if (!path || path[0] != '/' || !path[1]) return false;
    for(unsigned i=1; i<4096; ++i) if(!path[i]) return true;
    return false;
}
bool digest_shape(const char* value) {
    if (!value) return false;
    for (unsigned i=0; i<64; ++i)
        if (!((value[i]>='0' && value[i]<='9') || (value[i]>='a' && value[i]<='f'))) return false;
    return value[64]==0;
}
bool exception(JNIEnv* env, Ps4NioJavaReport* r, int stage) {
    if (!env->ExceptionCheck()) return false;
    r->exception_stage=stage;
    env->ExceptionClear();
    r->exception_cleared=!env->ExceptionCheck();
    return true;
}
}
extern "C" int ps4jvm_nio_java_metadata(JNIEnv* env, const unsigned char* bytes, size_t length,
    const char* expected, const char* first, const char* second, int64_t first_bytes,
    int64_t second_bytes, Ps4NioJavaReport* r, void (*trace)(const char*)) {
    if (!r) return EINVAL;
    *r={}; r->code=EINVAL;
    if (!env || !bytes || length<8 || length>65536 || !digest_shape(expected) ||
        !absolute(first) || !absolute(second) || !strcmp(first,second) ||
        first_bytes<=0 || second_bytes<=0) return r->code;
    r->stage=1;
    Ps4ProbeSha256 hash; hash.update(bytes,length); hash.finish(r->class_sha256);
    r->class_bytes=length;
    if (strcmp(expected,r->class_sha256) || memcmp(bytes,"\xca\xfe\xba\xbe",4) ||
        bytes[4] || bytes[5] || bytes[6] || bytes[7]!=61) return r->code=EPROTO;
    r->input_verified=1;
    // A previous failure belongs to the caller; never silently erase it.
    if (env->ExceptionCheck()) return r->code=EBUSY;
    r->stage=2;
    if (env->PushLocalFrame(16)!=JNI_OK) {
        exception(env,r,2); return r->code=ENOMEM;
    }
    r->frame_pushed=1;
    r->code=EPROTO;
    do {
        r->stage=3; if(trace)trace("NIO define verified Java metadata class");
        jclass probe=env->DefineClass("Ps4NioMetadataProbe",nullptr,
            reinterpret_cast<const jbyte*>(bytes),static_cast<jsize>(length));
        if (exception(env,r,3) || !probe) break;
        r->stage=4;
        jmethodID method=env->GetStaticMethodID(probe,"runMetadata","(Ljava/lang/String;Ljava/lang/String;JJ)I");
        if (exception(env,r,4) || !method) break;
        r->stage=5;
        jstring a=env->NewStringUTF(first);
        if(exception(env,r,5) || !a) break;
        jstring b=env->NewStringUTF(second);
        if(exception(env,r,5) || !b) break;
        r->stage=6; if(trace)trace("NIO Java file identities begin");
        jvalue args[4]={}; args[0].l=a; args[1].l=b; args[2].j=first_bytes; args[3].j=second_bytes;
        r->attempted=1;
        r->result=env->CallStaticIntMethodA(probe,method,args);
        r->returned=1;
        if(trace)trace("NIO Java file identities returned");
        if(exception(env,r,6) || r->result!=63) break;
        r->code=0; r->stage=7;
    } while(false);
    env->PopLocalFrame(nullptr); r->frame_popped=1;
    if(exception(env,r,8)) { r->code=EPROTO; r->stage=8; }
    return r->code;
}
extern "C" int ps4jvm_nio_java_format(const Ps4NioJavaReport* r, int destroyed,
    char* output, size_t capacity) {
    if(!output || !capacity) return EINVAL;
    output[0]=0;
    if(!r || !digest_shape(r->class_sha256) || r->class_bytes<8 || r->class_bytes>65536) return EINVAL;
    const bool passed=r->code==0 && r->stage==7 && r->exception_stage==0 &&
        r->input_verified==1 && r->frame_pushed==1 && r->frame_popped==1 &&
        r->attempted==1 && r->returned==1 && r->result==63 && r->exception_cleared==0 && destroyed==1;
    const int written=snprintf(output,capacity,
        "{\"code\":%d,\"stage\":%d,\"exceptionStage\":%d,\"inputVerified\":%s,"
        "\"attempted\":%s,\"returned\":%s,\"result\":%d,\"localFramePushed\":%s,"
        "\"localFramePopped\":%s,\"exceptionCleared\":%s,\"classBytes\":%llu,"
        "\"classSha256\":\"%s\",\"javaNioMetadataVerified\":%s,\"javaJarClasspathVerified\":false}",
        r->code,r->stage,r->exception_stage,r->input_verified==1?"true":"false",
        r->attempted==1?"true":"false",r->returned==1?"true":"false",r->result,
        r->frame_pushed==1?"true":"false",r->frame_popped==1?"true":"false",
        r->exception_cleared==1?"true":"false",static_cast<unsigned long long>(r->class_bytes),
        r->class_sha256,passed?"true":"false");
    if(written<0 || static_cast<size_t>(written)>=capacity) {output[0]=0;return ERANGE;}
    return 0;
}
