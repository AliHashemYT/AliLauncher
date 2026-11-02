#pragma once
#include "device_hooks.h"
#include "orbis_video_consumer.h"
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Configure before starting the joined Java worker. One worker owns GLFW and
 * the borrowed consumer until close succeeds; failed pending flips retain
 * that ownership and prevent replacement. Hardware=0 identifies PC sources. */
typedef struct {
    void* context;
    int (*open)(void*);
    int (*close)(void*);
    int64_t (*metric)(void*,int);
    Ps4JavaGlfwDeviceHooks devices;
    int hardware;
} Ps4JavaJavaFrameSource;
int ps4java_java_frame_configure(const Ps4JavaJavaFrameSource*);
int ps4java_java_frame_configure_orbis(Ps4JavaVideoConsumer* borrowed,int borrowed_pad,void (*trace)(const char*));
/* Bounded native acknowledgment drain; never submits or rewrites a buffer. */
int ps4java_java_frame_drain_orbis(Ps4JavaVideoConsumer* borrowed);
int64_t ps4java_java_frame_metric(int);
#ifdef __cplusplus
}
#endif
