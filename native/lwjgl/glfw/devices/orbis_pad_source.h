#pragma once
#include "device_hooks.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Borrowed native handle; caller opens/closes it, using the active local user. */
int ps4java_glfw_read_orbis_pad(void* handle_pointer,Ps4JavaPadSample* output);
uint64_t ps4java_glfw_orbis_now(void* unused);
#ifdef __cplusplus
}
#endif
