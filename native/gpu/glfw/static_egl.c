/* Static public Mesa EGL routing for GLFW; no desktop or software loader. */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <EGL/eglmesaext.h>
#include <stdint.h>
#include <string.h>
typedef void (*Proc)(void);
static const unsigned char egl_module,gl_module;
static EGLDisplay EGLAPIENTRY orbis_display(EGLNativeDisplayType native){
    if(native!=EGL_DEFAULT_DISPLAY)return EGL_NO_DISPLAY;
    return eglGetPlatformDisplay(EGL_PLATFORM_ORBIS_MESA,NULL,NULL);
}
void* _glfwPlatformLoadModule(const char* name){
    if(!name)return NULL;
    if(!strcmp(name,"libEGL.so.1")||!strcmp(name,"libEGL.dll")||!strcmp(name,"EGL.dll"))return (void*)&egl_module;
    if(!strcmp(name,"libOpenGL.so.0")||!strcmp(name,"libGL.so.1"))return (void*)&gl_module;
    return NULL;
}
void _glfwPlatformFreeModule(void* handle){(void)handle;}
Proc _glfwPlatformGetModuleSymbol(void* handle,const char* name){
    if(!name || strnlen(name,256)==256)return NULL;
    if(handle==&gl_module){
        if(name[0]!='g'||name[1]!='l')return NULL;
        for(const char* p=name+2;*p;++p)if(!((*p>='a'&&*p<='z')||(*p>='A'&&*p<='Z')||(*p>='0'&&*p<='9')||*p=='_'))return NULL;
        return (Proc)eglGetProcAddress(name);
    }
    if(handle!=&egl_module)return NULL;
    if(!strcmp(name,"eglGetDisplay"))return (Proc)orbis_display;
#define BIND(n) if(!strcmp(name,#n))return (Proc)n
    BIND(eglGetConfigAttrib);BIND(eglGetConfigs);BIND(eglGetError);BIND(eglInitialize);
    BIND(eglTerminate);BIND(eglBindAPI);BIND(eglCreateContext);BIND(eglDestroySurface);
    BIND(eglDestroyContext);BIND(eglCreateWindowSurface);BIND(eglMakeCurrent);
    BIND(eglSwapBuffers);BIND(eglSwapInterval);BIND(eglQueryString);BIND(eglGetProcAddress);
#undef BIND
    return NULL;
}
