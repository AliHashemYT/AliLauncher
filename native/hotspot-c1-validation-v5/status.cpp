#include "precompiled.hpp"
#include "jni.h"
#include "code/codeCache.hpp"
#include "code/nmethod.hpp"
#include "oops/method.inline.hpp"
#include "runtime/handles.inline.hpp"
#include "runtime/interfaceSupport.inline.hpp"
#include "runtime/mutexLocker.hpp"
#include "runtime/thread.inline.hpp"

extern "C" jint JNICALL ps4java_c1_kernel_status(JNIEnv* env,jclass klass) {
  // GetStaticMethodID enters VM state through the ordinary JNI entry. We then
  // explicitly enter VM state for private HotSpot metadata access.
  jmethodID id=env->GetStaticMethodID(klass,"kernel","(II)I");
  if(!id||env->ExceptionCheck())return 0;
  JavaThread* thread=JavaThread::thread_from_jni_environment(env);
  ThreadInVMfromNative transition(thread);
  methodHandle method(thread,Method::resolve_jmethod_id(id));
  if(method.is_null())return 0;
  MutexLocker locker(CodeCache_lock);
  CompiledMethod* installed=method->code();
  nmethod* code=installed && installed->is_nmethod() ? installed->as_nmethod() : nullptr;
  int status=1;
  if(code){
    status|=2;
    if(code->comp_level()==CompLevel_simple)status|=4;
    if(code->is_compiled_by_c1())status|=8;
    if(code->is_in_use())status|=16;
  }
  return status;
}
