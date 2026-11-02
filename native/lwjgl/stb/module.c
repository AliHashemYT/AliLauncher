/* Static STB JNI module alias. Generated STB implementations remain upstream. */
#include <jni.h>
JNIEXPORT jint JNICALL JNI_OnLoad_lwjgl_stb(JavaVM* vm,void* reserved) {
    (void)reserved;JNIEnv* env=NULL;
    return vm&&(*vm)->GetEnv(vm,(void**)&env,JNI_VERSION_1_8)==JNI_OK&&env?JNI_VERSION_1_8:JNI_ERR;
}
#ifndef __ORBIS__
JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM* vm,void* reserved) {return JNI_OnLoad_lwjgl_stb(vm,reserved);}
#endif
