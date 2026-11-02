/* AliLauncher by AliHashemYT: actual statically linked SDL/Vulkan scope lookup.
 * These descriptors are not desktop dlopen handles. The image owns them for
 * its lifetime, and no untrusted pointer is dereferenced as a descriptor. */
#include <jni.h>
#include <stdint.h>
#include <string.h>
#include <stdatomic.h>
extern uintptr_t ali343_find_sdl_symbol(const char*);
extern void (*vkGetInstanceProcAddr(void*,const char*))(void);
typedef struct { const char *name; unsigned kind; } Scope;
static const Scope sdl={"SDL3",1},vulkan={"vulkan",2};
static atomic_uint opens,lookups,resolved,rejected;
static void fail(JNIEnv *e,const char *type,const char *message){
    jclass c=(*e)->FindClass(e,type);if(c)(*e)->ThrowNew(e,c,message);
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_system_orbis_OrbisLibrary_nopen(JNIEnv *e,jclass c,jstring name){
    (void)c;
    if(!name||(*e)->GetStringUTFLength(e,name)>64){fail(e,"java/lang/IllegalArgumentException","Invalid Orbis native scope name");return 0;}
    const char *s=(*e)->GetStringUTFChars(e,name,NULL);if(!s)return 0;
    const Scope *scope=!strcmp(s,"SDL3")?&sdl:!strcmp(s,"vulkan")?&vulkan:NULL;
    (*e)->ReleaseStringUTFChars(e,name,s);
    if(!scope){atomic_fetch_add(&rejected,1);fail(e,"java/lang/UnsatisfiedLinkError","This native library is not ported to Orbis");return 0;}
    atomic_fetch_add(&opens,1);return (jlong)(uintptr_t)scope;
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_system_orbis_OrbisLibrary_nfind(JNIEnv *e,jclass c,jlong handle,jstring name){
    (void)c;const Scope *scope=(const Scope*)(uintptr_t)handle;
    if((scope!=&sdl&&scope!=&vulkan)||!name||(*e)->GetStringUTFLength(e,name)>255){atomic_fetch_add(&rejected,1);return 0;}
    const char *s=(*e)->GetStringUTFChars(e,name,NULL);if(!s)return 0;
    uintptr_t address=0;atomic_fetch_add(&lookups,1);
    if(scope==&sdl)address=ali343_find_sdl_symbol(s);
    else if(!strcmp(s,"vkGetInstanceProcAddr"))address=(uintptr_t)&vkGetInstanceProcAddr;
    (*e)->ReleaseStringUTFChars(e,name,s);
    if(address)atomic_fetch_add(&resolved,1);return (jlong)address;
}
JNIEXPORT jint JNICALL Java_org_lwjgl_system_orbis_OrbisLibrary_nstat(JNIEnv *e,jclass c,jint which){
    (void)e;(void)c;
    switch(which){case 0:return atomic_load(&opens);case 1:return atomic_load(&lookups);case 2:return atomic_load(&resolved);case 3:return atomic_load(&rejected);default:return -1;}
}
