/* Explicit PC-only kernel source. Real Mesa pixels and production consumer /
 * drain are exercised; no samples here establish hardware presentation. */
#include "java_frame_session.h"
#include "orbis_pad_source.h"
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
static uint32_t storage[2][CAPACITY+2],history[8][4];
static Ps4JavaVideoConsumer video;
static uint64_t clock_us,start_us;
static int mode,submits,errors,submitted_buffer,opens,closes;
static int64_t submitted_id;
static uint32_t pending_first;
uint64_t sceKernelGetProcessTime(void){return clock_us;}
int32_t sceKernelUsleep(uint32_t us){clock_us+=us;return 0;}
int32_t sceVideoOutSubmitFlip(int32_t handle,int32_t index,uint32_t type,int64_t id){
    clock_us+=1000;
    if(handle!=7 || index<0 || index>1 || type!=ORBIS_VIDEO_OUT_FLIP_VSYNC || id<1){++errors;return -EINVAL;}
    if(submits<8){uint32_t* b=video.buffers[index];history[submits][0]=b[0];history[submits][1]=b[WIDTH-1];
        history[submits][2]=b[(HEIGHT-1)*PITCH];history[submits][3]=b[(HEIGHT-1)*PITCH+WIDTH-1];}
    ++submits;if(mode==2)return -EIO;
    submitted_buffer=index;submitted_id=id;pending_first=video.buffers[index][0];return 0;
}
int32_t sceVideoOutGetFlipStatus(int32_t handle,OrbisVideoOutFlipStatus* status){
    ++clock_us;if(handle!=7){++errors;return -EINVAL;}
    if(submitted_id && video.buffers[submitted_buffer][0]!=pending_first)++errors;
    memset(status,0,sizeof(*status));if(mode!=1 && mode!=4)status->flipArg=submitted_id;return 0;
}
int ps4java_glfw_read_orbis_pad(void* unused,Ps4JavaPadSample* out){(void)unused;memset(out,0,sizeof(*out));return 0;}
uint64_t ps4java_glfw_orbis_now(void* unused){(void)unused;return clock_us;}
static int open_source(void* unused){(void)unused;++opens;return mode==3?EIO:0;}
static int close_source(void* unused){
    (void)unused;++closes;if(mode==1)mode=0; /* explicitly supplied pending flip now acknowledged */
    return ps4java_java_frame_drain_orbis(&video);
}
static int64_t source_metric(void* unused,int item){
    (void)unused;switch(item){case 100:return video.completed_frames;case 101:return video.pending_flip_id;
        case 102:return video.next_flip_id;case 103:return video.current_buffer;case 104:return video.width;
        case 105:return video.height;case 106:return video.pitch;case 107:return clock_us-start_us;default:return -EINVAL;}
}
static int canaries(void){
    for(int i=0;i<2;++i){if(storage[i][0]!=SENTINEL || storage[i][CAPACITY+1]!=SENTINEL)return 0;
        for(int y=0;y<HEIGHT;++y)for(int x=WIDTH;x<PITCH;++x)if(video.buffers[i][y*PITCH+x]!=SENTINEL)return 0;
    }return 1;
}
JNIEXPORT jint JNICALL Java_JavaFrameSessionReference_prepare(JNIEnv* env,jclass cls,jint value){
    (void)env;(void)cls;if(value<0 || value>4)return EINVAL;
    Ps4JavaJavaFrameSource source={NULL,open_source,close_source,source_metric,
        {&video,ps4java_glfw_read_orbis_pad,ps4java_glfw_orbis_now,ps4java_glfw_present_orbis},0};
    int code=ps4java_java_frame_configure(&source);if(code)return code;
    clock_us=start_us=1000;mode=value;submits=errors=opens=closes=0;submitted_id=0;
    memset(history,0,sizeof(history));
    for(int i=0;i<2;++i)for(int j=0;j<CAPACITY+2;++j)storage[i][j]=SENTINEL;
    video=(Ps4JavaVideoConsumer){7,WIDTH,HEIGHT,PITCH,0,{storage[0]+1,storage[1]+1},CAPACITY,1,0,0};return 0;
}
JNIEXPORT jlong JNICALL Java_JavaFrameSessionReference_metric(JNIEnv* env,jclass cls,jint item){
    (void)env;(void)cls;
    switch(item){case 0:return opens;case 1:return closes;case 2:return canaries();case 3:return errors;case 4:return submits;
        default:return item>=10 && item<42?history[(item-10)/4][(item-10)%4]:-EINVAL;}
}
JNIEXPORT void JNICALL Java_JavaFrameSessionReference_mode(JNIEnv* env,jclass cls,jint value){(void)env;(void)cls;mode=value;}
JNIEXPORT jint JNICALL Java_JavaFrameSessionReference_validate(JNIEnv* env,jclass cls){
    (void)env;(void)cls;int count=0;Ps4JavaVideoConsumer bad=video;
    if(ps4java_java_frame_drain_orbis(NULL)==EINVAL)++count;
    bad.video_handle=-1;if(ps4java_java_frame_drain_orbis(&bad)==EINVAL)++count;bad=video;
    bad.width=0;if(ps4java_java_frame_drain_orbis(&bad)==EINVAL)++count;bad=video;
    bad.height=1081;if(ps4java_java_frame_drain_orbis(&bad)==EINVAL)++count;bad=video;
    bad.pitch=WIDTH-1;if(ps4java_java_frame_drain_orbis(&bad)==EINVAL)++count;bad=video;
    bad.buffers[1]=bad.buffers[0];if(ps4java_java_frame_drain_orbis(&bad)==EINVAL)++count;bad=video;
    bad.current_buffer=2;if(ps4java_java_frame_drain_orbis(&bad)==EINVAL)++count;bad=video;
    bad.buffer_pixels=CAPACITY-1;if(ps4java_java_frame_drain_orbis(&bad)==EINVAL)++count;bad=video;
    bad.next_flip_id=INT64_MAX;if(ps4java_java_frame_drain_orbis(&bad)==EINVAL)++count;bad=video;
    bad.pending_flip_id=bad.next_flip_id;if(ps4java_java_frame_drain_orbis(&bad)==EINVAL)++count;
    return count;
}
