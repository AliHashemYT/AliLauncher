extern "C" void ps4java_io_phase(int);
#include "runtime.h"
extern "C" int ps4java_c1_dispatch_validate(struct JNIEnv_*,void(*)(const char*));
#include "precompiled.hpp"
#include "jni.h"
#include "runtime/globals.hpp"
#include "memory/metaspaceUtils.hpp"
#include "runtime/threadSMR.inline.hpp"
#include "code/codeCache.hpp"
#include "code/nmethod.hpp"
#include "compiler/compileBroker.hpp"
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

extern "C" int ps4java_c1_validate(JNIEnv*,FILE*);
extern "C" unsigned long long ps4java_gpu_nio_run_id(void);
extern "C" unsigned long long ps4java_c1_output_bytes(void);
extern "C" unsigned long long ps4java_c1_output_dropped(void);
static int validation_started, validation_code=ECANCELED;
static unsigned long long game_samples, compiled_game_samples;

static int method_status(nmethod* code) {
  int status=1;
  if(code){status|=2;if(code->comp_level()==CompLevel_simple)status|=4;
    if(code->is_compiled_by_c1())status|=8;if(code->is_in_use())status|=16;}
  return status;
}

static jstring JNICALL snapshot(JNIEnv* env,jclass,jclass minecraft) {
  // The Java observer passes its actual child-loader game class. FindClass on
  // this observer's parent loader would not establish game-method identity.
  if(!minecraft || env->ExceptionCheck()) return nullptr;
  jmethodID id=env->GetMethodID(minecraft,"orbiscraft$frame$f","(Z)V");
  if(!id || env->ExceptionCheck()) return nullptr;
  JavaThread* thread=JavaThread::thread_from_jni_environment(env);
  if(thread!=Thread::current_or_null() || thread!=ThreadLocalStorage::thread()) {
    jclass error=env->FindClass("java/lang/IllegalStateException");
    if(error) env->ThrowNew(error,"C1 telemetry native thread identity mismatch");
    return nullptr;
  }
  int status=0,osr_status=0,osr_bci=-1,methods=0,compilations=0,bailouts=0,osr=0,stops=0;
  size_t committed=0,free=0,maximum=0;
  jlong compile_ms=0;
  {
    ThreadInVMfromNative transition(thread);
    methodHandle method(thread,Method::resolve_jmethod_id(id));
    MutexLocker locker(CodeCache_lock);
    if(!method.is_null()) {
      status=1;
      CompiledMethod* installed=method->code();
      nmethod* code=installed&&installed->is_nmethod()?installed->as_nmethod():nullptr;
      status=method_status(code);
      // A once-entered game loop may only have an OSR nmethod. The runtime
      // lookup owns CompiledMethod_lock and returns the actual matching method.
      nmethod* osr_code=method->lookup_osr_nmethod_for(InvocationEntryBci,CompLevel_simple,true);
      osr_status=method_status(osr_code);if(osr_code)osr_bci=osr_code->osr_entry_bci();
    }
    methods=CodeCache::nmethod_count();committed=CodeCache::capacity();
    free=CodeCache::unallocated_capacity();maximum=CodeCache::max_capacity();
    // CompileBroker's running totals are best-effort snapshots, not a
    // synchronized timing boundary or a claim about Minecraft performance.
    compilations=CompileBroker::get_total_compile_count();
    bailouts=CompileBroker::get_total_bailout_count();
    osr=CompileBroker::get_total_osr_compile_count();
    stops=CompileBroker::get_total_compiler_stopped_count();
    compile_ms=CompileBroker::get_total_compilation_time();
  }
  __atomic_add_fetch(&game_samples,1ULL,__ATOMIC_RELAXED);
  if(status==31||osr_status==31)__atomic_add_fetch(&compiled_game_samples,1ULL,__ATOMIC_RELAXED);
  size_t stacks=0;unsigned thread_count=0;size_t meta_used=0,meta_committed=0,meta_reserved=0;
  {ThreadInVMfromNative transition(thread);for(JavaThreadIteratorWithHandle it;JavaThread* t=it.next();){stacks+=t->stack_size();++thread_count;}meta_used=MetaspaceUtils::used_bytes();meta_committed=MetaspaceUtils::committed_bytes();meta_reserved=MetaspaceUtils::reserved_bytes();}
  char text[2048];
  snprintf(text,sizeof(text),"{\"source\":\"actual_HotSpot_metadata\",\"method\":\"enn.orbiscraft$frame$f(Z)V\",\"methodStatus\":%d,\"osrMethodStatus\":%d,\"osrEntryBci\":%d,\"actualGameMethodCompiledByC1\":%s,\"nmethodCount\":%d,\"codeCacheCommittedBytes\":%llu,\"codeCacheFreeBytes\":%llu,\"codeCacheMaximumBytes\":%llu,\"compilations\":%d,\"bailouts\":%d,\"osrCompilations\":%d,\"compilerStops\":%d,\"compilerAccumulatedMsApproximate\":%lld,\"countersAreApproximate\":true,\"javaThreadStackReservationsBytes\":%llu,\"javaThreadCount\":%u,\"metaspaceUsedBytes\":%llu,\"metaspaceCommittedBytes\":%llu,\"metaspaceReservedBytes\":%llu,\"hotspotMaxHeapSizeBytes\":%llu,\"hotspotInitialHeapSizeBytes\":%llu}",status,osr_status,osr_bci,(status==31||osr_status==31)?"true":"false",methods,(unsigned long long)committed,(unsigned long long)free,(unsigned long long)maximum,compilations,bailouts,osr,stops,(long long)compile_ms,(unsigned long long)stacks,thread_count,(unsigned long long)meta_used,(unsigned long long)meta_committed,(unsigned long long)meta_reserved,(unsigned long long)MaxHeapSize,(unsigned long long)InitialHeapSize);
  // All JNI allocation happens after leaving VM state and CodeCache_lock.
  return env->NewStringUTF(text);
}

static void JNICALL phase(JNIEnv*,jclass,jint value){ps4java_io_phase(value);}
extern "C" int ps4java_c1_game_register(JNIEnv* env) {
  jclass klass=env->FindClass("org/ps4java/launch/C1GameTelemetry");
  if(!klass||env->ExceptionCheck())return EPROTO;
  JNINativeMethod method[]={{const_cast<char*>("snapshot"),const_cast<char*>("(Ljava/lang/Class;)Ljava/lang/String;"),reinterpret_cast<void*>(&snapshot)},{const_cast<char*>("phase"),const_cast<char*>("(I)V"),reinterpret_cast<void*>(&phase)}};
  int code=env->RegisterNatives(klass,method,2)==JNI_OK&&!env->ExceptionCheck()?0:EPROTO;
  env->DeleteLocalRef(klass);return code;
}
extern "C" int ps4java_c1_game_preflight(JNIEnv* env,void(*stage)(const char*)) {
  if(!ps4java_developer_mode()){if(stage)stage("Developer C1 suites skipped; actual game metadata registered");return ps4java_c1_game_register(env);}
  validation_started=1;
  char path[288];snprintf(path,sizeof(path),"/data/ps4java/gpu-probe/v182-%llu-c1-validation.jsonl",ps4java_gpu_nio_run_id());
  FILE* output=fopen(path,"wb");if(!output)return validation_code=EIO;
  fprintf(output,"{\"appVersion\":\"1.82\",\"buildId\":\"%s\",\"runId\":\"%llu\",\"scope\":\"expanded_suite_in_actual_Minecraft_VM_before_game\"}\n",PS4JAVA_GPU_BUILD_ID,ps4java_gpu_nio_run_id());
  if(stage)stage("C1 expanded validation in actual game VM begin");
  validation_code=ps4java_c1_validate(env,output);
  if(fflush(output)&&!validation_code)validation_code=EIO;
  if(fclose(output)&&!validation_code)validation_code=EIO;
  if(stage)stage("C1 expanded validation in actual game VM returned");
  if(!validation_code)validation_code=ps4java_c1_dispatch_validate(env,stage);
  if(!validation_code)validation_code=ps4java_c1_game_register(env);
  return validation_code;
}
extern "C" void ps4java_c1_game_json(FILE* out) {
  fprintf(out,",\"c1GameIntegration\":{\"runtime\":\"OpenJDK17_x86_C1\",\"validationStarted\":%s,\"validationCode\":%d,\"gameMetadataSamples\":%llu,\"gameCompiledMethodSamples\":%llu,\"vmOutputBytes\":%llu,\"vmOutputDroppedMessages\":%llu,\"performanceImprovementVerified\":false}",validation_started?"true":"false",validation_code,__atomic_load_n(&game_samples,__ATOMIC_RELAXED),__atomic_load_n(&compiled_game_samples,__ATOMIC_RELAXED),ps4java_c1_output_bytes(),ps4java_c1_output_dropped());
}
