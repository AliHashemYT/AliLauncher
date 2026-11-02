/* Borrowed VideoOut buffers: close drains acknowledgment before handoff. */
#include "java_frame_session.h"
#include "orbis_pad_source.h"
#include <orbis/VideoOut.h>
#ifdef PS4JAVA_GLFW_PLATFORM_REFERENCE
#include "clock_reference_api.h"
#else
#include <orbis/libkernel.h>
#endif
#include <errno.h>
#include <stdint.h>
#include <string.h>
static struct {Ps4JavaVideoConsumer* video;int pad;uint64_t started,elapsed;void (*trace)(const char*);} driver;
static void mark(const char* text){if(driver.trace)driver.trace(text);}
static int valid(const Ps4JavaVideoConsumer* v){
    if(!v || v->video_handle<0 || v->width<1 || v->height<1 || v->width>1920 || v->height>1080 ||
       v->pitch<v->width || v->pitch>8192 || !v->buffers[0] || !v->buffers[1] || v->buffers[0]==v->buffers[1] ||
       v->current_buffer<0 || v->current_buffer>1 || v->buffer_pixels<(size_t)v->pitch*(size_t)v->height ||
       v->next_flip_id<1 || v->next_flip_id==INT64_MAX || v->pending_flip_id<0 ||
       (v->pending_flip_id && v->pending_flip_id>=v->next_flip_id))return EINVAL;
    return 0;
}
int ps4java_java_frame_drain_orbis(Ps4JavaVideoConsumer* v){
    int invalid=valid(v);if(invalid)return invalid;if(!v->pending_flip_id)return 0;
    uint64_t start=sceKernelGetProcessTime();
    for(int attempt=0;attempt<2000;++attempt){
        OrbisVideoOutFlipStatus status={0};int code=sceVideoOutGetFlipStatus(v->video_handle,&status);
        if(code<0)return code;
        if(status.flipArg==v->pending_flip_id){v->pending_flip_id=0;v->current_buffer=1-v->current_buffer;++v->completed_frames;return 0;}
        uint64_t now=sceKernelGetProcessTime();if(now<start)return EIO;if(now-start>=2000000)return ETIMEDOUT;
        code=sceKernelUsleep(1000);if(code<0)return code;
    }return ETIMEDOUT;
}
static int open_source(void* unused){
    (void)unused;mark("Java frame native consumer open");int code=valid(driver.video);if(code)return code;
    if(driver.video->pending_flip_id)return EBUSY;
    driver.started=sceKernelGetProcessTime();driver.elapsed=0;return 0;
}
static int close_source(void* unused){
    (void)unused;mark("Java frame native consumer close");int code=ps4java_java_frame_drain_orbis(driver.video);
    uint64_t now=sceKernelGetProcessTime();driver.elapsed=now>=driver.started?now-driver.started:0;
    if(!code)mark("Java frame native consumer closed");else mark("Java frame native consumer handoff blocked");return code;
}
static int pad(void* unused,Ps4JavaPadSample* out){(void)unused;return ps4java_glfw_read_orbis_pad(&driver.pad,out);}
static uint64_t now(void* unused){(void)unused;return ps4java_glfw_orbis_now(NULL);}
static int present(void* unused,const uint8_t* rgba,size_t bytes,int width,int height){
    (void)unused;return ps4java_glfw_present_orbis(driver.video,rgba,bytes,width,height);
}
static int64_t metric(void* unused,int item){
    (void)unused;Ps4JavaVideoConsumer* v=driver.video;if(!v)return -ENODEV;
    switch(item){case 100:return v->completed_frames;case 101:return v->pending_flip_id;case 102:return v->next_flip_id;
        case 103:return v->current_buffer;case 104:return v->width;case 105:return v->height;case 106:return v->pitch;
        case 107:{uint64_t t=sceKernelGetProcessTime();return driver.elapsed?driver.elapsed:t>=driver.started?t-driver.started:0;}
        default:return -EINVAL;}
}
int ps4java_java_frame_configure_orbis(Ps4JavaVideoConsumer* borrowed,int borrowed_pad,void (*trace)(const char*)){
    if(borrowed_pad<0 || valid(borrowed))return EINVAL;
    Ps4JavaJavaFrameSource source={NULL,open_source,close_source,metric,{NULL,pad,now,present},1};
    int code=ps4java_java_frame_configure(&source);if(code)return code;
    memset(&driver,0,sizeof(driver));driver.video=borrowed;driver.pad=borrowed_pad;driver.trace=trace;return 0;
}
