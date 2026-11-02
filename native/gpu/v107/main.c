/* Separate hardware diagnostic: durable phases and explicit worker stack. */
#include "../probe.h"
#include "trace.h"
#include "identity.h"
#include "fault.h"
extern int ps4java_gpu_submission_resolve(void);
#include <stdlib.h>
#include <orbis/libkernel.h>
#include <orbis/SystemService.h>
#include <orbis/Sysmodule.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/stat.h>
#include <string.h>
#include <errno.h>
#include <stdarg.h>
enum { GPU_STACK_BYTES=8*1024*1024 };
static FILE* trace_file;
static FILE* driver_log;
static size_t driver_log_bytes;
static atomic_flag driver_lock=ATOMIC_FLAG_INIT;
static atomic_flag trace_lock=ATOMIC_FLAG_INIT;
static _Atomic int worker_done;
static Ps4JavaGpuReport result;
static int worker_code, stack_query_code;
static int exit_module_code=ENOSYS;
static size_t measured_stack_bytes, main_stack_bytes;
static void* measured_stack_base;
void ps4java_gpu_trace(const char* operation,int stage,int code){
    while(atomic_flag_test_and_set_explicit(&trace_lock,memory_order_acquire))sceKernelUsleep(100);
    if(trace_file){fprintf(trace_file,"{\"operation\":\"%s\",\"stage\":%d,\"code\":%d}\n",operation,stage,code);
        fflush(trace_file);fsync(fileno(trace_file));}
    atomic_flag_clear_explicit(&trace_lock,memory_order_release);
}
/* Dedicated bounded capture: never closes or replaces the standard streams. */
void ps4java_gpu_driver_log(int level,const char* tag,const char* format,va_list args){
    char line[4096];int count=vsnprintf(line,sizeof(line),format,args);
    if(count<0)return;
    size_t n=(size_t)count<sizeof(line)?(size_t)count:sizeof(line)-1;
    while(atomic_flag_test_and_set_explicit(&driver_lock,memory_order_acquire))sceKernelUsleep(100);
    if(driver_log && driver_log_bytes+n+18<=1024U*1024U){
        (void)level;(void)tag;fwrite(line,1,n,driver_log);fputc('\n',driver_log);
        if((size_t)count>=sizeof(line))fputs("[line truncated]\n",driver_log);
        driver_log_bytes+=n+18;fflush(driver_log);fsync(fileno(driver_log));
    }
    atomic_flag_clear_explicit(&driver_lock,memory_order_release);
}
static int stack_query(void** address,size_t* bytes){
    pthread_attr_t attributes; int code=pthread_attr_init(&attributes);
    if(code)return code;
    code=pthread_attr_get_np(pthread_self(),&attributes);
    if(!code)code=pthread_attr_getstack(&attributes,address,bytes);
    int destroyed=pthread_attr_destroy(&attributes);return code?code:destroyed;
}
static void* worker(void* ignored){
    (void)ignored;ps4java_gpu_trace("worker-entered",0,0);
    stack_query_code=stack_query(&measured_stack_base,&measured_stack_bytes);
    ps4java_gpu_trace("worker-stack-query",0,stack_query_code);
    while(atomic_flag_test_and_set_explicit(&trace_lock,memory_order_acquire))sceKernelUsleep(100);
    if(trace_file){fprintf(trace_file,"{\"requestedStackBytes\":%u,\"measuredStackBytes\":%llu}\n",GPU_STACK_BYTES,(unsigned long long)measured_stack_bytes);fflush(trace_file);fsync(fileno(trace_file));}
    atomic_flag_clear_explicit(&trace_lock,memory_order_release);
    if(stack_query_code || measured_stack_bytes<GPU_STACK_BYTES)worker_code=stack_query_code?stack_query_code:EOVERFLOW;
    else { ps4java_gpu_trace("before-probe",0,0);worker_code=ps4java_gpu_probe(&result);ps4java_gpu_trace("after-probe",result.stage,worker_code); }
    atomic_store_explicit(&worker_done,1,memory_order_release);return NULL;
}
static void quoted(FILE* output,const char* input){
    fputc('"',output);for(size_t i=0;i<VK_MAX_PHYSICAL_DEVICE_NAME_SIZE && input[i];++i){unsigned char c=(unsigned char)input[i];
        if(c=='"'||c=='\\'){fputc('\\',output);fputc(c,output);}else if(c>=32&&c<127)fputc(c,output);else fprintf(output,"\\u%04x",c);}
    fputc('"',output);
}
static int finish(void){
    /* Initialize the same shell service used by the verified diagnostic app.
       Never return through the CRT after a rejected exit request. */
    if(exit_module_code){ps4java_gpu_trace("shell-exit-unavailable",0,exit_module_code);for(;;)sceKernelUsleep(100000);}
    int returned=sceSystemServiceLoadExec("exit",NULL);
    ps4java_gpu_trace("shell-exit-returned",0,returned);
    for(;;)sceKernelUsleep(100000);
}

int main(void){
    mkdir("/data/ps4java",0700);mkdir("/data/ps4java/gpu-probe",0700);
    unsigned long long run=sceKernelGetProcessTime();char prefix[256],path[280];
    snprintf(prefix,sizeof(prefix),"/data/ps4java/gpu-probe/v107-%llu",run);
    snprintf(path,sizeof(path),"%s-trace.jsonl",prefix);trace_file=fopen(path,"wb");if(!trace_file)return finish();
    fprintf(trace_file,"{\"schema\":2,\"appVersion\":\"1.07\",\"buildId\":\"%s\",\"runId\":\"%llu\",\"driverArchiveSha256\":\"%s\"}\n",PS4JAVA_GPU_BUILD_ID,run,PS4JAVA_GPU_DRIVER_SHA);
    ps4java_gpu_trace("main-entered",0,0);
    exit_module_code=(int32_t)sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_SYSTEM_SERVICE);
    ps4java_gpu_trace("system-service-init",0,exit_module_code);
    if(exit_module_code)return finish();
    /* Capture the driver's existing diagnostics before its first initialization. */
    snprintf(path,sizeof(path),"%s-driver.log",prefix);
    driver_log=fopen(path,"wb");
    int log_code=driver_log?0:EIO;
    if(driver_log){fprintf(driver_log,"PS4JAVA GPU 1.07 build=%s run=%llu\n",PS4JAVA_GPU_BUILD_ID,run);fflush(driver_log);fsync(fileno(driver_log));driver_log_bytes=128;}
    if(!log_code)log_code=setenv("MESA_LOG","null",1);
    if(!log_code)log_code=setenv("MESA_LOG_LEVEL","debug",1);
    if(!log_code)log_code=setenv("ORBIS_DRM_TRACE","1",1);
    if(!log_code)log_code=setenv("ORBIS_TRACE_SUBMITS","1",1);
    if(!log_code && (!getenv("ORBIS_DRM_TRACE") || strcmp(getenv("ORBIS_DRM_TRACE"),"1")))log_code=EPROTO;
    ps4java_gpu_trace("driver-log-configured",0,log_code);
    if(log_code)return finish();

    snprintf(path,sizeof(path),"%s-fault.json",prefix);
    FILE* fault_file=fopen(path,"wb");
    int fault_code=fault_file?ps4java_gpu_fault_install(fileno(fault_file),(uintptr_t)&main,PS4JAVA_GPU_BUILD_ID,run):EIO;
    ps4java_gpu_trace("fault-capture-install",0,fault_code);
    if(fault_code)return finish();
    int module_code=ps4java_gpu_submission_resolve();
    if(module_code){ps4java_gpu_trace("shell-exit-request",0,module_code);return finish();}
    const char* const debug_names[]={"ORBIS_ASK_GNM","ORBIS_ASK_HS_LAYOUT","ORBIS_DUMP_INIT_STATE","ORBIS_WRITE_REGS","ORBIS_READ_REGS","ORBIS_GS_RING_REGS"};
    unsigned debug_mask=0;for(unsigned i=0;i<6;++i)if(getenv(debug_names[i])!=NULL)debug_mask|=1U<<i;
    fprintf(trace_file,"{\"intrusiveDebugFlagsMask\":%u}\n",debug_mask);fflush(trace_file);fsync(fileno(trace_file));
    if(debug_mask){
        int configured=setenv("ORBIS_READ_REGS_AT","4294967295",1);
        const char* retained=getenv("ORBIS_READ_REGS_AT");
        if(configured || !retained || strcmp(retained,"4294967295"))configured=EPROTO;
        ps4java_gpu_trace("defer-register-debug",0,configured);
        if(configured)return finish();
    }
    void* main_base=NULL;int main_query=stack_query(&main_base,&main_stack_bytes);
    fprintf(trace_file,"{\"mainStackQueryCode\":%d,\"mainStackBytes\":%llu}\n",main_query,(unsigned long long)main_stack_bytes);fflush(trace_file);fsync(fileno(trace_file));
    pthread_attr_t attributes;int code=pthread_attr_init(&attributes);ps4java_gpu_trace("worker-attributes-init",0,code);
    int initialized=!code;
    if(!code)code=pthread_attr_setstacksize(&attributes,GPU_STACK_BYTES);
    ps4java_gpu_trace("worker-stack-request",0,code);
    pthread_t thread;int created=0,joined=0;
    if(!code){code=pthread_create(&thread,&attributes,worker,NULL);created=!code;}
    ps4java_gpu_trace("worker-created",0,code);
    if(initialized){int destroy=pthread_attr_destroy(&attributes);ps4java_gpu_trace("worker-attributes-destroy",0,destroy);}
    if(created){
        uint64_t deadline=sceKernelGetProcessTime()+UINT64_C(30000000);
        while(!atomic_load_explicit(&worker_done,memory_order_acquire)&&sceKernelGetProcessTime()<deadline)sceKernelUsleep(10000);
        if(atomic_load_explicit(&worker_done,memory_order_acquire)){code=pthread_join(thread,NULL);joined=!code;if(!code)code=worker_code;}
        else code=ETIMEDOUT;
    }
    Ps4JavaGpuReport summary;memset(&summary,0,sizeof(summary));
    int observed_stack_code=ECANCELED;size_t observed_stack_bytes=0;
    if(joined){summary=result;observed_stack_code=stack_query_code;observed_stack_bytes=measured_stack_bytes;}
    ps4java_gpu_trace(joined?"worker-joined":"worker-not-joined",summary.stage,code);
    /* A timed-out worker retains process-owned memory until shell shutdown. */
    snprintf(path,sizeof(path),"%s-summary.json",prefix);FILE* output=fopen(path,"wb");
    if(output){fprintf(output,"{\"schema\":2,\"status\":\"gpu_worker_returned\",\"appVersion\":\"1.07\",\"buildId\":\"%s\",\"runId\":\"%llu\",\"driverArchiveSha256\":\"%s\",\"code\":%d,\"stage\":%d,\"mainStackQueryCode\":%d,\"mainStackBytes\":%llu,\"requestedStackBytes\":%u,\"stackQueryCode\":%d,\"measuredStackBytes\":%llu,\"workerCreated\":%s,\"workerJoined\":%s,\"nativeBuild\":%s,\"deviceSelected\":%s,\"softwareRejected\":%s,\"deviceName\":",PS4JAVA_GPU_BUILD_ID,run,PS4JAVA_GPU_DRIVER_SHA,code,summary.stage,main_query,(unsigned long long)main_stack_bytes,GPU_STACK_BYTES,observed_stack_code,(unsigned long long)observed_stack_bytes,created?"true":"false",joined?"true":"false",summary.native_build?"true":"false",summary.device_selected?"true":"false",summary.software_rejected?"true":"false");quoted(output,summary.device_name);
        fprintf(output,",\"vendorId\":%u,\"deviceId\":%u,\"apiVersion\":%u,\"zinkExtensionMask\":%u,\"drawSubmitted\":%s,\"drawCompleted\":%s,\"readbackVerified\":%s,\"cleanupComplete\":%s,\"sampledRgba\":[%u,%u,%u,%u],\"videoOutPresented\":false,\"openGL32Verified\":false,\"nativePlay\":false}\n",summary.vendor_id,summary.device_id,summary.api_version,summary.zink_extension_mask,summary.draw_submitted?"true":"false",summary.draw_completed?"true":"false",summary.readback_verified?"true":"false",summary.cleanup_complete?"true":"false",summary.sampled_rgba[0],summary.sampled_rgba[1],summary.sampled_rgba[2],summary.sampled_rgba[3]);fflush(output);fsync(fileno(output));fclose(output);}
    ps4java_gpu_trace("shell-exit-request",summary.stage,code);return finish();
}
