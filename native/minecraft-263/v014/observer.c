/* AliLauncher — created and maintained by AliHashemYT.
 * Observation and Orbis service preparation only. No Vulkan rendering helper.
 * The frozen 0.12 logger prefix supplies headers, trace and driver sinks.
 */
#include <jni.h>
extern uint64_t ali25_parent_run_id(void);
extern void ali25_fault_stage(unsigned);
static atomic_int lwjgl_max_phase;
static int java_cleanup;
unsigned ali263_lwjgl_max_phase(void){return (unsigned)atomic_load(&lwjgl_max_phase);}
JNIEXPORT void JNICALL Java_Native25Lwjgl_marker(JNIEnv* e,jclass c,jstring stage,jint value,jint code){
    (void)c;
    if(!stage||(*e)->GetStringUTFLength(e,stage)>80)return;
    const char* text=(*e)->GetStringUTFChars(e,stage,NULL);if(!text)return;
    char safe[81];size_t n=strlen(text);int valid=n>0&&n<sizeof(safe);
    for(size_t i=0;valid&&i<n;i++){unsigned char ch=(unsigned char)text[i];if(!((ch>='a'&&ch<='z')||(ch>='A'&&ch<='Z')||(ch>='0'&&ch<='9')||ch=='-'||ch=='_'))valid=0;}
    if(valid)memcpy(safe,text,n+1);(*e)->ReleaseStringUTFChars(e,stage,text);
    if(valid)ps4java_gpu_trace(safe,value,code);
}
static void SDLCALL sdl_log(void* userdata,int category,SDL_LogPriority priority,const char* message){
    (void)userdata;pthread_mutex_lock(&log_lock);
    if(driver&&ftell(driver)<1024*1024){fprintf(driver,"SDL category=%d priority=%d %.1800s\n",category,(int)priority,message?message:"");fflush(driver);}
    pthread_mutex_unlock(&log_lock);
}
JNIEXPORT void JNICALL Java_Native25Lwjgl_phase(JNIEnv* e,jclass c,jint phase){
    (void)e;(void)c;atomic_store(&lwjgl_max_phase,phase);ali25_fault_stage((unsigned)phase);
    ps4java_gpu_trace("java25-lwjgl-phase",phase,0);
    if(phase==304)ps4java_gpu_trace("LWJGL-owned-SDL-window",phase,0);
    if(phase==306)ps4java_gpu_trace("Java-presentation-begin",phase,0);
}
JNIEXPORT jint JNICALL Java_Native25Lwjgl_prepare(JNIEnv* e,jclass c){
    (void)e;(void)c;start=sceKernelGetProcessTime();run=sceKernelGetProcessTimeCounter();
    snprintf(prefix,sizeof(prefix),"/data/ps4java/port263/sdl-%llu",(unsigned long long)run);char path[280];
    snprintf(path,sizeof(path),"%s-trace.jsonl",prefix);trace=fopen(path,"wb");
    snprintf(path,sizeof(path),"%s-driver.log",prefix);driver=fopen(path,"wb");if(!trace||!driver)return EIO;
    fprintf(trace,"{\"buildId\":\"%s\",\"runId\":\"%llu\",\"parentRunId\":\"%llu\",\"appVersion\":\"0.14\",\"embeddedJava25\":true}\n",ALI_SDL_BUILD_ID,(unsigned long long)run,(unsigned long long)ali25_parent_run_id());fflush(trace);
    ps4java_gpu_video_reset();SDL_SetMainReady();SDL_SetLogOutputFunction(sdl_log,NULL);
    const char* names[]={"ORBIS_EGL_MODE","ORBIS_WSI_NO_DEFER","ORBIS_DRM_TRACE","ORBIS_TRACE_SUBMITS","MESA_LOG"};
    const char* values[]={"1280x720","1","0","0","null"};
    for(unsigned n=0;n<5;n++){int code=AliSDL_SetProcessEnvironment(names[n],values[n]);ps4java_gpu_trace("embedded-environment",n,code);if(code)return code;}
    int code=ps4java_gpu_submission_resolve();ps4java_gpu_trace("embedded-GNM-entrypoints",0,code);return code;
}
JNIEXPORT jint JNICALL Java_Native25Lwjgl_waitFrames(JNIEnv* e,jclass c,jint count){
    (void)e;(void)c;if(count<=0)return EINVAL;return ps4java_gpu_video_wait((unsigned)count);
}
JNIEXPORT jboolean JNICALL Java_Native25Lwjgl_graphicsCleanupSafe(JNIEnv* e,jclass c){
    (void)e;(void)c;return java_cleanup?JNI_TRUE:JNI_FALSE;
}
JNIEXPORT jint JNICALL Java_Native25Lwjgl_finish(JNIEnv* e,jclass c,jint code,jint vendor,jint frames,jint draws,jlong elapsed,jboolean cleanup){
    (void)e;(void)c;Ps4JavaGpuVideoStats v;ps4java_gpu_video_stats(&v);java_cleanup=cleanup==JNI_TRUE;
    if(!code&&(!java_cleanup||frames<4||draws!=frames||vendor!=0x1002||elapsed<12000000||v.submitted!=frames||v.acknowledged!=frames||v.last_pending||v.errors||v.last_code||v.registration_failures||v.opened<1||v.opened!=v.closed))code=EPROTO;
    ps4java_gpu_trace("Java-presentation-end",frames,code);
    char path[280];snprintf(path,sizeof(path),"%s-summary.json",prefix);FILE* f=fopen(path,"wb");if(!f)return EIO;
    fprintf(f,"{\"schema\":2,\"appVersion\":\"0.14\",\"buildId\":\"%s\",\"runId\":\"%llu\",\"parentRunId\":\"%llu\",\"code\":%d,\"stage\":%d,\"width\":%d,\"height\":%d,\"vendor\":%d,\"presented\":%d,\"drawCalls\":%d,\"javaGraphicsCleanup\":%d,\"elapsedUs\":%lld,\"video\":{\"opened\":%d,\"closed\":%d,\"submitted\":%d,\"acknowledged\":%d,\"pending\":%d,\"errors\":%d,\"width\":%d,\"height\":%d,\"pitch\":%d,\"buffers\":%d,\"registered\":%d,\"registrationFailures\":%d,\"lastCode\":%d,\"lastSubmitted\":%lld,\"lastAcknowledged\":%lld},\"java25Executed\":true,\"minecraftExecuted\":false,\"drawOwner\":\"Java-LWJGL-Vulkan\",\"javaVulkanDrawLoop\":true,\"shaderPipeline\":%s}\n",
        ALI_SDL_BUILD_ID,(unsigned long long)run,(unsigned long long)ali25_parent_run_id(),code,code?4:5,v.width,v.height,vendor,frames,draws,java_cleanup,(long long)elapsed,
        v.opened,v.closed,v.submitted,v.acknowledged,v.last_pending,v.errors,v.width,v.height,v.pitch,v.buffers,v.registered,v.registration_failures,v.last_code,(long long)v.last_submitted,(long long)v.last_acknowledged,draws>0?"true":"false");
    fflush(f);fsync(fileno(f));fclose(f);return code;
}
