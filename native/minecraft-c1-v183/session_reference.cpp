/* Production session adapter, supplied JNI endpoints and preflight filesystem boundary. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <jni.h>
#include "session_policy.h"
#define PS4JAVA_ENTRY_FILE_HASH_HPP
static int ps4java_entry_file_hash(const char*,uint64_t,const char*,uint64_t*){return 0;}
#include "session.cpp"
static int signal_value=15,registered_count,unregistered_count,failing;
static void check(bool good,const char* why){if(!good){fprintf(stderr,"FAIL %s\n",why);exit(1);}}
extern "C" int ps4java_shutdown_signal(void){return signal_value;}
extern "C" unsigned long long ps4java_mc_now_us(void){return 100;}
extern "C" void ps4java_session_phase(int,uint64_t){}
extern "C" void ps4java_session_begin(uint64_t){}
extern "C" void ps4java_session_stats(Ps4JavaSessionStats* p){memset(p,0,sizeof(*p));}
extern "C" void ps4java_gpu_finish_from_vm(int){abort();}
static jboolean JNICALL no_exception(JNIEnv*){return JNI_FALSE;}
static jclass JNICALL klass(JNIEnv*,const char*){return reinterpret_cast<jclass>(1);}
static jint JNICALL push(JNIEnv*,jint){return 0;}
static jobject JNICALL pop(JNIEnv*,jobject){return nullptr;}
static void(*checkpoint_fn)(JNIEnv*,jclass,jint);
static jint JNICALL register_methods(JNIEnv* env,jclass c,const JNINativeMethod* methods,jint count){
 registered_count=count;check(count==2,"all RealMinecraftStart natives are registered together");
 for(int i=0;i<count;i++){
  if(!strcmp(methods[i].name,"checkpoint")){check(!strcmp(methods[i].signature,"(I)V"),"checkpoint descriptor");checkpoint_fn=reinterpret_cast<decltype(checkpoint_fn)>(methods[i].fnPtr);}
  else if(!strcmp(methods[i].name,"terminationSignal")){check(!strcmp(methods[i].signature,"()I"),"termination descriptor");auto fn=reinterpret_cast<jint(*)(JNIEnv*,jclass)>(methods[i].fnPtr);check(fn(env,c)==15,"delivered signal reaches Java callback");signal_value=0;check(fn(env,c)==0,"no false shutdown request");}
  else check(false,"unexpected method");
 }return failing?-1:0;
}
static jint JNICALL unregister(JNIEnv*,jclass){++unregistered_count;return 0;}
static jmethodID JNICALL method(JNIEnv*,jclass,const char*,const char*){return reinterpret_cast<jmethodID>(2);}
static jstring JNICALL string(JNIEnv*,const char*){return reinterpret_cast<jstring>(3);}
static jint JNICALL invoke(JNIEnv* env,jclass c,jmethodID,va_list){check(checkpoint_fn!=nullptr,"checkpoint registered");for(int i=1;i<=3;i++)checkpoint_fn(env,c,i);return 0;}
int main(int argc,char**){
 failing=argc>1;JNINativeInterface_ table={};table.ExceptionCheck=no_exception;table.FindClass=klass;table.PushLocalFrame=push;table.PopLocalFrame=pop;table.RegisterNatives=register_methods;table.UnregisterNatives=unregister;table.GetStaticMethodID=method;table.NewStringUTF=string;table.CallStaticIntMethodV=invoke;JNIEnv_ env={&table};
 int result=ps4java_mc_java(&env,nullptr,MC_CONFIG_PATH,"host.log");
 check(failing?result==EPROTO:result==0,"actual session result");check(registered_count==2,"both bindings present");check(unregistered_count==(failing?0:1),"correct native lifecycle");puts("SESSION_REFERENCE_PASS termination callback, session phases and registration failure");return 0;
}
