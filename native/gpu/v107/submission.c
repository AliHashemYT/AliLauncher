/* Observe the actual driver boundary without changing or dropping submissions. */
#include <stdint.h>
#include <stddef.h>
#include <errno.h>
#include <string.h>
#include <stdio.h>
#ifndef PS4JAVA_GPU_SUBMISSION_REFERENCE
#include <orbis/libkernel.h>
#else
extern int32_t sceKernelGetModuleList(uint32_t*,size_t,size_t*);
extern int32_t sceKernelDlsym(int32_t,const char*,void**);
extern int32_t sceKernelQueryMemoryProtection(void*,void**,void**,int32_t*);
extern const char* sceKernelGetFsSandboxRandomWord(void);
extern uint32_t sceKernelLoadStartModule(const char*,size_t,const void*,uint32_t,void*,void*);
#endif
#include "trace.h"
#include "module_shape.h"
static void (*flush_garlic)(void);
static int32_t (*submit_buffers)(uint32_t,void*[],uint32_t*,void*[],uint32_t*);
static int32_t (*submits_allowed)(void);
static int named_seen;
static int identification_incomplete;
static int checked_entry(void* entry){
    const uint64_t guard=UINT64_C(0x37cae9718d430b65);
    struct {uint64_t before;void* begin;void* end;int32_t protection;uint32_t pad;uint64_t after;}
        mapped={guard,NULL,NULL,0,UINT32_C(0x7351a029),guard};
    int code=sceKernelQueryMemoryProtection(entry,&mapped.begin,&mapped.end,&mapped.protection);
    if(mapped.before!=guard || mapped.after!=guard || mapped.pad!=UINT32_C(0x7351a029))return EFAULT;
    if(!code && (!(mapped.protection&4) || (uintptr_t)entry<16384 || (uintptr_t)entry<(uintptr_t)mapped.begin || (uintptr_t)entry>=(uintptr_t)mapped.end))code=EFAULT;
    return code;
}
static int valid_module(const GpuModuleInfo* info){
    /* This firmware can return size zero after writing the public 352-byte view. */
    if((info->size!=0 && info->size!=sizeof(*info)) || !memchr(info->name,0,sizeof(info->name)) || !info->name[0] || !info->segmentCount || info->segmentCount>4)return EPROTO;
    for(uint32_t i=0;i<info->segmentCount;++i){
        uint64_t begin=info->segments[i].start;uint32_t bytes=info->segments[i].bytes;
        if(begin<16384 || !bytes || begin>UINT64_MAX-bytes)return EPROTO;
    }
    return 0;
}
static int contains(const GpuModuleInfo* info,void* entry){
    uintptr_t address=(uintptr_t)entry;
    for(uint32_t i=0;i<info->segmentCount;++i)if(address>=info->segments[i].start && address<info->segments[i].start+info->segments[i].bytes)return 1;
    return 0;
}
static int resolve_loaded(void){
    flush_garlic=NULL;submit_buffers=NULL;submits_allowed=NULL;named_seen=0;identification_incomplete=0;
    const uint64_t guard=UINT64_C(0x37cae9718d430b65);
    struct {uint64_t before;uint32_t handles[256];uint64_t after;} list={guard,{0},guard};
    struct {uint64_t before;size_t value;uint64_t after;} count={guard,SIZE_MAX,guard};
    ps4java_gpu_trace("before-gnm-module-list",0,0);
    int code=sceKernelGetModuleList(list.handles,256,&count.value);
    ps4java_gpu_trace("after-gnm-module-list",0,code);
    int intact=list.before==guard && list.after==guard && count.before==guard && count.after==guard;
    ps4java_gpu_trace("gnm-module-list-canaries",0,intact?0:EFAULT);
    if(!intact)return EFAULT;
    if(code)return code;
    if(!count.value || count.value>256)return EOVERFLOW;
    ps4java_gpu_trace("gnm-module-list-count",0,(int)count.value);
    void *flush=NULL,*submit=NULL,*allowed=NULL;unsigned pairs=0;
    for(size_t i=0;i<count.value;++i){
        if(list.handles[i]>INT32_MAX)return EPROTO;
        for(size_t j=0;j<i;++j)if(list.handles[j]==list.handles[i])return EPROTO;
    }
    for(size_t i=0;i<count.value;++i){
        int32_t handle=(int32_t)list.handles[i];
        void *candidate_flush=NULL,*candidate_submit=NULL,*candidate_allowed=NULL;
        ps4java_gpu_trace("gnm-module-candidate",0,handle);
        struct {uint64_t before;GpuModuleInfo value;uint64_t after;} info={guard,{0},guard};
        info.value.size=sizeof(info.value);
        code=raw_gpu_module_info(list.handles[i],&info.value);
        ps4java_gpu_trace("gnm-module-info",0,code);
        if(info.before!=guard || info.after!=guard){ps4java_gpu_trace("gnm-module-info-validation",0,EFAULT);return EFAULT;}
        if(code){identification_incomplete=1;continue;}
        if(memchr(info.value.name,0,sizeof(info.value.name)) && strstr(info.value.name,"GnmDriver"))named_seen=1;
        code=valid_module(&info.value);ps4java_gpu_trace("gnm-module-info-validation",0,code);
        if(code){identification_incomplete=1;continue;}
        if(!strstr(info.value.name,"GnmDriver"))continue;
        named_seen=1;
        code=sceKernelDlsym(handle,"sceGnmFlushGarlic",&candidate_flush);
        if(!code && !candidate_flush)code=ENOENT;
        ps4java_gpu_trace("resolve-sceGnmFlushGarlic",0,code);
        if(code)continue;
        code=sceKernelDlsym(handle,"sceGnmSubmitCommandBuffers",&candidate_submit);
        if(!code && !candidate_submit)code=ENOENT;
        ps4java_gpu_trace("resolve-sceGnmSubmitCommandBuffers",0,code);
        if(code)continue;
        code=sceKernelDlsym(handle,"sceGnmAreSubmitsAllowed",&candidate_allowed);
        if(!code && !candidate_allowed)code=ENOENT;
        ps4java_gpu_trace("resolve-sceGnmAreSubmitsAllowed",0,code);
        if(code)continue;
        if(!contains(&info.value,candidate_flush) || !contains(&info.value,candidate_submit) || !contains(&info.value,candidate_allowed)){ps4java_gpu_trace("gnm-module-entry-containment",0,EFAULT);continue;}
        ps4java_gpu_trace("gnm-module-entry-containment",0,0);
        code=checked_entry(candidate_flush);ps4java_gpu_trace("validate-sceGnmFlushGarlic-address",0,code);
        if(code)continue;
        code=checked_entry(candidate_submit);ps4java_gpu_trace("validate-sceGnmSubmitCommandBuffers-address",0,code);
        if(code)continue;
        code=checked_entry(candidate_allowed);ps4java_gpu_trace("validate-sceGnmAreSubmitsAllowed-address",0,code);
        if(code)continue;
        if(++pairs>1){ps4java_gpu_trace("gnm-module-pair-ambiguous",0,EEXIST);return EEXIST;}
        flush=candidate_flush;submit=candidate_submit;allowed=candidate_allowed;
        ps4java_gpu_trace("gnm-module-pair-found",0,handle);
    }
    if(!flush || !submit || !allowed)return ENOENT;
    /* Publish only the complete pair before the worker is created. The module
       remains loaded until the process exits; no in-flight pointer is unloaded. */
    flush_garlic=(void (*)(void))flush;
    submit_buffers=(int32_t (*)(uint32_t,void*[],uint32_t*,void*[],uint32_t*))submit;
    submits_allowed=(int32_t (*)(void))allowed;
    return 0;
}
int ps4java_gpu_submission_resolve(void){
    int code=resolve_loaded();
    if(code!=ENOENT || named_seen)return code;
    if(identification_incomplete)return EPROTO;
    /* Public homebrew load route, using this process's existing sandbox mount.
       Do not log its word/path or redistribute any firmware module. */
    const char* word=sceKernelGetFsSandboxRandomWord();
    size_t length=word?strnlen(word,65):0;
    if(!length || length>64)code=EINVAL;
    else for(size_t i=0;i<length;++i)if(!((word[i]>='a'&&word[i]<='z') || (word[i]>='A'&&word[i]<='Z') || (word[i]>='0'&&word[i]<='9') || word[i]=='_')){code=EINVAL;break;}
    /* ENOENT here means the word passed every validation. */
    if(code==ENOENT)code=0;
    ps4java_gpu_trace("gnm-sandbox-word-validation",0,code);
    if(code)return code;
    char path[128];int bytes=snprintf(path,sizeof(path),"/%s/common/lib/libSceGnmDriver.sprx",word);
    if(bytes<0 || (size_t)bytes>=sizeof(path))return ENAMETOOLONG;
    int start=0;ps4java_gpu_trace("before-gnm-sandbox-load",0,0);
    int32_t handle=(int32_t)sceKernelLoadStartModule(path,0,NULL,0,NULL,&start);
    ps4java_gpu_trace("after-gnm-sandbox-load",0,handle);
    ps4java_gpu_trace("gnm-sandbox-module-start",0,start);
    if(handle<0 || start<0)return handle<0?handle:start;
    return resolve_loaded();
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
int32_t __wrap_sceGnmAreSubmitsAllowed(void){
    ps4java_gpu_trace("before-sceGnmAreSubmitsAllowed",5,0);
    int32_t code=submits_allowed();
    ps4java_gpu_trace("after-sceGnmAreSubmitsAllowed",5,code);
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
