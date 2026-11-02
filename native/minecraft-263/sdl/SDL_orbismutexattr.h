/* AliLauncher by AliHashemYT. Same public native ABI seam used by the existing
 * Mesa adapter: native Orbis attributes are pointer-sized handles, unlike the
 * pinned SDK's four-byte musl pthread_mutexattr_t. Never pass that SDK local.
 * No global pthread interposition; only the new SDL port calls this helper.
 */
#pragma once
#include <pthread.h>
#include <stdint.h>
#include <stddef.h>
#include <errno.h>
typedef struct AliSDLNativeMutexAttributeObject *AliSDLNativeMutexAttribute;
#ifdef ALI_SDL_MUTEX_REFERENCE
extern int ali_sdl_native_attr_init(AliSDLNativeMutexAttribute*);
extern int ali_sdl_native_attr_settype(AliSDLNativeMutexAttribute*,int);
extern int ali_sdl_native_attr_destroy(AliSDLNativeMutexAttribute*);
extern int ali_sdl_native_mutex_init(pthread_mutex_t*,const AliSDLNativeMutexAttribute*);
#else
extern int ali_sdl_native_attr_init(AliSDLNativeMutexAttribute*) __asm__("pthread_mutexattr_init");
extern int ali_sdl_native_attr_settype(AliSDLNativeMutexAttribute*,int) __asm__("pthread_mutexattr_settype");
extern int ali_sdl_native_attr_destroy(AliSDLNativeMutexAttribute*) __asm__("pthread_mutexattr_destroy");
extern int ali_sdl_native_mutex_init(pthread_mutex_t*,const AliSDLNativeMutexAttribute*) __asm__("pthread_mutex_init");
_Static_assert(sizeof(pthread_mutexattr_t)==4,"Re-audit if SDK attribute layout changes");
_Static_assert(PTHREAD_MUTEX_RECURSIVE==2,"Orbis recursive mutex kind");
#endif
typedef struct AliSDLProtectedMutexAttribute {
    uint64_t before;
    AliSDLNativeMutexAttribute handle;
    uint64_t after;
} AliSDLProtectedMutexAttribute;
#define ALI_SDL_ATTR_LEFT UINT64_C(0xA17C39E405B862D0)
#define ALI_SDL_ATTR_RIGHT UINT64_C(0xB25806D93E74AC10)
_Static_assert(sizeof(AliSDLNativeMutexAttribute)==8,"Orbis x86-64 handle");
_Static_assert(sizeof(pthread_mutex_t)>=8,"Native mutex handle needs eight bytes");
_Static_assert(offsetof(AliSDLProtectedMutexAttribute,handle)==8,"Left canary");
_Static_assert(offsetof(AliSDLProtectedMutexAttribute,after)==16,"Right canary");
static inline int ali_sdl_attribute_intact(const AliSDLProtectedMutexAttribute *a){
    return a->before==ALI_SDL_ATTR_LEFT&&a->after==ALI_SDL_ATTR_RIGHT;
}
static inline int ali_sdl_recursive_mutex_init(pthread_mutex_t *mutex){
    if(!mutex)return EINVAL;
    AliSDLProtectedMutexAttribute a={ALI_SDL_ATTR_LEFT,NULL,ALI_SDL_ATTR_RIGHT};
    int code=ali_sdl_native_attr_init(&a.handle);
    if(!ali_sdl_attribute_intact(&a))return EOVERFLOW;
    if(code)return code;
    code=ali_sdl_native_attr_settype(&a.handle,PTHREAD_MUTEX_RECURSIVE);
    if(!ali_sdl_attribute_intact(&a))return EOVERFLOW;
    if(!code)code=ali_sdl_native_mutex_init(mutex,&a.handle);
    if(!ali_sdl_attribute_intact(&a))return EOVERFLOW;
    int destroyed=ali_sdl_native_attr_destroy(&a.handle);
    if(!ali_sdl_attribute_intact(&a))return EOVERFLOW;
    if(!code&&destroyed){pthread_mutex_destroy(mutex);return destroyed;}
    return code;
}
