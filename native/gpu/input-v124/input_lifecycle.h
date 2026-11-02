#pragma once
#include "java_input_session.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    int configured, attempted, active, pending_close, quarantined;
    int open_code, install_code, close_code;
    unsigned starts, stops;
    Ps4JavaHidStats hid;
    Ps4JavaGlfwDeviceStats pad;
} Ps4JavaGpuInputStats;
/* Configuration precedes GLFW initialization. Sources outlive every window. */
int ps4java_gpu_input_configure(const Ps4JavaJavaInputSource*);
int ps4java_gpu_input_start(void);
int ps4java_gpu_input_stop(void);
Ps4JavaGpuInputStats ps4java_gpu_input_stats(void);
#ifdef __cplusplus
}
#endif
