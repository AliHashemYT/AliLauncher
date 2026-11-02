/* Native Zink correctness probe. A built executable is not a console result. */
#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct {
    int stage, egl_error, gl_error, gl_major, gl_minor, profile_mask;
    bool context_created, native_renderer, shaders_linked, framebuffer_complete;
    bool texture_readback, depth_readback, readback_guards, cleanup_complete;
    char vendor[256], renderer[512], version[256], glsl[256], diagnostic[512];
    uint8_t pixels[2][4][4];
} Ps4JavaEglReport;
int ps4java_egl_probe(Ps4JavaEglReport* report);
