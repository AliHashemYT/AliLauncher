#pragma once
#include "hid_hooks.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {int keyboard_handle,mouse_handle;} Ps4JavaHidSource;
int ps4java_glfw_read_orbis_keyboard(void*,Ps4JavaKeyboardSample*);
int ps4java_glfw_read_orbis_mouse(void*,Ps4JavaMouseBatch*);
int ps4java_glfw_orbis_key_char(void*,uint16_t,uint32_t,uint32_t,uint32_t*);
#ifdef __cplusplus
}
#endif
