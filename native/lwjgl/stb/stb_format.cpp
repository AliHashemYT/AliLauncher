#include "stb_runner.h"
#include <errno.h>
#include <stdio.h>
extern "C" int ps4jvm_java_stb_format(const Ps4LwjglJavaReport* r,int destroyed,char* out,size_t size) {
    if(!out||!size)return EINVAL;out[0]=0;if(!r||!r->jar_bytes||r->jar_bytes>1048576)return EINVAL;
    for(unsigned i=0;i<64;++i){char c=r->jar_sha256[i];if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return EINVAL;}
    if(r->jar_sha256[64])return EINVAL;
    for(unsigned i=0;i<sizeof(r->exception_type);++i){char c=r->exception_type[i];if(!c)break;
        if(i==sizeof(r->exception_type)-1||!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_'))return EINVAL;}
    const bool pass=destroyed==1&&r->code==0&&r->stage==6&&r->result==255&&r->input_verified==1&&r->frame_pushed==1&&r->frame_popped==1&&
        r->call_attempted==1&&r->call_returned==1&&r->exception_stage==0&&r->exception_cleared==0&&!r->exception_type[0];
    int n=snprintf(out,size,"{\"code\":%d,\"stage\":%d,\"exceptionStage\":%d,\"exceptionType\":\"%s\",\"inputVerified\":%s,"
        "\"localFramePushed\":%s,\"localFramePopped\":%s,\"exceptionCleared\":%s,\"callAttempted\":%s,\"callReturned\":%s,\"result\":%d,"
        "\"jarBytes\":%llu,\"jarSha256\":\"%s\",\"javaStbVerified\":%s,\"truetypeGlyphRenderingVerified\":false,"
        "\"controllerEventsVerified\":false,\"videoOutPresented\":false,\"completeLwjglRuntime\":false,\"nativePlay\":false}",
        r->code,r->stage,r->exception_stage,r->exception_type,r->input_verified==1?"true":"false",r->frame_pushed==1?"true":"false",r->frame_popped==1?"true":"false",
        r->exception_cleared==1?"true":"false",r->call_attempted==1?"true":"false",r->call_returned==1?"true":"false",r->result,
        (unsigned long long)r->jar_bytes,r->jar_sha256,pass?"true":"false");
    if(n<0||(size_t)n>=size){out[0]=0;return ERANGE;}return 0;
}
