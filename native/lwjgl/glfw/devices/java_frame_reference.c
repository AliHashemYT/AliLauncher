/* PC-only VideoOut driver. Executes the production consumer via Java swaps.
 * No firmware calls or hardware evidence are supplied by this driver. */
#include "device_hooks.h"
#include "orbis_video_consumer.h"
#include "clock_reference_api.h"
#include <orbis/VideoOut.h>
#include <jni.h>
#include <errno.h>
#include <string.h>
#define WIDTH 1280
#define HEIGHT 720
#define PITCH 1288
#define CAPACITY (PITCH*HEIGHT)
#define SENTINEL 0x1256abcdU
static uint32_t storage[2][CAPACITY+2];
static Ps4JavaVideoConsumer video;
static uint64_t clock_us;
static int mode,submits,driver_errors,submitted_buffer;
static int64_t submitted_id;
static uint32_t pending_first;
uint64_t sceKernelGetProcessTime(void){return clock_us;}
int32_t sceKernelUsleep(uint32_t us){clock_us+=us;return 0;}
int32_t sceVideoOutSubmitFlip(int32_t handle,int32_t index,uint32_t type,int64_t id){
    if(handle!=7 || index<0 || index>1 || type!=ORBIS_VIDEO_OUT_FLIP_VSYNC || id<1){++driver_errors;return EINVAL;}
    ++submits;if(mode==2)return -EIO;
    submitted_buffer=index;submitted_id=id;pending_first=video.buffers[index][0];return 0;
}
int32_t sceVideoOutGetFlipStatus(int32_t handle,OrbisVideoOutFlipStatus* status){
    if(handle!=7){++driver_errors;return EINVAL;}
    if(submitted_id && video.buffers[submitted_buffer][0]!=pending_first)++driver_errors;
    memset(status,0,sizeof(*status));if(mode!=1)status->flipArg=submitted_id;return 0;
}
static int pad(void* unused,Ps4JavaPadSample* out){(void)unused;memset(out,0,sizeof(*out));return 0;}
static uint64_t now(void* unused){(void)unused;return clock_us;}
static int canaries(void){
    for(int i=0;i<2;++i){
        if(storage[i][0]!=SENTINEL || storage[i][CAPACITY+1]!=SENTINEL)return 0;
        for(int y=0;y<HEIGHT;++y)for(int x=WIDTH;x<PITCH;++x)
            if(video.buffers[i][y*PITCH+x]!=SENTINEL)return 0;
    }return 1;
}
JNIEXPORT jint JNICALL Java_JavaFrameReference_install(JNIEnv* env,jclass cls){
    (void)env;(void)cls;clock_us=1000;mode=submits=driver_errors=0;submitted_id=0;
    for(int i=0;i<2;++i)for(int j=0;j<CAPACITY+2;++j)storage[i][j]=SENTINEL;
    video=(Ps4JavaVideoConsumer){7,WIDTH,HEIGHT,PITCH,0,{storage[0]+1,storage[1]+1},CAPACITY,1,0,0};
    Ps4JavaGlfwDeviceHooks hooks={&video,pad,now,ps4java_glfw_present_orbis};
    return ps4java_glfw_install_devices(&hooks);
}
JNIEXPORT void JNICALL Java_JavaFrameReference_mode(JNIEnv* env,jclass cls,jint value){(void)env;(void)cls;mode=value;}
JNIEXPORT jlong JNICALL Java_JavaFrameReference_metric(JNIEnv* env,jclass cls,jint item){
    (void)env;(void)cls;Ps4JavaGlfwDeviceStats stats=ps4java_glfw_device_stats();
    switch(item){
        case 0:return stats.presented_frames;case 1:return stats.presentation_errors;
        case 2:return stats.last_present_code;case 3:return video.completed_frames;
        case 4:return submits;case 5:return video.pending_flip_id;case 6:return canaries();
        case 7:return driver_errors;case 8:return video.next_flip_id;
        case 10:return video.buffers[submitted_buffer][0];
        case 11:return video.buffers[submitted_buffer][WIDTH-1];
        case 12:return video.buffers[submitted_buffer][(HEIGHT-1)*PITCH];
        case 13:return video.buffers[submitted_buffer][(HEIGHT-1)*PITCH+WIDTH-1];
        default:return -EINVAL;
    }
}
