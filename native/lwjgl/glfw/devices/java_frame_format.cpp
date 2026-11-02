#include "java_frame_runner.h"
#include "java_frame_session.h"
#include <errno.h>
#include <limits.h>
#include <stdio.h>

extern "C" int ps4jvm_java_frame_format(const Ps4LwjglJavaReport* r,int destroyed,char* out,size_t size) {
    if(!out||!size)return EINVAL;
    out[0]=0;
    if(!r||!r->jar_bytes||r->jar_bytes>1048576)return EINVAL;
    for(unsigned i=0;i<64;++i) {
        const char c=r->jar_sha256[i];
        if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return EINVAL;
    }
    if(r->jar_sha256[64])return EINVAL;
    for(unsigned i=0;i<sizeof(r->exception_type);++i) {
        const char c=r->exception_type[i];
        if(!c)break;
        if(i==sizeof(r->exception_type)-1||!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_'))return EINVAL;
    }
    long long v[17];
    for(int i=0;i<9;++i)v[i]=ps4java_java_frame_metric(i);
    for(int i=9;i<17;++i)v[i]=ps4java_java_frame_metric(i+91);
    const bool pass=destroyed==1&&r->code==0&&r->stage==6&&r->result==31&&
        r->input_verified==1&&r->frame_pushed==1&&r->frame_popped==1&&
        r->call_attempted==1&&r->call_returned==1&&r->exception_stage==0&&
        r->exception_cleared==0&&!r->exception_type[0]&&
        v[0]==1&&v[1]==1&&v[2]==0&&v[3]==0&&
        v[4]>=4&&v[4]<=10000&&v[5]==0&&v[6]==0&&v[7]==0&&v[8]>=0&&
        v[9]==v[4]&&v[10]==0&&v[11]>v[9]&&v[11]<LLONG_MAX&&
        (v[12]==0||v[12]==1)&&v[13]>0&&v[13]<=1920&&v[14]>0&&v[14]<=1080&&
        v[15]>=v[13]&&v[15]<=8192&&v[16]>0;
    const int n=snprintf(out,size,
        "{\"code\":%d,\"stage\":%d,\"exceptionStage\":%d,\"exceptionType\":\"%s\",\"inputVerified\":%s,"
        "\"localFramePushed\":%s,\"localFramePopped\":%s,\"exceptionCleared\":%s,\"callAttempted\":%s,\"callReturned\":%s,\"result\":%d,"
        "\"jarBytes\":%llu,\"jarSha256\":\"%s\",\"hardwareSource\":%s,\"nativeOpenCode\":%lld,\"nativeCloseCode\":%lld,"
        "\"presentedFrames\":%lld,\"presentationErrors\":%lld,\"lastPresentCode\":%lld,\"padErrors\":%lld,\"padConnections\":%lld,"
        "\"completedFrames\":%lld,\"pendingFlipId\":%lld,\"nextFlipId\":%lld,\"currentBuffer\":%lld,\"width\":%lld,\"height\":%lld,\"pitch\":%lld,\"elapsedMicros\":%lld,"
        "\"videoOutPresented\":%s,\"controllerEventsVerified\":false,\"physicalJavaInputVerified\":false,\"completeLwjglRuntime\":false,\"nativePlay\":false}",
        r->code,r->stage,r->exception_stage,r->exception_type,r->input_verified==1?"true":"false",
        r->frame_pushed==1?"true":"false",r->frame_popped==1?"true":"false",r->exception_cleared==1?"true":"false",
        r->call_attempted==1?"true":"false",r->call_returned==1?"true":"false",r->result,
        (unsigned long long)r->jar_bytes,r->jar_sha256,v[0]==1?"true":"false",v[2],v[3],
        v[4],v[5],v[6],v[7],v[8],v[9],v[10],v[11],v[12],v[13],v[14],v[15],v[16],pass?"true":"false");
    if(n<0||(size_t)n>=size){out[0]=0;return ERANGE;}
    return 0;
}
