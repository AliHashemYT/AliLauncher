/* Orbis derivative: real native monotonic microseconds, not a desktop clock. */
#include "internal.h"
#include <orbis/libkernel.h>
void _glfwPlatformInitTimer(void) {
    _glfw.timer.posix.frequency=1000000;
}
uint64_t _glfwPlatformGetTimerValue(void) { return sceKernelGetProcessTime(); }
uint64_t _glfwPlatformGetTimerFrequency(void) { return _glfw.timer.posix.frequency; }
