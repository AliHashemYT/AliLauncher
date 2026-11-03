/* AliLauncher by AliHashemYT. Host JVM, genuine pending-JNI-error boundary. */
#include <jni.h>
#include <errno.h>
static unsigned events;
static void ali247_exception_event(const char*,int){++events;}
#include "exception_boundary.hpp"
extern "C" JNIEXPORT jint JNICALL Java_org_alilauncher_port263_FailureReference247_boundary(JNIEnv*env,jclass,jthrowable failure){
    if(ali247_failure_prepare(env))return -1;
    unsigned before=events;env->Throw(failure);
    int result=ali247_check_exception(env,"host-injected-failure");
    bool clean=!env->ExceptionCheck();ali247_failure_release(env);
    return result==EPROTO&&clean&&events==before+1?0:-2;
}
