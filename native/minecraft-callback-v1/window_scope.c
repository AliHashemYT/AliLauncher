/* Scope the native probe's C callback; never expose it as an LWJGL closure. */
#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include <errno.h>
#include <stdio.h>
#include "window.h"
extern int __real_ps4java_gpu_window_probe(Ps4JavaGpuWindowReport*);
extern void ps4java_gpu_trace(const char*,int,int);
static int calls,restored,mismatch;
int __wrap_ps4java_gpu_window_probe(Ps4JavaGpuWindowReport* report) {
    /* GLFW has no callback getter. Swap twice to observe and retain ownership.
     * This wrapper runs on the same native probe thread before Java starts. */
    GLFWerrorfun previous=glfwSetErrorCallback(NULL);
    glfwSetErrorCallback(previous);
    ++calls;
    int result=__real_ps4java_gpu_window_probe(report);
    int saved=errno;
    glfwSetErrorCallback(previous);
    GLFWerrorfun observed=glfwSetErrorCallback(previous);
    if(observed==previous)++restored;
    else {++mismatch;if(!result)result=EPROTO;}
    ps4java_gpu_trace("native-window-error-callback-restored",0,observed==previous?0:EPROTO);
    errno=saved;
    return result;
}
void ps4java_gpu_callback_scope_json(FILE* out) {
    fprintf(out,",\"nativeCallbackScope\":{\"calls\":%d,\"restored\":%d,\"mismatches\":%d}",calls,restored,mismatch);
}
