/* Observe the actual driver boundary without changing or dropping submissions. */
#include <stdint.h>
#include <stddef.h>
#include <errno.h>
#ifndef PS4JAVA_GPU_SUBMISSION_REFERENCE
#include <orbis/libkernel.h>
#else
extern uint32_t sceKernelLoadStartModule(const char*,size_t,const void*,uint32_t,void*,void*);
extern int32_t sceKernelDlsym(int32_t,const char*,void**);
extern int32_t sceKernelQueryMemoryProtection(void*,void**,void**,int32_t*);
#endif
#include "trace.h"
static void (*flush_garlic)(void);
static int32_t (*submit_buffers)(uint32_t,void*[],uint32_t*,void*[],uint32_t*);
static int checked_entry(void* entry){
    void* begin=NULL;void* end=NULL;int32_t protection=0;
    int code=sceKernelQueryMemoryProtection(entry,&begin,&end,&protection);
    if(!code && (!(protection&4) || (uintptr_t)entry<(uintptr_t)begin || (uintptr_t)entry>=(uintptr_t)end))code=EFAULT;
    return code;
}
int ps4java_gpu_submission_resolve(void){
    int start=0;
    ps4java_gpu_trace("before-gnm-module-load",0,0);
    int32_t handle=(int32_t)sceKernelLoadStartModule("/system/common/lib/libSceGnmDriver.sprx",0,NULL,0,NULL,&start);
    ps4java_gpu_trace("after-gnm-module-load",0,handle);
    ps4java_gpu_trace("gnm-module-start",0,start);
    if(handle<0 || start<0)return handle<0?handle:start;
    void *flush=NULL,*submit=NULL;
    int code=sceKernelDlsym(handle,"sceGnmFlushGarlic",&flush);
    if(!code && !flush)code=ENOENT;
    ps4java_gpu_trace("resolve-sceGnmFlushGarlic",0,code);
    if(code)return code;
    code=sceKernelDlsym(handle,"sceGnmSubmitCommandBuffers",&submit);
    if(!code && !submit)code=ENOENT;
    ps4java_gpu_trace("resolve-sceGnmSubmitCommandBuffers",0,code);
    if(code)return code;
    code=checked_entry(flush);ps4java_gpu_trace("validate-sceGnmFlushGarlic-address",0,code);
    if(code)return code;
    code=checked_entry(submit);ps4java_gpu_trace("validate-sceGnmSubmitCommandBuffers-address",0,code);
    if(code)return code;
    /* Publish only the complete pair before the worker is created. The module
       remains loaded until the process exits; no in-flight pointer is unloaded. */
    flush_garlic=(void (*)(void))flush;
    submit_buffers=(int32_t (*)(uint32_t,void*[],uint32_t*,void*[],uint32_t*))submit;
    return 0;
}
void __wrap_sceGnmFlushGarlic(void){
    ps4java_gpu_trace("before-sceGnmFlushGarlic",5,0);
    flush_garlic();
    ps4java_gpu_trace("after-sceGnmFlushGarlic",5,0);
}
int32_t __wrap_sceGnmSubmitCommandBuffers(uint32_t count,void* dcb[],uint32_t* sizes,void* ccb[],uint32_t* ccb_sizes){
    ps4java_gpu_trace("before-sceGnmSubmitCommandBuffers",5,0);
    int32_t code=submit_buffers(count,dcb,sizes,ccb,ccb_sizes);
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
