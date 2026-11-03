// AliLauncher — created and maintained by AliHashemYT.
// Preserve a pending throwable before clearing JNI state; log metadata only.
#pragma once
static jclass ali247_failure_class;
static jmethodID ali247_failure_method;
static int ali247_failure_prepare(JNIEnv* env){
    jclass local=env->FindClass("org/alilauncher/port263/StartupFailure247");
    if(!local||env->ExceptionCheck()){env->ExceptionClear();return EPROTO;}
    ali247_failure_method=env->GetStaticMethodID(local,"report","(Ljava/lang/Throwable;Ljava/lang/String;)V");
    if(!ali247_failure_method||env->ExceptionCheck()){env->ExceptionClear();env->DeleteLocalRef(local);return EPROTO;}
    ali247_failure_class=(jclass)env->NewGlobalRef(local);env->DeleteLocalRef(local);
    if(!ali247_failure_class||env->ExceptionCheck()){env->ExceptionClear();return EPROTO;}return 0;
}
static int ali247_check_exception(JNIEnv* env,const char* label){
    if(!env->ExceptionCheck())return 0;
    jthrowable cause=env->ExceptionOccurred();env->ExceptionClear();
    if(cause&&ali247_failure_class&&ali247_failure_method){
        jstring stage=env->NewStringUTF(label);
        if(stage&&!env->ExceptionCheck())env->CallStaticVoidMethod(ali247_failure_class,ali247_failure_method,cause,stage);
        if(env->ExceptionCheck()){env->ExceptionClear();ali247_exception_event("startup-failure-reporter-failed",EPROTO);}
        if(stage)env->DeleteLocalRef(stage);
    }
    if(cause)env->DeleteLocalRef(cause);
    ali247_exception_event(label,EPROTO);return EPROTO;
}
static void ali247_failure_release(JNIEnv* env){
    if(ali247_failure_class)env->DeleteGlobalRef(ali247_failure_class);
    ali247_failure_class=nullptr;ali247_failure_method=nullptr;
}
