/* Genuine linked OSMesa functions; unsupported modules stay unavailable. */
#include "internal.h"
#include "../module_loader.h"
void* _glfwPlatformLoadModule(const char* name) { return ps4java_glfw_load_module(name); }
void _glfwPlatformFreeModule(void* handle) { ps4java_glfw_close_module(handle); }
GLFWproc _glfwPlatformGetModuleSymbol(void* handle,const char* name) {
    return (GLFWproc)ps4java_glfw_module_symbol(handle,name);
}
