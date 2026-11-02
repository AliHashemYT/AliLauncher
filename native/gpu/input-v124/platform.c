/* One fixed-size native GPU window through genuine upstream GLFW/EGL. */
#include "internal.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include "input_lifecycle.h"
static _GLFWwindow* owner;
static int quarantined;
void ps4java_gpu_glfw_cleanup_failure(const char* operation){quarantined=1;_glfwInputError(GLFW_PLATFORM_ERROR,"Orbis GPU: %s failed; resources retained until process shutdown",operation);}
static GLFWbool (*base_create)(_GLFWwindow*,const _GLFWwndconfig*,const _GLFWctxconfig*,const _GLFWfbconfig*);
static void (*base_destroy)(_GLFWwindow*);
static void (*base_resize)(_GLFWwindow*,int,int);
extern GLFWbool __real__glfwConnectNull(int,_GLFWplatform*);
extern int __real_glfwInit(void);
extern void __real_glfwTerminate(void);

static EGLNativeWindowType native_window(_GLFWwindow* window){return window==owner?(EGLNativeWindowType)(uintptr_t)1:NULL;}
static GLFWbool create(_GLFWwindow* window,const _GLFWwndconfig* wc,const _GLFWctxconfig* cc,const _GLFWfbconfig* fc){
    if(owner||quarantined){_glfwInputError(GLFW_PLATFORM_ERROR,"Orbis GPU: physical window already owned or cleanup failed");return GLFW_FALSE;}
    if(wc->width!=1280 || wc->height!=720 || cc->share || cc->client!=GLFW_OPENGL_API ||
       cc->source==GLFW_OSMESA_CONTEXT_API || cc->profile==GLFW_OPENGL_COMPAT_PROFILE){
        _glfwInputError(GLFW_FEATURE_UNAVAILABLE,"Orbis GPU: initial backend requires an unshared 1280x720 OpenGL core window");return GLFW_FALSE;
    }
    _GLFWctxconfig target=*cc;target.source=GLFW_EGL_CONTEXT_API;
    if(target.major<3 || (target.major==3&&target.minor<2)){target.major=3;target.minor=2;}
    target.profile=GLFW_OPENGL_CORE_PROFILE;owner=window;
    return base_create(window,wc,&target,fc);
}
static void destroy(_GLFWwindow* window){
    /* Upstream installs context.destroy only after surface creation. Release
     * an earlier successful context allocation when that later step failed. */
    if(!window->context.destroy){
        if(window->context.egl.surface){
            if(_glfw.egl.DestroySurface(_glfw.egl.display,window->context.egl.surface))window->context.egl.surface=EGL_NO_SURFACE;
            else quarantined=1;
        }
        if(window->context.egl.handle&&!window->context.egl.surface){
            if(_glfw.egl.DestroyContext(_glfw.egl.display,window->context.egl.handle))window->context.egl.handle=EGL_NO_CONTEXT;
            else quarantined=1;
        }
        if(quarantined)_glfwInputError(GLFW_PLATFORM_ERROR,"Orbis GPU: failed context cleanup retained until process shutdown");
    }
    base_destroy(window);if(owner==window)owner=NULL;
}
static void resize(_GLFWwindow* window,int width,int height){
    if(width!=1280||height!=720){_glfwInputError(GLFW_FEATURE_UNAVAILABLE,"Orbis GPU: physical framebuffer size is fixed at 1280x720");return;}
    base_resize(window,width,height);
}
GLFWbool __wrap__glfwConnectNull(int id,_GLFWplatform* platform){
    if(!__real__glfwConnectNull(id,platform))return GLFW_FALSE;
    base_create=platform->createWindow;base_destroy=platform->destroyWindow;base_resize=platform->setWindowSize;
    platform->createWindow=create;platform->destroyWindow=destroy;platform->setWindowSize=resize;
    platform->getEGLNativeWindow=native_window;return GLFW_TRUE;
}
static int setting(const char* name,const char* value){
#if defined(_WIN32)
    if(_putenv_s(name,value))return EIO;
#else
    if(setenv(name,value,1))return EIO;
#endif
    const char* actual=getenv(name);return actual&&!strcmp(actual,value)?0:EIO;
}
int __wrap_glfwInit(void){
    const char* forbidden[]={"MESA_GL_VERSION_OVERRIDE","MESA_GLES_VERSION_OVERRIDE","MESA_GLSL_VERSION_OVERRIDE","MESA_EXTENSION_OVERRIDE","ZINK_USE_LAVAPIPE"};
    for(unsigned i=0;i<sizeof(forbidden)/sizeof(forbidden[0]);++i)if(getenv(forbidden[i])){
        _glfwInputError(GLFW_PLATFORM_ERROR,"Orbis GPU: driver override refused");return GLFW_FALSE;}
    if(quarantined||setting("ORBIS_EGL_MODE","1280x720")||setting("ORBIS_WSI_NO_DEFER","1")||
       setting("LIBGL_ALWAYS_SOFTWARE","0")||setting("D3D_ALWAYS_SOFTWARE","0")||
       setting("LIBGL_KOPPER_DISABLE","0")||setting("MESA_LOADER_DRIVER_OVERRIDE","zink")){
        _glfwInputError(GLFW_PLATFORM_ERROR,"Orbis GPU: native backend configuration failed");return GLFW_FALSE;}
    if(_glfw.initialized)return GLFW_TRUE;
    glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);
    if(!__real_glfwInit())return GLFW_FALSE;
    int input_code=ps4java_gpu_input_start();
    if(input_code){
        __real_glfwTerminate();ps4java_gpu_input_stop();
        _glfwInputError(GLFW_PLATFORM_ERROR,"Orbis GPU: input initialization failed (%d)",input_code);return GLFW_FALSE;
    }
    return GLFW_TRUE;
}
int ps4java_gpu_glfw_quarantined(void){return quarantined;}
void __wrap_glfwTerminate(void){
    if(quarantined){_glfwInputError(GLFW_PLATFORM_ERROR,"Orbis GPU: incomplete cleanup retained until process shutdown");return;}
    __real_glfwTerminate();ps4java_gpu_input_stop();owner=NULL;base_create=NULL;base_destroy=NULL;base_resize=NULL;
}
