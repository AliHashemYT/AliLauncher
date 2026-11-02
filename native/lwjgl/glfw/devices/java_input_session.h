#pragma once
#include "device_hooks.h"
#include "hid_hooks.h"
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Configure before JVM worker creation. All subsequent lifecycle calls run on
 * the owning GLFW thread. Sources/borrowed handles outlive that session. */
typedef struct {
    void* context;
    int (*open)(void*);
    int (*close)(void*);
    int64_t (*metric)(void*,int);
    Ps4JavaGlfwDeviceHooks devices;
    Ps4JavaHidHooks hid;
    int hardware;
} Ps4JavaJavaInputSource;
int ps4java_java_input_configure(const Ps4JavaJavaInputSource*);
int ps4java_java_input_configure_orbis(int user,int borrowed_pad,void (*trace)(const char*));
int64_t ps4java_java_input_metric(int);
#ifdef __cplusplus
}
#endif
