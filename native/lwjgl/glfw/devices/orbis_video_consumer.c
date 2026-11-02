#include "orbis_video_consumer.h"
#include <orbis/VideoOut.h>
#ifdef PS4JAVA_GLFW_PLATFORM_REFERENCE
#include "clock_reference_api.h"
#else
#include <orbis/libkernel.h>
#endif
#include <errno.h>
#include <stdint.h>
static int wait_for_flip(Ps4JavaVideoConsumer* video) {
    uint64_t start=sceKernelGetProcessTime();
    for(int attempt=0;attempt<2000;++attempt) {
        OrbisVideoOutFlipStatus status={0};
        int code=sceVideoOutGetFlipStatus(video->video_handle,&status);
        if(code<0)return code;
        if(status.flipArg==video->pending_flip_id){
            video->pending_flip_id=0;video->current_buffer=1-video->current_buffer;
            ++video->completed_frames;return 0;
        }
        uint64_t now=sceKernelGetProcessTime();
        if(now<start)return EIO;
        if(now-start>=2000000)return ETIMEDOUT;
        code=sceKernelUsleep(1000);if(code<0)return code;
    }
    return ETIMEDOUT;
}
int ps4java_glfw_present_orbis(void* context,const uint8_t* pixels,size_t bytes,int width,int height) {
    Ps4JavaVideoConsumer* video=context;
    if(!video || video->video_handle<0 || !video->buffers[0] || !video->buffers[1] ||
       video->buffers[0]==video->buffers[1] || video->current_buffer<0 || video->current_buffer>1 ||
       video->next_flip_id<1 || video->next_flip_id==INT64_MAX || video->pending_flip_id<0)return EINVAL;
    /* A timed-out buffer may still be owned by VideoOut. Complete that flip
     * before copying again; never reuse its memory merely because a wait ended. */
    if(video->pending_flip_id){int code=wait_for_flip(video);if(code)return code;}
    int code=ps4java_glfw_blit_rgba(pixels,bytes,width,height,video->buffers[video->current_buffer],
                                 video->buffer_pixels,video->width,video->height,video->pitch);
    if(code)return code;
    int64_t id=video->next_flip_id++;
    code=sceVideoOutSubmitFlip(video->video_handle,video->current_buffer,ORBIS_VIDEO_OUT_FLIP_VSYNC,id);
    if(code<0)return code;
    video->pending_flip_id=id;return wait_for_flip(video);
}
