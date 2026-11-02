/* Includes the consumed production session; supplies only JNI/filesystem boundaries. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <jni.h>
#include "session_policy.h"
#define PS4JAVA_ENTRY_FILE_HASH_HPP
static int hash_calls,hash_fail_at=-1;
static int ps4java_entry_file_hash(const char*,uint64_t,const char*,uint64_t*){return hash_calls++==hash_fail_at?EBADMSG:0;}
#include SESSION_BODY
static int signal_value=15,registered_count,unregistered_count,failing,invocations;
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
 registered_count=count;check(count==2,"both native bindings retained");
 for(int i=0;i<count;i++){
  if(!strcmp(methods[i].name,"checkpoint")){check(!strcmp(methods[i].signature,"(I)V"),"checkpoint descriptor");checkpoint_fn=reinterpret_cast<decltype(checkpoint_fn)>(methods[i].fnPtr);}
  else if(!strcmp(methods[i].name,"terminationSignal")){check(!strcmp(methods[i].signature,"()I"),"termination descriptor");auto fn=reinterpret_cast<jint(*)(JNIEnv*,jclass)>(methods[i].fnPtr);check(fn(env,c)==15,"shutdown signal forwarded");signal_value=0;check(fn(env,c)==0,"no false shutdown");}
  else check(false,"unexpected binding");
 }return failing?-1:0;
}
static jint JNICALL unregister(JNIEnv*,jclass){++unregistered_count;return 0;}
static jmethodID JNICALL method(JNIEnv*,jclass,const char*,const char*){return reinterpret_cast<jmethodID>(2);}
static jstring JNICALL string(JNIEnv*,const char*){return reinterpret_cast<jstring>(3);}
static jint JNICALL invoke(JNIEnv* env,jclass c,jmethodID,va_list){++invocations;check(checkpoint_fn!=nullptr,"checkpoint registered");for(int i=1;i<=3;i++)checkpoint_fn(env,c,i);return 0;}
int main(int argc,char** argv){
 const char* mode=argc>1?argv[1]:"positive";failing=!strcmp(mode,"registration-failure");
 JNINativeInterface_ table={};table.ExceptionCheck=no_exception;table.FindClass=klass;table.PushLocalFrame=push;table.PopLocalFrame=pop;table.RegisterNatives=register_methods;table.UnregisterNatives=unregister;table.GetStaticMethodID=method;table.NewStringUTF=string;table.CallStaticIntMethodV=invoke;JNIEnv_ env={&table};
 const char* caller=ACTUAL_CALLER_PROFILE;
 bool path_bad=!strcmp(mode,"old-182-reproduction")||!strcmp(mode,"wrong-profile");
 if(!strcmp(mode,"wrong-profile"))caller="/data/ps4java/unapproved/launch.properties";
 if(!strcmp(mode,"config-hash-failure")){
  for(unsigned i=0;i<sizeof(mc_inputs)/sizeof(mc_inputs[0]);i++)if(!strcmp(mc_inputs[i].path,caller))hash_fail_at=i;
  check(hash_fail_at>=0,"actual caller config is hash guarded");
 }
 int result=ps4java_mc_java(&env,nullptr,caller,"host.log");
 if(path_bad){check(result==EINVAL,"wrong path rejects with EINVAL");check(hash_calls==0&&registered_count==0&&invocations==0,"path failure before hashes/JNI");}
 else if(hash_fail_at>=0){check(result==EBADMSG&&invocations==0&&registered_count==0,"corrupt config cannot invoke Minecraft");check(hash_calls==hash_fail_at+1,"hash guard stops at real config index");}
 else {check(result==(failing?EPROTO:0),"actual session result");check(hash_calls==sizeof(mc_inputs)/sizeof(mc_inputs[0]),"all packaged and remote inputs checked");check(registered_count==2&&unregistered_count==(failing?0:1),"correct registration lifecycle");check(invocations==(failing?0:1),"Minecraft invocation matches lifecycle");}
 printf("PROFILE_REFERENCE_PASS mode=%s result=%d hashCalls=%d invocations=%d\n",mode,result,hash_calls,invocations);return 0;
}
