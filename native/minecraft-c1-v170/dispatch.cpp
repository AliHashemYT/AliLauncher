#include "precompiled.hpp"
#include "jni.h"
#include "code/codeCache.hpp"
#include "code/nmethod.hpp"
#include "oops/method.inline.hpp"
#include "runtime/handles.inline.hpp"
#include "runtime/interfaceSupport.inline.hpp"
#include "runtime/mutexLocker.hpp"
#include "runtime/thread.inline.hpp"
#include "runtime/threadLocalStorage.hpp"
#include <stdio.h>
#include <stdint.h>
#include <errno.h>
#include <unistd.h>
#include "identity.h"
extern "C" unsigned long long ps4java_gpu_nio_run_id(void);

static jint JNICALL status(JNIEnv* env,jclass klass,jint id){
  static const char* names[]={"compiledVirtual","compiledInterface","compiledHash"};
  static const char* descriptors[]={"(Lorg/ps4java/perf/C1Dispatch$Base;I)I","(Lorg/ps4java/perf/C1Dispatch$Operation;I)I","(Ljava/lang/Object;)I"};
  if(id<0||id>2||env->ExceptionCheck())return 0;
  jmethodID method=env->GetStaticMethodID(klass,names[id],descriptors[id]);
  if(!method||env->ExceptionCheck())return 0;
  JavaThread* thread=JavaThread::thread_from_jni_environment(env);
  if(thread!=Thread::current_or_null()||thread!=ThreadLocalStorage::thread())return 0;
  ThreadInVMfromNative transition(thread);methodHandle value(thread,Method::resolve_jmethod_id(method));
  MutexLocker lock(CodeCache_lock);CompiledMethod* installed=value->code();
  nmethod* code=installed&&installed->is_nmethod()?installed->as_nmethod():nullptr;
  int result=1;if(code){result|=2;if(code->comp_level()==CompLevel_simple)result|=4;if(code->is_compiled_by_c1())result|=8;if(code->is_in_use())result|=16;}return result;
}
extern "C" int ps4java_c1_dispatch_validate(JNIEnv* env,void(*stage)(const char*)){
  char path[288];snprintf(path,sizeof(path),"/data/ps4java/gpu-probe/v170-%llu-c1-dispatch.jsonl",ps4java_gpu_nio_run_id());
  FILE* output=fopen(path,"wb");if(!output)return EIO;
  fprintf(output,"{\"appVersion\":\"1.70\",\"buildId\":\"%s\",\"runId\":\"%llu\",\"event\":\"begin\"}\n",PS4JAVA_GPU_BUILD_ID,ps4java_gpu_nio_run_id());
  int code=(fflush(output)||fsync(fileno(output)))?EIO:0;
  int registered=0,pushed=0,result=-1,methods[3]={},checks=-1,nulls=-1;long long checksum=-1;
  if(!code){pushed=env->PushLocalFrame(8)==JNI_OK&&!env->ExceptionCheck();if(!pushed)code=EPROTO;}
  if(pushed){
    jclass klass=env->FindClass("org/ps4java/perf/C1Dispatch");if(!klass||env->ExceptionCheck())code=EPROTO;
    if(!code){JNINativeMethod native={const_cast<char*>("nativeStatus"),const_cast<char*>("(I)I"),reinterpret_cast<void*>(&status)};
      registered=env->RegisterNatives(klass,&native,1)==JNI_OK&&!env->ExceptionCheck();if(!registered)code=EPROTO;}
    if(!code){if(stage)stage("C1 virtual interface HashSet regression begin");jmethodID run=env->GetStaticMethodID(klass,"run","()I");
      if(!run||env->ExceptionCheck())code=EPROTO;else{result=env->CallStaticIntMethod(klass,run);if(env->ExceptionCheck()||result!=1)code=EPROTO;}}
    if(!code)for(unsigned i=0;i<3;++i){methods[i]=status(env,klass,i);if(methods[i]!=31||env->ExceptionCheck()){code=EPROTO;break;}}
    if(!code){
      jfieldID c=env->GetStaticFieldID(klass,"checks","I"),n=env->GetStaticFieldID(klass,"nullChecks","I"),s=env->GetStaticFieldID(klass,"checksum","J");
      if(!c||!n||!s||env->ExceptionCheck())code=EPROTO;
      else{checks=env->GetStaticIntField(klass,c);nulls=env->GetStaticIntField(klass,n);checksum=(long long)env->GetStaticLongField(klass,s);if(env->ExceptionCheck()||checks!=16392||nulls!=3||checksum!=2503898681344LL)code=EPROTO;}
    }
    if(registered&&!env->ExceptionCheck()&&env->UnregisterNatives(klass)!=JNI_OK&&!code)code=EPROTO;
  }
  bool exception=env->ExceptionCheck();
  fprintf(output,"{\"event\":\"result\",\"code\":%d,\"result\":%d,\"checks\":%d,\"nullChecks\":%d,\"checksum\":%lld,\"methodStatuses\":[%d,%d,%d],\"exception\":%s}\n",code,result,checks,nulls,checksum,methods[0],methods[1],methods[2],exception?"true":"false");
  if((fflush(output)||fsync(fileno(output)))&&!code)code=EIO;if(fclose(output)&&!code)code=EIO;
  if(pushed)env->PopLocalFrame(nullptr);if(stage)stage("C1 virtual interface HashSet regression returned");return code;
}
