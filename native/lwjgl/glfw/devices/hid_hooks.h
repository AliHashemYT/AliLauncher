#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    uint16_t usages[32];unsigned count;
    uint32_t modifiers,locks;
    int connected;uint64_t received_micros;
} Ps4JavaKeyboardSample;
typedef struct {int connected;uint32_t buttons;int dx,dy,wheel,tilt;} Ps4JavaMouseEvent;
typedef struct {Ps4JavaMouseEvent events[8];unsigned count;uint64_t received_micros;} Ps4JavaMouseBatch;
typedef struct {
    void* context;
    int (*read_keyboard)(void*,Ps4JavaKeyboardSample*);
    int (*read_mouse)(void*,Ps4JavaMouseBatch*);
    int (*key_to_unicode)(void*,uint16_t,uint32_t,uint32_t,uint32_t*);
    uint64_t (*now_micros)(void*);
} Ps4JavaHidHooks;
typedef struct {
    unsigned keyboard_reads,mouse_reads,key_events,character_events,mouse_events,scroll_events;
    unsigned keyboard_errors,mouse_errors,character_errors,stale_samples;
    unsigned movement_mask,mouse_press_mask;
    int last_keyboard_code,last_mouse_code,last_character_code;
} Ps4JavaHidStats;
/* Install after gamepad hooks, after glfwInit, on the GLFW owner thread. */
int ps4java_glfw_install_hid(const Ps4JavaHidHooks*);
Ps4JavaHidStats ps4java_glfw_hid_stats(void);
int ps4java_glfw_hid_key(uint16_t usage);
#ifdef __cplusplus
}
#endif
