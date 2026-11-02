#pragma once
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {int public_code,kernel_handle,start_code,code;} Ps4JavaKeyboardLoader;
int ps4java_glfw_load_keyboard(Ps4JavaKeyboardLoader*,void (*)(const char*));
#ifdef __cplusplus
}
#endif
