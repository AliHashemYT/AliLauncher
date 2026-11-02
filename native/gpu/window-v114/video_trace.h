#pragma once
#include <stdint.h>
typedef struct {
    int handle,open_calls,opened,close_calls,closed,register_calls,registered,registration_failures;
    int flip_calls,submitted,acknowledged,errors,last_code,last_pending;
    int width,height,pitch,buffers,format,tiling;
    int64_t last_submitted,last_acknowledged;
} Ps4JavaGpuVideoStats;
void ps4java_gpu_video_reset(void);
void ps4java_gpu_video_stats(Ps4JavaGpuVideoStats*);
int ps4java_gpu_video_wait(unsigned);
