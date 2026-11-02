/* Bounded static OSMesa module for the Orbis port. No arbitrary module loading. */
#include "module_loader.h"
#include <GL/osmesa.h>
#include <stdint.h>
#include <string.h>
static const unsigned char osmesa_token;
void* ps4java_glfw_load_module(const char* name) {
    if(name && (!strcmp(name,"libOSMesa.so.8") || !strcmp(name,"libOSMesa.so.6") ||
       !strcmp(name,"libOSMesa.dll") || !strcmp(name,"OSMesa.dll")))return (void*)&osmesa_token;
    return NULL;
}
void ps4java_glfw_close_module(void* handle) { (void)handle; }
void* ps4java_glfw_module_symbol(void* handle,const char* name) {
    if(handle!=&osmesa_token || !name)return NULL;
#define BIND(fn) if(!strcmp(name,#fn))return (void*)(uintptr_t)&fn
    BIND(OSMesaCreateContextExt); BIND(OSMesaCreateContextAttribs); BIND(OSMesaDestroyContext);
    BIND(OSMesaMakeCurrent); BIND(OSMesaGetColorBuffer); BIND(OSMesaGetDepthBuffer); BIND(OSMesaGetProcAddress);
#undef BIND
    return NULL;
}
