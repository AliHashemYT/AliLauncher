/* Event adapter boundary. The diagnostic supplies events; physical Pad polling
 * remains separate. All callbacks run through GLFW's real native dispatcher. */
#include "internal.h"
#include <jni.h>
#include <stdint.h>
#include <math.h>
JNIEXPORT jboolean JNICALL Java_org_lwjgl_glfw_OrbisGlfwLibrary_dispatchCursorEvent(JNIEnv* env,jclass type,jlong handle,jdouble x,jdouble y) {
    (void)env;(void)type;
    if(!_glfw.initialized || !handle || !isfinite(x) || !isfinite(y))return JNI_FALSE;
    _GLFWwindow* window=_glfw.windowListHead;
    for(;window;window=window->next)if((uintptr_t)window==(uintptr_t)handle)break;
    if(!window)return JNI_FALSE;
    _glfw.platform.setCursorPos(window,x,y);
    _glfwInputCursorPos(window,x,y);
    return JNI_TRUE;
}
