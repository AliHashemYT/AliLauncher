/* Project static OpenAL provider. Uses actual OpenAL Soft function addresses.
 * LWJGL/OpenAL sources and their licenses remain separate pinned dependencies. */
#define AL_LIBTYPE_STATIC
#include <AL/al.h>
#include <AL/alc.h>
#include <jni.h>
#include <stdint.h>
#include <string.h>
#include "audio_calls.h"
static const unsigned char module_token;

JNIEXPORT jint JNICALL JNI_OnLoad_lwjgl_openal(JavaVM *vm,void *reserved)
{
    (void)reserved;JNIEnv *env=NULL;
    return vm && (*vm)->GetEnv(vm,(void**)&env,JNI_VERSION_1_8)==JNI_OK && env ? JNI_VERSION_1_8 : JNI_ERR;
}
#ifndef __ORBIS__
JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM *vm,void *reserved) { return JNI_OnLoad_lwjgl_openal(vm,reserved); }
#endif
JNIEXPORT jlong JNICALL Java_org_lwjgl_openal_OrbisOpenALLibrary_moduleHandle(JNIEnv *env,jclass cls)
{ (void)env;(void)cls;return (jlong)(uintptr_t)&module_token; }
JNIEXPORT jlong JNICALL Java_org_lwjgl_openal_OrbisOpenALLibrary_lookup(JNIEnv *env,jclass cls,jlong token,jlong device,jlong pointer)
{
    (void)env;(void)cls;
    if((uintptr_t)token!=(uintptr_t)&module_token || !pointer)return 0;
    const char *name=(const char*)(uintptr_t)pointer;size_t length=strnlen(name,128);
    if(length<3 || length==128 || name[0]!='a' || name[1]!='l')return 0;
    for(size_t i=2;i<length;++i)
        if(!((name[i]>='a'&&name[i]<='z')||(name[i]>='A'&&name[i]<='Z')||(name[i]>='0'&&name[i]<='9')||name[i]=='_'))return 0;
    /* alcGetProcAddress's own immutable export table contains both AL and ALC
     * core/extension functions. It validates device-specific operations itself.
     * There is no dlsym, desktop loader, fabricated address or success stub. */
    void *real=alcGetProcAddress((ALCdevice*)(uintptr_t)device,name);
    return (jlong)(uintptr_t)ps4java_audio_trace_address(name,real);
}
