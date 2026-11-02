#include "java_input_runner.h"
#include "java_input_session.h"
#include <errno.h>
#include <stdio.h>
extern "C" int ps4jvm_java_physical_input_format(const Ps4LwjglJavaReport* r,int destroyed,char* out,size_t size){
    if(!out||!size)return EINVAL;out[0]=0;if(!r||!r->jar_bytes||r->jar_bytes>1048576)return EINVAL;
    for(unsigned i=0;i<64;++i){char c=r->jar_sha256[i];if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return EINVAL;}
    if(r->jar_sha256[64])return EINVAL;
    for(unsigned i=0;i<sizeof(r->exception_type);++i){char c=r->exception_type[i];if(!c)break;if(i==sizeof(r->exception_type)-1||!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_'))return EINVAL;}
    long long values[19];for(int i=0;i<19;++i)values[i]=ps4java_java_input_metric(i);
    bool pass=destroyed==1 && r->code==0 && r->stage==6 && r->result==255 && r->input_verified==1 && r->frame_pushed==1 && r->frame_popped==1 &&
        r->call_attempted==1 && r->call_returned==1 && !r->exception_stage && !r->exception_cleared && !r->exception_type[0] &&
        values[0]==1 && values[1]==1 && values[2]==0 && values[3]==0 && values[4]==15 && (values[5]&3)==3 &&
        values[6]>0 && values[7]>0 && values[8]>0 && values[9]>0 && values[10]==0 && values[11]==0 &&
        values[12]==0 && values[13]==0 && values[14]==0 && values[15]==0 && values[16]==0 && values[17]==0 && values[18]>0;
    int n=snprintf(out,size,"{\"code\":%d,\"stage\":%d,\"exceptionStage\":%d,\"exceptionType\":\"%s\",\"inputVerified\":%s,"
        "\"localFramePushed\":%s,\"localFramePopped\":%s,\"exceptionCleared\":%s,\"callAttempted\":%s,\"callReturned\":%s,\"result\":%d,"
        "\"jarBytes\":%llu,\"jarSha256\":\"%s\",\"hardwareSource\":%s,\"nativeOpenCode\":%lld,\"nativeCloseCode\":%lld,"
        "\"movementMask\":%lld,\"mousePressMask\":%lld,\"nativeKeyEvents\":%lld,\"nativeCharacterEvents\":%lld,\"nativeMouseEvents\":%lld,\"nativeScrollEvents\":%lld,"
        "\"keyboardErrors\":%lld,\"mouseErrors\":%lld,\"characterErrors\":%lld,\"staleSamples\":%lld,\"keyboardReadCode\":%lld,\"mouseReadCode\":%lld,\"characterCode\":%lld,"
        "\"padErrors\":%lld,\"padConnections\":%lld,\"physicalJavaInputVerified\":%s,\"javaGamepadRecognized\":%s,\"controllerEventsVerified\":false,"
        "\"videoOutPresented\":false,\"completeLwjglRuntime\":false,\"nativePlay\":false}",
        r->code,r->stage,r->exception_stage,r->exception_type,r->input_verified==1?"true":"false",r->frame_pushed==1?"true":"false",r->frame_popped==1?"true":"false",r->exception_cleared==1?"true":"false",
        r->call_attempted==1?"true":"false",r->call_returned==1?"true":"false",r->result,(unsigned long long)r->jar_bytes,r->jar_sha256,values[0]==1?"true":"false",
        values[2],values[3],values[4],values[5],values[6],values[7],values[8],values[9],values[10],values[11],values[12],values[13],values[14],values[15],values[16],values[17],values[18],pass?"true":"false",pass?"true":"false");
    if(n<0||(size_t)n>=size){out[0]=0;return ERANGE;}return 0;
}
