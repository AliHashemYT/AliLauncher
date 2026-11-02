/* Static public Mesa EGL routing for GLFW; no desktop or software loader. */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <EGL/eglmesaext.h>
#include <stdint.h>
#include <string.h>
typedef void (*Proc)(void);
static const unsigned char egl_module,gl_module;
extern void ps4java_gpu_glfw_cleanup_failure(const char*);
extern int ps4java_gpu_glfw_quarantined(void);
static EGLBoolean EGLAPIENTRY destroy_surface(EGLDisplay d,EGLSurface s){EGLBoolean ok=eglDestroySurface(d,s);if(!ok)ps4java_gpu_glfw_cleanup_failure("eglDestroySurface");return ok;}
static EGLBoolean EGLAPIENTRY destroy_context(EGLDisplay d,EGLContext c){EGLBoolean ok=eglDestroyContext(d,c);if(!ok)ps4java_gpu_glfw_cleanup_failure("eglDestroyContext");return ok;}
static EGLBoolean EGLAPIENTRY terminate(EGLDisplay d){if(ps4java_gpu_glfw_quarantined())return EGL_FALSE;EGLBoolean ok=eglTerminate(d);if(!ok)ps4java_gpu_glfw_cleanup_failure("eglTerminate");return ok;}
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
    if(!strcmp(name,"eglDestroySurface"))return (Proc)destroy_surface;
    if(!strcmp(name,"eglDestroyContext"))return (Proc)destroy_context;
    if(!strcmp(name,"eglTerminate"))return (Proc)terminate;
#define BIND(n) if(!strcmp(name,#n))return (Proc)n
    BIND(eglGetConfigAttrib);BIND(eglGetConfigs);BIND(eglGetError);BIND(eglInitialize);
    BIND(eglTerminate);BIND(eglBindAPI);BIND(eglCreateContext);BIND(eglDestroySurface);
    BIND(eglDestroyContext);BIND(eglCreateWindowSurface);BIND(eglMakeCurrent);
    BIND(eglSwapBuffers);BIND(eglSwapInterval);BIND(eglQueryString);BIND(eglGetProcAddress);
#undef BIND
    return NULL;
}
