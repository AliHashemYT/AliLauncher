#pragma once
#include <stdio.h>
#include "video_trace.h"
typedef struct {
    int attempted,code,stage,width,height,egl_error,gl_error;
    int context_created,surface_created,native_renderer,shaders_linked;
    int frames_drawn,frames_presented,guards,cleanup_complete;
    unsigned char pixels[4][4][4];
    char renderer[512],diagnostic[512];
    Ps4JavaGpuVideoStats video;
} Ps4JavaGpuWindowReport;
int ps4java_gpu_window_probe(Ps4JavaGpuWindowReport*);
int ps4java_gpu_window_verified(const Ps4JavaGpuWindowReport*);
void ps4java_gpu_window_json(FILE*,const Ps4JavaGpuWindowReport*);
