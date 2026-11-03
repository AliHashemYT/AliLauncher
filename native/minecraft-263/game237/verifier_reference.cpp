/* AliLauncher by AliHashemYT. Host harness only. Never linked into Orbis. */
#include "verifier_bridge.h"
#include "orbis_builtin_java.h"
#include <errno.h>
extern "C" jstring JNICALL JNU_NewStringPlatform(JNIEnv*,const char*){return nullptr;}
extern "C" const char* GetStringPlatformChars(JNIEnv*,jstring,jboolean*){return nullptr;}
extern "C" void ali237_verifier_marker(int,int){}
static void onload(){}
static const Ps4jvmBuiltinSymbol table[]={{"JNI_OnLoad_java",onload},{"JNI_OnLoad_jimage",onload}};
extern "C" __declspec(dllexport) jint JNICALL Java_Verifier237Reference_checkRegistry(JNIEnv*,jclass){
    if(ps4jvm_register_builtin_java(table,2))return 1;void* value=nullptr;
    if(ps4jvm_builtin_java_lookup(nullptr,"VerifyClassForMajorVersion",&value)!=EINVAL||value)return 2;
    void* handle=ps4jvm_builtin_java_handle();if(!handle)return 3;
    if(ps4jvm_builtin_java_lookup(handle,"UnregisteredVerifier",&value)!=ENOENT||value)return 4;
    if(ps4jvm_builtin_java_lookup(handle,"VerifyClassForMajorVersion",&value)||value!=reinterpret_cast<void*>(&ali237_verify))return 5;
    return 0;
}
extern "C" __declspec(dllexport) jint JNICALL Java_Verifier237Reference_verify(JNIEnv* env,jclass,jclass target,jint major){
    void* address=nullptr;if(ps4jvm_builtin_java_lookup(ps4jvm_builtin_java_handle(),"VerifyClassForMajorVersion",&address))return -1;
    using Function=jboolean (*)(JNIEnv*,jclass,char*,jint,jint);char message[2048]={};
    const auto result=reinterpret_cast<Function>(address)(env,target,message,sizeof(message),major);
    if(result!=1&&!env->ExceptionCheck())env->ThrowNew(env->FindClass("java/lang/AssertionError"),message);
    return result;
}
extern "C" __declspec(dllexport) jint JNICALL Java_Verifier237Reference_count(JNIEnv*,jclass){unsigned c=0,f=0;ali237_verifier_counts(&c,&f);return f?-1:c;}
