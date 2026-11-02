/* Genuine GLFW execution; supplied EGL/GL endpoints, no real GPU. */
#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <EGL/eglmesaext.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int checks,errors,contexts,surfaces,swaps,clears,platform_calls,fail_surface,fail_configs,fail_destroy;
static EGLContext current;
static EGLDisplay display=(EGLDisplay)(uintptr_t)11;
static EGLConfig config=(EGLConfig)(uintptr_t)12;
static EGLContext context=(EGLContext)(uintptr_t)13;
static EGLSurface surface=(EGLSurface)(uintptr_t)14;
static void check(int ok,const char* why){++checks;if(!ok){fprintf(stderr,"%s\n",why);exit(1);}}
static void error(int code,const char* text){(void)code;(void)text;++errors;}
EGLDisplay EGLAPIENTRY eglGetPlatformDisplay(EGLenum platform,void* native,const EGLAttrib* attrs){check(platform==EGL_PLATFORM_ORBIS_MESA&&!native&&!attrs,"real Orbis platform routing");++platform_calls;return display;}
EGLBoolean EGLAPIENTRY eglGetConfigs(EGLDisplay d,EGLConfig* out,EGLint count,EGLint* n){check(d==display,"config display");*n=fail_configs?0:1;if(out&&count&&*n)*out=config;return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglGetConfigAttrib(EGLDisplay d,EGLConfig c,EGLint name,EGLint* out){check(d==display&&c==config,"config identity");*out=0;
    switch(name){case EGL_COLOR_BUFFER_TYPE:*out=EGL_RGB_BUFFER;break;case EGL_SURFACE_TYPE:*out=EGL_WINDOW_BIT;break;case EGL_RENDERABLE_TYPE:*out=EGL_OPENGL_BIT;break;
    case EGL_RED_SIZE:case EGL_GREEN_SIZE:case EGL_BLUE_SIZE:case EGL_ALPHA_SIZE:*out=8;break;case EGL_DEPTH_SIZE:*out=24;break;case EGL_STENCIL_SIZE:*out=8;break;}
    return EGL_TRUE;}
EGLint EGLAPIENTRY eglGetError(void){return EGL_SUCCESS;}
EGLBoolean EGLAPIENTRY eglInitialize(EGLDisplay d,EGLint* major,EGLint* minor){check(d==display,"initialize native display");*major=1;*minor=5;return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglTerminate(EGLDisplay d){check(d==display&&!contexts&&!surfaces&&!current,"complete EGL lifecycle before termination");return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglBindAPI(EGLenum api){check(api==EGL_OPENGL_API,"desktop OpenGL selected");return EGL_TRUE;}
EGLContext EGLAPIENTRY eglCreateContext(EGLDisplay d,EGLConfig c,EGLContext shared,const EGLint* attrs){check(d==display&&c==config&&!shared,"unshared context");
    int major=0,minor=0,profile=0;for(int i=0;attrs[i]!=EGL_NONE;i+=2){if(attrs[i]==EGL_CONTEXT_MAJOR_VERSION_KHR)major=attrs[i+1];if(attrs[i]==EGL_CONTEXT_MINOR_VERSION_KHR)minor=attrs[i+1];if(attrs[i]==EGL_CONTEXT_OPENGL_PROFILE_MASK_KHR)profile=attrs[i+1];}
    check(major==3&&minor==2&&profile==EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR,"requested genuine core 3.2 attributes");++contexts;return context;}
EGLSurface EGLAPIENTRY eglCreateWindowSurface(EGLDisplay d,EGLConfig c,EGLNativeWindowType native,const EGLint* attrs){(void)attrs;check(d==display&&c==config&&(uintptr_t)native==1,"native token 1");if(fail_surface)return EGL_NO_SURFACE;++surfaces;return surface;}
EGLBoolean EGLAPIENTRY eglDestroySurface(EGLDisplay d,EGLSurface s){check(d==display&&s==surface&&surfaces==1,"surface destruction");--surfaces;return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglDestroyContext(EGLDisplay d,EGLContext c){check(d==display&&c==context&&contexts==1&&!current,"context destruction after detach");if(fail_destroy)return EGL_FALSE;--contexts;return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglMakeCurrent(EGLDisplay d,EGLSurface draw,EGLSurface read,EGLContext c){check(d==display,"current display");check(c?(c==context&&draw==surface&&read==surface):(!draw&&!read),"surface/context ownership");current=c;return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglSwapBuffers(EGLDisplay d,EGLSurface s){check(d==display&&s==surface&&current==context,"swap actual current window");++swaps;return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglSwapInterval(EGLDisplay d,EGLint interval){check(d==display&&interval==1,"swap interval forwarded");return EGL_TRUE;}
const char* EGLAPIENTRY eglQueryString(EGLDisplay d,EGLint name){check((!d||d==display)&&name==EGL_EXTENSIONS,"extension query");return d?"EGL_KHR_create_context EGL_KHR_get_all_proc_addresses":"";}
static const unsigned char* gl_string(unsigned name){check(name==0x1f02,"GL version queried");return (const unsigned char*)"3.2.0 supplied reference";}
static const unsigned char* gl_string_i(unsigned name,unsigned index){(void)name;(void)index;return NULL;}
static void gl_integer(unsigned name,int* out){*out=name==0x9126?1:0;}
static void gl_clear(unsigned mask){check(mask==0x4000&&current==context,"initial GLFW framebuffer clear");++clears;}
__eglMustCastToProperFunctionPointerType EGLAPIENTRY eglGetProcAddress(const char* name){
    if(!strcmp(name,"glGetString"))return (__eglMustCastToProperFunctionPointerType)gl_string;
    if(!strcmp(name,"glGetStringi"))return (__eglMustCastToProperFunctionPointerType)gl_string_i;
    if(!strcmp(name,"glGetIntegerv"))return (__eglMustCastToProperFunctionPointerType)gl_integer;
    if(!strcmp(name,"glClear"))return (__eglMustCastToProperFunctionPointerType)gl_clear;
    return NULL;
}
extern void* _glfwPlatformLoadModule(const char*);
extern void (*_glfwPlatformGetModuleSymbol(void*,const char*))(void);
extern int ps4java_gpu_glfw_quarantined(void);
int main(int argc,char** argv){
    glfwSetErrorCallback(error);check(glfwInit(),"default GLFW init routes native null platform");
    check(glfwGetPlatform()==GLFW_PLATFORM_NULL,"actual upstream platform selected");
    check(!strcmp(getenv("ORBIS_EGL_MODE"),"1280x720")&&!strcmp(getenv("MESA_LOADER_DRIVER_OVERRIDE"),"zink")&&!strcmp(getenv("LIBGL_ALWAYS_SOFTWARE"),"0"),"native physical mode and GPU policy set");
    if(argc==2&&!strcmp(argv[1],"--cleanup-failure")){
        glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);
        fail_surface=fail_destroy=1;check(!glfwCreateWindow(1280,720,"failed cleanup",NULL,NULL),"failed surface rejected");
        check(ps4java_gpu_glfw_quarantined()&&contexts==1&&!surfaces,"failed release retains actual EGL resource");
        fail_surface=fail_destroy=0;check(!glfwCreateWindow(1280,720,"quarantined",NULL,NULL),"new ownership blocked after failed cleanup");
        glfwTerminate();check(contexts==1&&ps4java_gpu_glfw_quarantined(),"failed cleanup not hidden by terminate");
        check(!glfwInit(),"reinitialization refused while resources retained");
        printf("{\"status\":\"passed_actual_glfw_partial_cleanup_quarantine\",\"checks\":%d,\"retainedContexts\":%d,\"consoleTested\":false}\n",checks,contexts);return 0;
    }
    if(argc==2&&!strcmp(argv[1],"--normal-destroy-failure")){
        glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);
        GLFWwindow* w=glfwCreateWindow(1280,720,"normal destroy failure",NULL,NULL);check(w!=NULL,"normal ownership setup");
        fail_destroy=1;glfwDestroyWindow(w);check(ps4java_gpu_glfw_quarantined()&&contexts==1&&!surfaces,"normal destruction failure retained");
        fail_destroy=0;check(!glfwCreateWindow(1280,720,"blocked",NULL,NULL),"new ownership rejected after normal destroy failure");
        glfwTerminate();check(contexts==1&&ps4java_gpu_glfw_quarantined(),"failed normal destruction not hidden by termination");
        printf("{\"status\":\"passed_actual_glfw_normal_cleanup_quarantine\",\"checks\":%d,\"retainedContexts\":%d,\"consoleTested\":false}\n",checks,contexts);return 0;
    }
    check(!_glfwPlatformLoadModule("libOSMesa.so.8")&&!_glfwPlatformLoadModule("libvulkan.so.1")&&!_glfwPlatformLoadModule(NULL),"unsupported module loading rejected");
    check(!_glfwPlatformGetModuleSymbol((void*)(uintptr_t)99,"eglInitialize"),"foreign module handle rejected");
    void* gl=_glfwPlatformLoadModule("libGL.so.1");check(gl&&!_glfwPlatformGetModuleSymbol(gl,"glBad/Name")&&!_glfwPlatformGetModuleSymbol(gl,"eglInitialize"),"bounded GL names");
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);
    GLFWwindow* w=glfwCreateWindow(1280,720,"GPU foundation",NULL,NULL);check(w!=NULL,"real GLFW EGL creation");
    check(glfwGetWindowAttrib(w,GLFW_CONTEXT_CREATION_API)==GLFW_EGL_CONTEXT_API,"default native context converted to EGL");
    check(!glfwGetCurrentContext()&&!current,"creation restores prior current ownership");
    int width,height;glfwGetFramebufferSize(w,&width,&height);check(width==1280&&height==720,"physical framebuffer dimensions");
    check(!glfwCreateWindow(1280,720,"duplicate",NULL,NULL),"second physical window rejected");
    glfwMakeContextCurrent(w);check(glfwGetCurrentContext()==w&&current==context,"actual GLFW TLS follows EGL ownership");
    check(glfwGetProcAddress("glClear")==(GLFWglproc)gl_clear,"genuine EGL-resolved procedure");glfwSwapInterval(1);
    int initial=swaps;for(int i=0;i<4;++i)glfwSwapBuffers(w);check(swaps==initial+4,"four real GLFW EGL swaps forwarded");
    glfwSetWindowSize(w,640,360);glfwGetWindowSize(w,&width,&height);check(width==1280&&height==720,"unsupported resize does not falsify framebuffer size");
    glfwDestroyWindow(w);check(!glfwGetCurrentContext()&&!current&&!contexts&&!surfaces,"actual GLFW window cleanup");
    w=glfwCreateWindow(640,360,"unsupported",NULL,NULL);check(!w,"unsupported initial size rejected");
    fail_surface=1;w=glfwCreateWindow(1280,720,"failed EGL",NULL,NULL);check(!w&&!contexts&&!surfaces,"failed surface creation releases its context");fail_surface=0;
    fail_configs=1;w=glfwCreateWindow(1280,720,"no config",NULL,NULL);check(!w&&!contexts&&!surfaces,"config failure does not create resources");fail_configs=0;
    glfwWindowHint(GLFW_CONTEXT_CREATION_API,GLFW_OSMESA_CONTEXT_API);check(!glfwCreateWindow(1280,720,"software",NULL,NULL),"software fallback rejected");
    glfwWindowHint(GLFW_CONTEXT_CREATION_API,GLFW_NATIVE_CONTEXT_API);w=glfwCreateWindow(1280,720,"recovery",NULL,NULL);check(w!=NULL,"failed creation releases physical ownership");glfwDestroyWindow(w);glfwTerminate();
    check(glfwInit(),"reinitialization");glfwTerminate();check(errors>=6&&platform_calls>=1&&clears==2,"real upstream errors and lifecycle exercised");
    printf("{\"status\":\"passed_actual_glfw_native_egl_routing_reference\",\"checks\":%d,\"errors\":%d,\"swaps\":%d,\"realGlfwExecuted\":true,\"suppliedEglEndpoints\":true,\"consoleTested\":false,\"hardwarePresentationVerified\":false}\n",checks,errors,swaps);return 0;
}
