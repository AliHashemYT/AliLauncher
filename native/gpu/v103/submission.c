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
