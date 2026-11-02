/* Host-only native ABI seam: writes real 8-byte opaque handles and uses actual
 * pthread mutex attributes. Failure/overrun injection is test evidence only. */
#include "SDL_orbismutexattr.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
struct AliSDLNativeMutexAttributeObject { pthread_mutexattr_t actual; };
static int fault_mode,live_attributes,attribute_creates,attribute_destroys;
static AliSDLNativeMutexAttribute retained;
int ali_sdl_native_attr_init(AliSDLNativeMutexAttribute *out){
    if(fault_mode==1)return ENOMEM;
    AliSDLNativeMutexAttribute a=calloc(1,sizeof(*a));if(!a)return ENOMEM;
    int code=pthread_mutexattr_init(&a->actual);if(code){free(a);return code;}
    *out=a;++live_attributes;++attribute_creates;
    if(fault_mode==5){uint64_t bad=0;memcpy((char*)out+sizeof(*out),&bad,sizeof(bad));retained=a;}
    return 0;
}
int ali_sdl_native_attr_settype(AliSDLNativeMutexAttribute *a,int type){
    return fault_mode==2?EINVAL:pthread_mutexattr_settype(&(*a)->actual,type);
}
int ali_sdl_native_attr_destroy(AliSDLNativeMutexAttribute *a){
    int code=pthread_mutexattr_destroy(&(*a)->actual);free(*a);*a=NULL;--live_attributes;++attribute_destroys;
    return fault_mode==4?EBUSY:code;
}
int ali_sdl_native_mutex_init(pthread_mutex_t *m,const AliSDLNativeMutexAttribute *a){
    return fault_mode==3?EAGAIN:pthread_mutex_init(m,&(*a)->actual);
}
int ali_sdl_reference_check_mutex_abi(void){
    unsigned checks=0;pthread_mutex_t m;
    const int wanted[]={0,ENOMEM,EINVAL,EAGAIN,EBUSY,EOVERFLOW};
    for(fault_mode=0;fault_mode<6;fault_mode++){
        int code=ali_sdl_recursive_mutex_init(&m);++checks;if(code!=wanted[fault_mode])return 20+fault_mode;
        if(!fault_mode){
            ++checks;if(pthread_mutex_lock(&m))return 30;
            ++checks;if(pthread_mutex_trylock(&m))return 31;
            ++checks;if(pthread_mutex_unlock(&m)||pthread_mutex_unlock(&m)||pthread_mutex_destroy(&m))return 32;
        }
        if(fault_mode==5){
            /* The production helper intentionally stops without another native
             * call after canary corruption. The fixture owns/drains its object. */
            pthread_mutexattr_destroy(&retained->actual);free(retained);retained=NULL;--live_attributes;++attribute_destroys;
        }
        ++checks;if(live_attributes)return 40+fault_mode;
    }
    fault_mode=0;++checks;if(attribute_creates!=attribute_destroys)return 50;
    printf("SDL_MUTEX_ABI_REFERENCE_OK checks=%u pointer_handle=8 injected_failures=5 canary_rejection=1 balanced_attributes=1\n",checks);
    return 0;
}
