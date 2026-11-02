// Genuine Java25 Method/nmethod inspection; a C1 option alone is not proof.
#include "jni.h"
#include "code/codeCache.hpp"
#include "code/nmethod.hpp"
#include "oops/method.inline.hpp"
#include "runtime/handles.inline.hpp"
#include "runtime/interfaceSupport.inline.hpp"
#include "runtime/mutexLocker.hpp"
#include "runtime/thread.inline.hpp"
#include "runtime/threadLocalStorage.hpp"
extern "C" jint JNICALL ali25_compiled_status(JNIEnv* env,jclass klass){
    if(!env||!klass||env->ExceptionCheck())return 0;
    jmethodID id=env->GetStaticMethodID(klass,"arithmetic","(I)I");
    if(!id||env->ExceptionCheck())return 0;
    JavaThread* thread=JavaThread::thread_from_jni_environment(env);
    if(thread!=Thread::current_or_null()||thread!=ThreadLocalStorage::thread())return 0;
    ThreadInVMfromNative transition(thread);
    methodHandle method(thread,Method::resolve_jmethod_id(id));
    if(method.is_null())return 0;
    MutexLocker locker(CodeCache_lock);
    nmethod* code=method->code();int status=1;
    if(code){status|=2;if(code->comp_level()==CompLevel_simple)status|=4;
        if(code->is_compiled_by_c1())status|=8;if(code->is_in_use())status|=16;}
    return status;
}
