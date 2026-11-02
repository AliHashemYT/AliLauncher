/* Project timer adapter; monotonic microseconds use the already-probed native API. */
#include "internal.h"
#include <orbis/libkernel.h>
void _glfwInitTimerPOSIX(void) {
    _glfw.timer.posix.monotonic=GLFW_TRUE;
    _glfw.timer.posix.frequency=1000000;
}
uint64_t _glfwPlatformGetTimerValue(void) { return sceKernelGetProcessTime(); }
uint64_t _glfwPlatformGetTimerFrequency(void) { return _glfw.timer.posix.frequency; }
