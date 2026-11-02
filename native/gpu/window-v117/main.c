/* Standalone compile/link candidate. No installed/console success is implied. */
#include "../egl-v109/probe.h"
#include "../probe.h"
#include "../v107/fault.h"
#include "identity.h"
#include "window.h"
#include "fault.h"
#include <orbis/libkernel.h>
#include <orbis/SystemService.h>
#include <orbis/Sysmodule.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <sys/stat.h>
#include <stdarg.h>
extern int ps4java_gpu_submission_resolve(void);
extern int ps4java_gpu_video_initialize(void);
extern int ps4java_gpu_java_probe(void);
extern int ps4java_gpu_java_verified(void);
extern void ps4java_gpu_java_json(FILE*);
enum { STACK_BYTES=8*1024*1024 };
static FILE *trace_file,*driver_file;
static atomic_flag trace_lock=ATOMIC_FLAG_INIT,driver_lock=ATOMIC_FLAG_INIT;
static size_t driver_bytes,stack_bytes;
static int module_code=ENOSYS,worker_code=ECANCELED,stack_code=ECANCELED;
static _Atomic int worker_done;
static Ps4JavaEglReport result;
static Ps4JavaGpuReport native_result;
static Ps4JavaGpuWindowReport window_result;
static int native_fault_fd=-1;
static unsigned long long native_run;
static void identity(FILE* file,unsigned long long run,int closed){
    fprintf(file,"{\"schema\":1,\"appVersion\":\"1.17\",\"probe\":\"native-java-gpu-window-v117\",\"buildId\":\"%s\",\"runId\":\"%llu\",\"driverArchiveSha256\":\"%s\",\"eglArchiveSetSha256\":\"%s\",\"faultRecordAppVersion\":\"1.17\"",PS4JAVA_GPU_BUILD_ID,run,PS4JAVA_GPU_DRIVER_SHA,PS4JAVA_EGL_ARCHIVE_SET_SHA);
    if(closed)fputc('}',file);
}
void ps4java_gpu_trace(const char* op,int stage,int code){
    while(atomic_flag_test_and_set_explicit(&trace_lock,memory_order_acquire))sceKernelUsleep(100);
    if(trace_file){fprintf(trace_file,"{\"operation\":\"%s\",\"stage\":%d,\"code\":%d}\n",op,stage,code);fflush(trace_file);fsync(fileno(trace_file));}
    atomic_flag_clear_explicit(&trace_lock,memory_order_release);
}
void ps4java_gpu_driver_log(int level,const char* tag,const char* format,va_list args){
    char line[4096];int count=vsnprintf(line,sizeof(line),format,args);if(count<0)return;
    size_t n=(size_t)count<sizeof(line)?(size_t)count:sizeof(line)-1;
    while(atomic_flag_test_and_set_explicit(&driver_lock,memory_order_acquire))sceKernelUsleep(100);
    if(driver_file && driver_bytes+n+18<=1024U*1024U){(void)level;(void)tag;fwrite(line,1,n,driver_file);fputc('\n',driver_file);if((size_t)count>=sizeof(line))fputs("[line truncated]\n",driver_file);driver_bytes+=n+18;fflush(driver_file);fsync(fileno(driver_file));}
    atomic_flag_clear_explicit(&driver_lock,memory_order_release);
}
static void quoted(FILE* file,const char* s){fputc('"',file);for(;*s;++s){unsigned char c=(unsigned char)*s;if(c=='"'||c=='\\'){fputc('\\',file);fputc(c,file);}else if(c>=32&&c<127)fputc(c,file);else fprintf(file,"\\u%04x",c);}fputc('"',file);}
void ps4java_gpu_java_stage(const char* stage){
    while(atomic_flag_test_and_set_explicit(&trace_lock,memory_order_acquire))sceKernelUsleep(100);
    if(trace_file){fputs("{\"javaStage\":",trace_file);quoted(trace_file,stage);fputs("}\n",trace_file);fflush(trace_file);fsync(fileno(trace_file));}
    atomic_flag_clear_explicit(&trace_lock,memory_order_release);
}
static _Noreturn void finish(int stage,int exit_code){
    if(!module_code){ps4java_gpu_trace("shell-exit-request",stage,exit_code);int code=sceSystemServiceLoadExec("exit",NULL);ps4java_gpu_trace("shell-exit-returned",0,code);}
    else ps4java_gpu_trace("shell-exit-unavailable",0,module_code);
    for(;;)sceKernelUsleep(100000);
}
static void* worker(void* ignored){
    (void)ignored;pthread_attr_t attr;void* base=NULL;stack_code=pthread_attr_init(&attr);
    if(!stack_code){stack_code=pthread_attr_get_np(pthread_self(),&attr);if(!stack_code)stack_code=pthread_attr_getstack(&attr,&base,&stack_bytes);int destroyed=pthread_attr_destroy(&attr);if(!stack_code)stack_code=destroyed;}
    ps4java_gpu_trace("worker-stack-query",0,stack_code);
    if(stack_code || stack_bytes<STACK_BYTES)worker_code=stack_code?stack_code:EOVERFLOW;
    else {worker_code=ps4java_gpu_probe(&native_result);
        if(!worker_code && (!native_result.native_build || !native_result.device_selected || native_result.software_rejected || !native_result.readback_verified || !native_result.cleanup_complete || native_result.vendor_id!=0x1002 || native_result.device_id!=0x9920))worker_code=ENODEV;
        ps4java_gpu_trace("native-radv-precheck",native_result.stage,worker_code);
        if(!worker_code)worker_code=ps4java_egl_probe(&result);
        if(!worker_code)worker_code=ps4java_gpu_window_probe(&window_result);
        if(!worker_code){worker_code=ps4java_gpu_fault_restore();ps4java_gpu_trace("fault-capture-restored-before-jvm",0,worker_code);}
        if(!worker_code)worker_code=ps4java_gpu_java_probe();}
    atomic_store_explicit(&worker_done,1,memory_order_release);return NULL;
}
int main(void){
    /* Service initialization also precedes a failed log open, avoiding CRT exit. */
    module_code=(int32_t)sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_SYSTEM_SERVICE);
    mkdir("/data/ps4java",0700);mkdir("/data/ps4java/gpu-probe",0700);
    unsigned long long run=sceKernelGetProcessTime();native_run=run;char prefix[256],path[288];
    snprintf(prefix,sizeof(prefix),"/data/ps4java/gpu-probe/v117-%llu",run);
    snprintf(path,sizeof(path),"%s-trace.jsonl",prefix);trace_file=fopen(path,"wb");if(!trace_file)finish(0,EIO);
    identity(trace_file,run,1);fputc('\n',trace_file);
    ps4java_gpu_trace("system-service-init",0,module_code);if(module_code)finish(0,module_code);
    int video_module_code=ps4java_gpu_video_initialize();if(video_module_code)finish(0,video_module_code);
    snprintf(path,sizeof(path),"%s-driver.log",prefix);driver_file=fopen(path,"wb");if(!driver_file)finish(0,EIO);
    identity(driver_file,run,1);fputc('\n',driver_file);fflush(driver_file);fsync(fileno(driver_file));driver_bytes=(size_t)ftell(driver_file);
    if(setenv("ORBIS_EGL_MODE","1280x720",1) || setenv("ORBIS_WSI_NO_DEFER","1",1) || setenv("MESA_LOG","null",1) || setenv("MESA_LOG_LEVEL","debug",1) || setenv("ORBIS_DRM_TRACE","1",1) || setenv("ORBIS_TRACE_SUBMITS","1",1))finish(0,EIO);
    snprintf(path,sizeof(path),"%s-fault.json",prefix);FILE* fault=fopen(path,"wb");
    int code=fault?0:EIO;
    if(!code){native_fault_fd=fileno(fault);code=ps4java_gpu_fault_install(native_fault_fd,(uintptr_t)&main,PS4JAVA_GPU_BUILD_ID,native_run);}
    ps4java_gpu_trace("native-fault-capture-installed-before-jvm",0,code);if(code)finish(0,code);
    code=ps4java_gpu_submission_resolve();ps4java_gpu_trace("gnm-provider-init",0,code);if(code)finish(0,code);
    const char* debug[]={"ORBIS_ASK_GNM","ORBIS_ASK_HS_LAYOUT","ORBIS_DUMP_INIT_STATE","ORBIS_WRITE_REGS","ORBIS_READ_REGS","ORBIS_GS_RING_REGS"};
    for(unsigned i=0;i<sizeof(debug)/sizeof(debug[0]);++i)if(getenv(debug[i])){if(setenv("ORBIS_READ_REGS_AT","4294967295",1))finish(0,EIO);break;}
    pthread_attr_t attr;code=pthread_attr_init(&attr);int attr_init=!code;if(!code)code=pthread_attr_setstacksize(&attr,STACK_BYTES);
    pthread_t thread;int created=0,joined=0;if(!code){code=pthread_create(&thread,&attr,worker,NULL);created=!code;}if(attr_init)pthread_attr_destroy(&attr);
    ps4java_gpu_trace("worker-created",0,code);
    if(created){uint64_t deadline=sceKernelGetProcessTime()+UINT64_C(120000000);while(!atomic_load_explicit(&worker_done,memory_order_acquire)&&sceKernelGetProcessTime()<deadline)sceKernelUsleep(10000);
        if(atomic_load_explicit(&worker_done,memory_order_acquire)){code=pthread_join(thread,NULL);joined=!code;if(!code)code=worker_code;}else code=ETIMEDOUT;}
    else worker_code=code;
    ps4java_gpu_trace(joined?"worker-joined":"worker-not-joined",joined?result.stage:0,code);
    snprintf(path,sizeof(path),"%s-summary.json",prefix);FILE* out=fopen(path,"wb");
    if(out){identity(out,run,0);fprintf(out,",\"status\":\"native_egl_worker_returned\",\"code\":%d,\"workerCreated\":%s,\"workerJoined\":%s,\"requestedStackBytes\":%d",code,created?"true":"false",joined?"true":"false",STACK_BYTES);
        if(joined){fprintf(out,",\"stackQueryCode\":%d,\"stackBytes\":%llu,\"stage\":%d,\"eglError\":%d,\"glError\":%d,\"glMajor\":%d,\"glMinor\":%d,\"profileMask\":%d,\"nativeVkVendorId\":%u,\"nativeVkDeviceId\":%u,\"nativeVkReadbackVerified\":%s",stack_code,(unsigned long long)stack_bytes,result.stage,result.egl_error,result.gl_error,result.gl_major,result.gl_minor,result.profile_mask,native_result.vendor_id,native_result.device_id,native_result.readback_verified?"true":"false");
            fprintf(out,",\"nativeVkNativeBuild\":%s,\"nativeVkDeviceSelected\":%s,\"nativeVkSoftwareRejected\":%s,\"nativeVkCleanupComplete\":%s",native_result.native_build?"true":"false",native_result.device_selected?"true":"false",native_result.software_rejected?"true":"false",native_result.cleanup_complete?"true":"false");
            fprintf(out,",\"contextCreated\":%s,\"nativeRenderer\":%s,\"shadersLinked\":%s,\"framebufferComplete\":%s,\"textureReadback\":%s,\"depthReadback\":%s,\"readbackGuards\":%s,\"cleanupComplete\":%s",result.context_created?"true":"false",result.native_renderer?"true":"false",result.shaders_linked?"true":"false",result.framebuffer_complete?"true":"false",result.texture_readback?"true":"false",result.depth_readback?"true":"false",result.readback_guards?"true":"false",result.cleanup_complete?"true":"false");
            const char* names[]={"vendor","renderer","version","glsl","diagnostic"};const char* texts[]={result.vendor,result.renderer,result.version,result.glsl,result.diagnostic};for(unsigned i=0;i<5;++i){fprintf(out,",\"%s\":",names[i]);quoted(out,texts[i]);}
            fputs(",\"pixels\":[",out);for(unsigned scene=0;scene<2;++scene){if(scene)fputc(',',out);fputc('[',out);for(unsigned i=0;i<4;++i){if(i)fputc(',',out);fprintf(out,"[%u,%u,%u,%u]",result.pixels[scene][i][0],result.pixels[scene][i][1],result.pixels[scene][i][2],result.pixels[scene][i][3]);}fputc(']',out);}fputc(']',out);}
        if(joined){ps4java_gpu_java_json(out);ps4java_gpu_window_json(out,&window_result);}fprintf(out,",\"videoOutPresented\":%s,\"javaIntegrated\":%s,\"nativePlay\":false}\n",joined&&ps4java_gpu_window_verified(&window_result)?"true":"false",joined&&ps4java_gpu_java_verified()?"true":"false");fflush(out);fsync(fileno(out));fclose(out);}
    finish(joined?result.stage:0,code);
}
