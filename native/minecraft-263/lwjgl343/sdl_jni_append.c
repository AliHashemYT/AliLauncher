/* Appended to a private copy of the verified native render-pass probe.
 * Java owns SDL initialization/window destruction; this helper owns Vulkan
 * rendering resources only. No second JVM or second SDL window is created. */
#include <jni.h>
extern uint64_t ali25_parent_run_id(void);
extern void ali25_fault_stage(unsigned);
static atomic_int lwjgl_max_phase;
unsigned ali263_lwjgl_max_phase(void){return (unsigned)atomic_load(&lwjgl_max_phase);}
JNIEXPORT jboolean JNICALL Java_Native25Lwjgl_graphicsCleanupSafe(JNIEnv *e,jclass c){
    (void)e;(void)c;return result.cleanup?JNI_TRUE:JNI_FALSE;
}
JNIEXPORT void JNICALL Java_Native25Lwjgl_phase(JNIEnv *e,jclass c,jint phase){
    (void)e;(void)c;atomic_store(&lwjgl_max_phase,phase);ali25_fault_stage((unsigned)phase);ps4java_gpu_trace("java25-lwjgl-phase",phase,0);
}
JNIEXPORT jint JNICALL Java_Native25Lwjgl_prepare(JNIEnv *e,jclass c){
    (void)e;(void)c;start=sceKernelGetProcessTime();run=sceKernelGetProcessTimeCounter();
    snprintf(prefix,sizeof(prefix),"/data/ps4java/port263/sdl-%llu",(unsigned long long)run);char path[280];
    snprintf(path,sizeof(path),"%s-trace.jsonl",prefix);trace=fopen(path,"wb");
    snprintf(path,sizeof(path),"%s-driver.log",prefix);driver=fopen(path,"wb");if(!trace||!driver)return EIO;
    fprintf(trace,"{\"buildId\":\"%s\",\"runId\":\"%llu\",\"parentRunId\":\"%llu\",\"appVersion\":\"0.12\",\"embeddedJava25\":true}\n",ALI_SDL_BUILD_ID,(unsigned long long)run,(unsigned long long)ali25_parent_run_id());fflush(trace);
    ps4java_gpu_video_reset();SDL_SetMainReady();SDL_SetLogOutputFunction(sdl_log,NULL);
    const char *names[]={"ORBIS_EGL_MODE","ORBIS_WSI_NO_DEFER","ORBIS_DRM_TRACE","ORBIS_TRACE_SUBMITS","MESA_LOG"};
    const char *values[]={"1280x720","1","0","0","null"};
    for(unsigned n=0;n<5;n++){int code=AliSDL_SetProcessEnvironment(names[n],values[n]);ps4java_gpu_trace("embedded-environment",n,code);if(code)return code;}
    int code=ps4java_gpu_submission_resolve();ps4java_gpu_trace("embedded-GNM-entrypoints",0,code);return code;
}
JNIEXPORT jint JNICALL Java_Native25Lwjgl_present(JNIEnv *e,jclass c,jlong borrowed_window){
    (void)e;(void)c;result.code=ali263_present_window((SDL_Window*)(uintptr_t)borrowed_window);
    result.elapsed=sceKernelGetProcessTime()-start;ps4java_gpu_video_stats(&result.video);
    /* SDL window ownership remains with Java; native swapchain/VideoOut must
     * already be closed here. Do not claim complete application cleanup yet. */
    char path[280];snprintf(path,sizeof(path),"%s-summary.json",prefix);FILE *f=fopen(path,"wb");if(!f)return EIO;
    const Ps4JavaGpuVideoStats *v=&result.video;
    fprintf(f,"{\"schema\":1,\"appVersion\":\"0.12\",\"buildId\":\"%s\",\"runId\":\"%llu\",\"parentRunId\":\"%llu\",\"code\":%d,\"stage\":%d,\"width\":%d,\"height\":%d,\"vendor\":%d,\"presented\":%d,\"nativeGraphicsCleanup\":%d,\"elapsedUs\":%llu,\"video\":{\"opened\":%d,\"closed\":%d,\"submitted\":%d,\"acknowledged\":%d,\"pending\":%d,\"errors\":%d,\"width\":%d,\"height\":%d,\"pitch\":%d,\"buffers\":%d,\"registered\":%d,\"registrationFailures\":%d,\"lastCode\":%d,\"lastSubmitted\":%lld,\"lastAcknowledged\":%lld},\"java25Executed\":true,\"minecraftExecuted\":false,\"drawOwner\":\"native-helper-on-LWJGL-created-window\"}\n",
        ALI_SDL_BUILD_ID,(unsigned long long)run,(unsigned long long)ali25_parent_run_id(),result.code,result.stage,result.width,result.height,result.device_vendor,result.presented,result.cleanup,
        (unsigned long long)result.elapsed,v->opened,v->closed,v->submitted,v->acknowledged,v->last_pending,v->errors,
        v->width,v->height,v->pitch,v->buffers,v->registered,v->registration_failures,v->last_code,(long long)v->last_submitted,(long long)v->last_acknowledged);
    fflush(f);fsync(fileno(f));fclose(f);return result.code;
}
