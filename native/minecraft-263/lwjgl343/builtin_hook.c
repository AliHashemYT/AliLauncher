/* AliLauncher by AliHashemYT. Built-in JNI requires1.8. Validate the actual VM,
 * call the genuine LWJGL initializer, and never promote an initializer failure.
 * The existing Java17 port uses the same checked version adaptation. */
#include <jni.h>
extern jint JNICALL ali343_core_onload(JavaVM*,void*);
extern void JNICALL ali343_core_onunload(JavaVM*,void*);
JNIEXPORT jint JNICALL JNI_OnLoad_lwjgl(JavaVM *vm,void *reserved){
    JNIEnv *env=NULL;
    if(!vm||(*vm)->GetEnv(vm,(void**)&env,JNI_VERSION_1_8)!=JNI_OK||!env)return JNI_ERR;
    return ali343_core_onload(vm,reserved)==JNI_VERSION_1_6?JNI_VERSION_1_8:JNI_ERR;
}
JNIEXPORT void JNICALL JNI_OnUnload_lwjgl(JavaVM *vm,void *reserved){ali343_core_onunload(vm,reserved);}
