#include <jni.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include "random_device.hpp"
#include "native_net.hpp"
namespace {
struct Group {int code=ECANCELED,result=0,invoked=0,returned=0;char type[128]={};};
struct State {int code=ECANCELED,started=0,pushed=0,popped=0;Group dns,entropy;Ps4RandomDeviceResult device={};Ps4NetSetup net;} state;
bool exception(JNIEnv* env,Group& group) {
    if(!env->ExceptionCheck())return false;
    jthrowable value=env->ExceptionOccurred();env->ExceptionClear();
    jclass cls=value?env->GetObjectClass(value):nullptr;
    jclass klass=cls&&!env->ExceptionCheck()?env->FindClass("java/lang/Class"):nullptr;
    jmethodID name=klass&&!env->ExceptionCheck()?env->GetMethodID(klass,"getName","()Ljava/lang/String;"):nullptr;
    jstring text=name&&!env->ExceptionCheck()?static_cast<jstring>(env->CallObjectMethod(cls,name)):nullptr;
    const char* bytes=text&&!env->ExceptionCheck()?env->GetStringUTFChars(text,nullptr):nullptr;
    if(bytes) {
        size_t n=0;
        while(n<sizeof(group.type)-1 && bytes[n]) {
            char c=bytes[n];if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='$'||c=='_'))break;++n;
        }
        if(!bytes[n])memcpy(group.type,bytes,n+1);
        env->ReleaseStringUTFChars(text,bytes);
    }
    if(env->ExceptionCheck())env->ExceptionClear();return true;
}
void run_group(JNIEnv* env,jclass cls,const char* name,int expected,Group& group) {
    jmethodID method=env->GetStaticMethodID(cls,name,"()I");
    if(exception(env,group)||!method){group.code=EPROTO;return;}
    group.invoked=1;group.result=env->CallStaticIntMethod(cls,method);group.returned=1;
    group.code=exception(env,group)||group.result!=expected?EPROTO:0;
}
void group_json(FILE* file,const char* name,const Group& group) {
    fprintf(file,"\"%s\":{\"code\":%d,\"result\":%d,\"invoked\":%s,\"returned\":%s,\"exceptionType\":\"%s\"}",name,group.code,group.result,group.invoked?"true":"false",group.returned?"true":"false",group.type);
}
}
extern "C" int ps4java_gpu_java_network_prerequisites(JNIEnv* env,void(*stage)(const char*)) {
    if(!env||state.started)return EINVAL;state.started=1;
    if(stage)stage("Java NETWORK prerequisites begin");
    if(env->PushLocalFrame(24)<0){exception(env,state.dns);return state.code=ENOMEM;}state.pushed=1;
    if(stage)stage("Native OS random device begin");state.device=ps4java_random_device_probe();
    if(stage)stage("Native OS random device returned");
    if(stage){char line[128];snprintf(line,sizeof(line),"Native random result code %d bytes %d reads %d close %d guards %d",state.device.code,state.device.bytes,state.device.reads,state.device.close_code,state.device.guards);stage(line);}
    jclass cls=env->FindClass("NetworkPrerequisitesProbe");
    if(exception(env,state.dns)||!cls)state.dns.code=state.entropy.code=EPROTO;
    else {
        if(!ps4java_net_acquire(state.net,stage)){
            if(stage)stage("Java DNS invoke");run_group(env,cls,"dns",8,state.dns);
            if(stage)stage("Java DNS returned");
        }else if(stage)stage("Java DNS skipped after native network setup failure");
        ps4java_net_release(state.net,stage);
        if(stage)stage("Java NATIVEPRNG invoke");run_group(env,cls,"entropy",12,state.entropy);
        if(stage)stage("Java NATIVEPRNG returned");
    }
    state.code=state.device.code||state.net.code||!state.net.pool_release_issued||state.dns.code||state.entropy.code?EPROTO:0;
    env->PopLocalFrame(nullptr);state.popped=1;if(exception(env,state.dns))state.code=EPROTO;
    if(stage)stage("Java NETWORK prerequisites end");return state.code;
}
extern "C" void ps4java_gpu_java_network_prerequisites_json(FILE* file) {
    fprintf(file,",\"networkPrerequisites\":{\"code\":%d,\"localFramePushed\":%s,\"localFramePopped\":%s,",state.code,state.pushed?"true":"false",state.popped?"true":"false");
    group_json(file,"dns",state.dns);fputc(',',file);group_json(file,"nativePrng",state.entropy);
    const auto& n=state.net;
    fprintf(file,",\"nativeNet\":{\"code\":%d,\"moduleCode\":%d,\"moduleLoadInvoked\":%s,\"moduleLoadReturned\":%s,\"initCode\":%d,\"poolId\":%d,\"initInvoked\":%s,\"initReturned\":%s,\"poolCreateInvoked\":%s,\"poolCreateReturned\":%s,\"poolReleaseIssued\":%s}",n.code,n.module_code,n.module_invoked?"true":"false",n.module_returned?"true":"false",n.init_code,n.pool_id,n.init_invoked?"true":"false",n.init_returned?"true":"false",n.pool_invoked?"true":"false",n.pool_returned?"true":"false",n.pool_release_issued?"true":"false");
    const auto& v=state.device;
    fprintf(file,",\"randomDevice\":{\"code\":%d,\"bytes\":%d,\"reads\":%d,\"closeCode\":%d,\"opened\":%s,\"closed\":%s,\"guards\":%s,\"changed\":%s}}",v.code,v.bytes,v.reads,v.close_code,v.opened?"true":"false",v.closed?"true":"false",v.guards?"true":"false",v.changed?"true":"false");
}
