#include "precompiled.hpp"
#include "jni.h"
#include "code/codeCache.hpp"
#include "code/nmethod.hpp"
#include "gc/shared/collectedHeap.hpp"
#include "gc/shared/genCollectedHeap.hpp"
#include "gc/shared/generation.hpp"
#include "memory/universe.hpp"
#include "oops/method.inline.hpp"
#include "runtime/handles.inline.hpp"
#include "runtime/interfaceSupport.inline.hpp"
#include "runtime/jniHandles.inline.hpp"
#include "runtime/mutexLocker.hpp"
#include "runtime/thread.inline.hpp"
#include "runtime/threadLocalStorage.hpp"
#include <stdint.h>
#include <string.h>

struct MethodSpec { const char* name; const char* descriptor; };
static const MethodSpec methods[]={
 {"compiledInt","(II)I"},{"compiledLong","(JJ)J"},
 {"compiledFloat","(FF)F"},{"compiledDouble","(DD)D"},
 {"compiledLongDiv","(JJ)J"},{"compiledDiv","(II)I"},
 {"compiledArray","([II)I"},{"compiledField","(Lorg/ps4java/perf/C1Validation$Node;)I"},
 {"compiledObjects","(Lorg/ps4java/perf/C1Validation$Holder;I)J"},
 {"compiledGcFrame","([Ljava/lang/Object;Z)I"},{"compiledNative","(I)I"},
 {"compiledSynchronized","(Lorg/ps4java/perf/C1Validation$ThreadState;)I"},
 {"compiledWorker","(Lorg/ps4java/perf/C1Validation$ThreadState;IZ)V"},
 {"compiledWork","(II)J"},{"compiledConvert","(D)J"},{"interpretedWork","(II)J"}
};
static unsigned before_mask;
static unsigned long long native_calls;
static uintptr_t native_threads[8];
static unsigned native_errors;
static JavaThread* checked_thread(JNIEnv* env){
 JavaThread* thread=JavaThread::thread_from_jni_environment(env);
 if(thread!=Thread::current_or_null()||thread!=ThreadLocalStorage::thread()){
  __atomic_add_fetch(&native_errors,1U,__ATOMIC_RELAXED);return nullptr;
 }
 return thread;
}
extern "C" unsigned ps4java_c1_native_errors(void){return __atomic_load_n(&native_errors,__ATOMIC_RELAXED);}

extern "C" int ps4java_c1_method_status(JNIEnv* env,jclass klass,int id) {
 if(!env||!klass||id<0||id>=16||env->ExceptionCheck())return 0;
 jmethodID method_id=env->GetStaticMethodID(klass,methods[id].name,methods[id].descriptor);
 if(!method_id||env->ExceptionCheck())return 0;
 JavaThread* thread=checked_thread(env);if(!thread)return 0;
 ThreadInVMfromNative transition(thread);methodHandle method(thread,Method::resolve_jmethod_id(method_id));
 if(method.is_null())return 0;
 MutexLocker locker(CodeCache_lock);CompiledMethod* installed=method->code();
 nmethod* code=installed&&installed->is_nmethod()?installed->as_nmethod():nullptr;
 int status=1;
 if(code){status|=2;if(code->comp_level()==CompLevel_simple)status|=4;if(code->is_compiled_by_c1())status|=8;if(code->is_in_use())status|=16;}
 return status;
}
extern "C" jint JNICALL ps4java_c1_native_status(JNIEnv* env,jclass klass,jint id) {
 int status=ps4java_c1_method_status(env,klass,id);
 if(id>=0&&id<15&&status==31)__atomic_fetch_or(&before_mask,1U<<id,__ATOMIC_RELAXED);
 return status;
}
extern "C" unsigned ps4java_c1_before_case_mask(void) {return __atomic_load_n(&before_mask,__ATOMIC_RELAXED);}
extern "C" unsigned long long ps4java_c1_native_calls(void){return __atomic_load_n(&native_calls,__ATOMIC_RELAXED);}
extern "C" unsigned ps4java_c1_native_thread_count(void){unsigned count=0;for(unsigned i=0;i<8;i++)if(__atomic_load_n(native_threads+i,__ATOMIC_RELAXED))count++;return count;}
extern "C" jint JNICALL ps4java_c1_native_transform(JNIEnv* env,jclass,jint value){
 __atomic_add_fetch(&native_calls,1ULL,__ATOMIC_RELAXED);
 JavaThread* thread=checked_thread(env);uintptr_t token=reinterpret_cast<uintptr_t>(thread);
 if(!thread)return 0;
 for(unsigned i=0;i<8;i++){uintptr_t slot=__atomic_load_n(native_threads+i,__ATOMIC_RELAXED);if(slot==token)break;if(!slot&&__atomic_compare_exchange_n(native_threads+i,&slot,token,false,__ATOMIC_RELAXED,__ATOMIC_RELAXED))break;}
 uint32_t bits=(static_cast<uint32_t>(value)*31U)^UINT32_C(0x2468ace0);jint result;memcpy(&result,&bits,sizeof(result));return result;
}
extern "C" jlong ps4java_c1_collections(JNIEnv* env){JavaThread* thread=checked_thread(env);if(!thread)return -1;ThreadInVMfromNative transition(thread);return static_cast<jlong>(Universe::heap()->total_collections());}
extern "C" jlong JNICALL ps4java_c1_native_collections(JNIEnv* env,jclass){return ps4java_c1_collections(env);}
extern "C" jlong JNICALL ps4java_c1_native_young_collections(JNIEnv* env,jclass){JavaThread* thread=checked_thread(env);if(!thread)return -1;ThreadInVMfromNative transition(thread);CollectedHeap* heap=Universe::heap();return static_cast<jlong>(heap->total_collections())-static_cast<jlong>(heap->total_full_collections());}
extern "C" jlong JNICALL ps4java_c1_native_full_collections(JNIEnv* env,jclass){JavaThread* thread=checked_thread(env);if(!thread)return -1;ThreadInVMfromNative transition(thread);return static_cast<jlong>(Universe::heap()->total_full_collections());}
extern "C" jboolean JNICALL ps4java_c1_native_is_old(JNIEnv* env,jclass,jobject object){
 if(!object)return JNI_FALSE;
 JavaThread* thread=checked_thread(env);if(!thread)return JNI_FALSE;ThreadInVMfromNative transition(thread);
 CollectedHeap* heap=Universe::heap();if(heap->kind()!=CollectedHeap::Serial)return JNI_FALSE;
 oop value=JNIHandles::resolve_non_null(object);
 return static_cast<GenCollectedHeap*>(heap)->old_gen()->is_in_reserved(value)?JNI_TRUE:JNI_FALSE;
}
extern "C" jboolean JNICALL ps4java_c1_native_is_young(JNIEnv* env,jclass,jobject object){
 if(!object)return JNI_FALSE;
 JavaThread* thread=checked_thread(env);if(!thread)return JNI_FALSE;ThreadInVMfromNative transition(thread);
 CollectedHeap* heap=Universe::heap();if(heap->kind()!=CollectedHeap::Serial)return JNI_FALSE;
 oop value=JNIHandles::resolve_non_null(object);
 return static_cast<GenCollectedHeap*>(heap)->young_gen()->is_in_reserved(value)?JNI_TRUE:JNI_FALSE;
}
