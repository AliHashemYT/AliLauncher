#pragma once
#include "device_hooks.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Borrowed, registered, linear BGRA VideoOut buffers. One owner must submit
 * flips; stop the diagnostic Display loop while these hooks are active. The
 * caller resumes it with current_buffer and next_flip_id after detachment. */
typedef struct {
    int video_handle, width, height, pitch, current_buffer;
    uint32_t* buffers[2];
    size_t buffer_pixels;
    int64_t next_flip_id, pending_flip_id;
    unsigned completed_frames;
} Ps4JavaVideoConsumer;
int ps4java_glfw_present_orbis(void*,const uint8_t*,size_t,int,int);
#ifdef __cplusplus
}
#endif
