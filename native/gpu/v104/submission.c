/* Observe the actual driver boundary without changing or dropping submissions. */
#include <stdint.h>
#include "trace.h"
extern void __real_sceGnmFlushGarlic(void);
extern int32_t __real_sceGnmSubmitCommandBuffers(uint32_t,void*[],uint32_t*,void*[],uint32_t*);
void __wrap_sceGnmFlushGarlic(void){
    ps4java_gpu_trace("before-sceGnmFlushGarlic",5,0);
    __real_sceGnmFlushGarlic();
    ps4java_gpu_trace("after-sceGnmFlushGarlic",5,0);
}
int32_t __wrap_sceGnmSubmitCommandBuffers(uint32_t count,void* dcb[],uint32_t* sizes,void* ccb[],uint32_t* ccb_sizes){
    ps4java_gpu_trace("before-sceGnmSubmitCommandBuffers",5,0);
    int32_t code=__real_sceGnmSubmitCommandBuffers(count,dcb,sizes,ccb,ccb_sizes);
    ps4java_gpu_trace("after-sceGnmSubmitCommandBuffers",5,code);
    return code;
}

/* A va_copy protects the original logging arguments passed to Mesa's logger. */
#include <stdarg.h>
extern void mesa_log_v(int,const char*,const char*,va_list);
extern void ps4java_gpu_driver_log(int,const char*,const char*,va_list);
void __wrap_mesa_log(int level,const char* tag,const char* format,...){
    va_list args,copy;va_start(args,format);va_copy(copy,args);
    ps4java_gpu_driver_log(level,tag,format,copy);va_end(copy);
    mesa_log_v(level,tag,format,args);va_end(args);
}
