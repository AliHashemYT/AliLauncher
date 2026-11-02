#include "gl_runner.h"
#include <errno.h>
#include <stdio.h>
namespace {
bool shape(const char* text) {
    for(unsigned i=0;i<64;++i)if(!((text[i]>='0'&&text[i]<='9')||(text[i]>='a'&&text[i]<='f')))return false;
    return text[64]==0;
}
}
extern "C" int ps4jvm_java_gl_format(const Ps4JavaGLReport* value,int destroyed,char* out,size_t size) {
    if(!out||!size)return EINVAL;out[0]=0;
    if(!value)return EINVAL;
    const auto& r=value->invocation;
    if(!shape(r.jar_sha256)||!shape(value->core_sha)||!shape(value->gl_sha)||!r.jar_bytes||!value->core_bytes||!value->gl_bytes)return EINVAL;
    for(unsigned i=0;i<sizeof(r.exception_type);++i){char c=r.exception_type[i];if(!c)break;
        if(i==sizeof(r.exception_type)-1||!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_'))return EINVAL;}
    bool passed=destroyed==1 && value->fixtures_verified==1 && r.code==0 && r.stage==6 && r.result==511 &&
        r.input_verified==1 && r.frame_pushed==1 && r.frame_popped==1 && r.call_attempted==1 && r.call_returned==1 &&
        !r.exception_stage && !r.exception_cleared && !r.exception_type[0];
    int n=snprintf(out,size,"{\"code\":%d,\"stage\":%d,\"exceptionStage\":%d,\"exceptionType\":\"%s\","
        "\"fixturesVerified\":%s,\"inputVerified\":%s,\"localFramePushed\":%s,\"localFramePopped\":%s,"
        "\"exceptionCleared\":%s,\"callAttempted\":%s,\"callReturned\":%s,\"result\":%d,"
        "\"jarBytes\":%llu,\"jarSha256\":\"%s\",\"coreJarBytes\":%llu,\"coreJarSha256\":\"%s\","
        "\"glJarBytes\":%llu,\"glJarSha256\":\"%s\",\"javaOpenGLVerified\":%s,\"completeLwjglRuntime\":false}",
        r.code,r.stage,r.exception_stage,r.exception_type,value->fixtures_verified==1?"true":"false",r.input_verified==1?"true":"false",
        r.frame_pushed==1?"true":"false",r.frame_popped==1?"true":"false",r.exception_cleared==1?"true":"false",
        r.call_attempted==1?"true":"false",r.call_returned==1?"true":"false",r.result,
        (unsigned long long)r.jar_bytes,r.jar_sha256,(unsigned long long)value->core_bytes,value->core_sha,
        (unsigned long long)value->gl_bytes,value->gl_sha,passed?"true":"false");
    if(n<0||(size_t)n>=size){out[0]=0;return ERANGE;}return 0;
}
