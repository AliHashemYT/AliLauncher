#include "realpath.h"
#include "../libnio/orbis_metadata.h"
#include "sun_nio_fs_UnixNativeDispatcher.h"
namespace {
void throw_error(JNIEnv* env,int code) {
    if(env->ExceptionCheck())return;
    jclass type=env->FindClass("sun/nio/fs/UnixException");if(!type)return;
    jmethodID ctor=env->GetMethodID(type,"<init>","(I)V");
    if(ctor) { jobject value=env->NewObject(type,ctor,static_cast<jint>(code));if(value) { env->Throw(static_cast<jthrowable>(value));env->DeleteLocalRef(value); } }
    env->DeleteLocalRef(type);
}
}
extern "C" JNIEXPORT jbyteArray JNICALL Java_sun_nio_fs_UnixNativeDispatcher_realpath0(JNIEnv* env,jclass,jlong address) {
    if(env->ExceptionCheck())return nullptr;
    char resolved[PS4JVM_NIO_PATH_BYTES];size_t bytes=0;
    const int code=ps4jvm_nio_realpath(reinterpret_cast<const char*>(static_cast<uintptr_t>(address)),resolved,sizeof(resolved),&bytes);
    if(code) { throw_error(env,code);return nullptr; }
    jbyteArray value=env->NewByteArray(static_cast<jsize>(bytes));
    if(value)env->SetByteArrayRegion(value,0,static_cast<jsize>(bytes),reinterpret_cast<const jbyte*>(resolved));
    return value;
}
