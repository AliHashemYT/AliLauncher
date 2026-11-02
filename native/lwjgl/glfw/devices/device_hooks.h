#pragma once
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    uint32_t buttons;
    uint8_t sticks[4], triggers[2], connected;
    uint64_t received_micros;
} Ps4JavaPadSample;
typedef struct {
    void* context;
    int (*read_pad)(void*, Ps4JavaPadSample*);
    uint64_t (*now_micros)(void*);
    /* Synchronous consumer; RGBA storage belongs to OSMesa and cannot be kept. */
    int (*present_rgba)(void*, const uint8_t*, size_t, int, int);
} Ps4JavaGlfwDeviceHooks;
typedef struct {
    unsigned pad_reads, pad_errors, stale_samples, connections, disconnections;
    unsigned presented_frames, presentation_errors;
    int last_pad_code, last_present_code;
} Ps4JavaGlfwDeviceStats;
/* Call on GLFW's owning thread after glfwInit, before window creation. The
 * context and callbacks must remain live until glfwTerminate. Single owner. */
int ps4java_glfw_install_devices(const Ps4JavaGlfwDeviceHooks*);
Ps4JavaGlfwDeviceStats ps4java_glfw_device_stats(void);
/* Bottom-origin OSMesa RGBA to top-origin VideoOut BGRA, nearest-neighbor.
 * All lengths and row pitches are validated before writing any pixel. */
int ps4java_glfw_blit_rgba(const uint8_t*,size_t,int,int,uint32_t*,size_t,int,int,int);
#ifdef __cplusplus
}
#endif
