/* Transparent firmware forwarding; success is observed, never fabricated. */
#include "../gpu/window-v117/video_trace.h"
#include <orbis/VideoOut.h>
#ifdef PS4JAVA_GPU_VIDEO_REFERENCE
extern uint64_t sceKernelGetProcessTime(void);
extern int32_t sceKernelUsleep(uint32_t);
#else
#include <orbis/libkernel.h>
#endif
#include <string.h>
#include <errno.h>
#include <pthread.h>
extern void ps4java_memory_scanout(int,void*const*,int);
extern void ps4java_memory_scanout_close(int);
extern void ps4java_gpu_trace(const char*,int,int);
extern int32_t __real_sceVideoOutOpen(OrbisUserServiceUserId,int32_t,int32_t,const void*);
extern int32_t __real_sceVideoOutClose(int32_t);
extern int32_t __real_sceVideoOutRegisterBuffers(int32_t,int32_t,void* const*,int32_t,const OrbisVideoOutBufferAttribute*);
extern int32_t __real_sceVideoOutSubmitFlip(int32_t,int32_t,uint32_t,int64_t);
extern int32_t __real_sceVideoOutGetFlipStatus(int32_t,OrbisVideoOutFlipStatus*);
static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
static Ps4JavaGpuVideoStats stats={.handle=-1};
static void failure(int code){stats.last_code=code;++stats.errors;}
void ps4java_gpu_video_reset(void){pthread_mutex_lock(&lock);memset(&stats,0,sizeof(stats));stats.handle=-1;pthread_mutex_unlock(&lock);}
void ps4java_gpu_video_stats(Ps4JavaGpuVideoStats* out){pthread_mutex_lock(&lock);*out=stats;pthread_mutex_unlock(&lock);}
int32_t __wrap_sceVideoOutOpen(OrbisUserServiceUserId user,int32_t bus,int32_t index,const void* param){
    ps4java_gpu_trace("window-video-before-open",0,0);
    int32_t result=__real_sceVideoOutOpen(user,bus,index,param);
    ps4java_gpu_trace("window-video-open-returned",0,result);
    pthread_mutex_lock(&lock);++stats.open_calls;
    if(result>=0){++stats.opened;stats.handle=result;stats.last_submitted=0;stats.last_acknowledged=0;stats.last_pending=0;stats.width=stats.height=stats.pitch=stats.buffers=0;}else failure(result);
    pthread_mutex_unlock(&lock);ps4java_gpu_trace("window-video-open",0,result);return result;
}
int32_t __wrap_sceVideoOutRegisterBuffers(int32_t handle,int32_t start,void* const* addresses,int32_t count,const OrbisVideoOutBufferAttribute* attr){
    ps4java_gpu_trace("window-video-before-register",0,0);
    int32_t result=__real_sceVideoOutRegisterBuffers(handle,start,addresses,count,attr);
    pthread_mutex_lock(&lock);++stats.register_calls;
    if(!result && attr && handle==stats.handle){++stats.registered;stats.width=attr->width;stats.height=attr->height;stats.pitch=attr->pixelPitch;stats.buffers=count;stats.format=attr->format;stats.tiling=attr->tmode;}
    else if(result){++stats.registration_failures;stats.last_code=result;}
    pthread_mutex_unlock(&lock);if(!result&&addresses&&attr)ps4java_memory_scanout(handle,addresses,count);ps4java_gpu_trace("window-video-register",0,result);return result;
}
int32_t __wrap_sceVideoOutSubmitFlip(int32_t handle,int32_t index,uint32_t mode,int64_t arg){
    int32_t result=__real_sceVideoOutSubmitFlip(handle,index,mode,arg);
    pthread_mutex_lock(&lock);++stats.flip_calls;
    if(!result && handle==stats.handle && arg>stats.last_submitted){++stats.submitted;stats.last_submitted=arg;}
    else if(result)failure(result);else failure(EPROTO);
    pthread_mutex_unlock(&lock);ps4java_gpu_trace("window-video-submit",0,result);return result;
}
int32_t __wrap_sceVideoOutGetFlipStatus(int32_t handle,OrbisVideoOutFlipStatus* status){
    int32_t result=__real_sceVideoOutGetFlipStatus(handle,status);
    pthread_mutex_lock(&lock);
    if(!result && status && handle==stats.handle){stats.last_pending=status->numFlipPending;
        if(status->flipArg>stats.last_acknowledged && status->flipArg<=stats.last_submitted){++stats.acknowledged;stats.last_acknowledged=status->flipArg;}}
    else if(result)failure(result);
    pthread_mutex_unlock(&lock);return result;
}
int32_t __wrap_sceVideoOutClose(int32_t handle){
    int32_t result=__real_sceVideoOutClose(handle);
    pthread_mutex_lock(&lock);++stats.close_calls;
    if(!result){++stats.closed;if(handle==stats.handle)stats.handle=-1;}else failure(result);
    pthread_mutex_unlock(&lock);if(!result)ps4java_memory_scanout_close(handle);ps4java_gpu_trace("window-video-close",0,result);return result;
}
int ps4java_gpu_video_wait(unsigned expected){
    if(!expected || expected>0x7fffffffU)return EINVAL;
    uint64_t start=sceKernelGetProcessTime();
    for(unsigned attempt=0;attempt<2000;++attempt){
        /* EGL swap may return while Mesa's presentation thread is still
         * submitting. Await the actual observer result within the same budget;
         * no status query or acknowledgment is invented before that call. */
        Ps4JavaGpuVideoStats before;ps4java_gpu_video_stats(&before);
        if(before.errors || before.handle<0 || before.submitted>(int)expected)return EPROTO;
        if(before.submitted==(int)expected){
            if(before.last_submitted<=0)return EPROTO;
            const uint64_t guard=UINT64_C(0x9518264347295bce);
            struct {uint64_t a;OrbisVideoOutFlipStatus value;uint64_t b;} status={guard,{0},guard};
            int code=__wrap_sceVideoOutGetFlipStatus(before.handle,&status.value);
            if(status.a!=guard || status.b!=guard)return EFAULT;
            if(code)return code;
            if(status.value.flipArg==before.last_submitted && !status.value.numFlipPending){
                Ps4JavaGpuVideoStats after;ps4java_gpu_video_stats(&after);
                if(after.errors || after.submitted!=(int)expected || after.acknowledged!=(int)expected ||
                   after.last_submitted!=before.last_submitted || after.last_acknowledged!=before.last_submitted)return EPROTO;
                ps4java_gpu_trace("window-video-acknowledged",0,0);return 0;}
        }
        uint64_t now=sceKernelGetProcessTime();if(now<start)return EIO;if(now-start>=UINT64_C(2000000))return ETIMEDOUT;
        int code=sceKernelUsleep(1000);if(code)return code;
    }return ETIMEDOUT;
}
