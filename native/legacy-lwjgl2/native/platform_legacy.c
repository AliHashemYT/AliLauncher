/* Orbis single-scanout GLFW adapter: explicit console sizes and transactional EGL surface resize. */
#include <stdio.h>
#include <stdatomic.h>
#include "internal.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#if defined(_WIN32)
#include <io.h>
#define fsync _commit
#endif
#include "input_lifecycle.h"
#if defined(__ORBIS__) || defined(PS4JAVA_DISPLAY_REFERENCE)
#include "video_trace.h"
extern unsigned long long ps4java_mc_now_us(void);
#endif
static _GLFWwindow* owner;
static _Atomic int quarantined;
static int setting(const char*,const char*);
static int supported(int w,int h){return (w==1280&&h==720)||(w==1600&&h==900)||(w==1920&&h==1080);}
static int mode(int w,int h){char s[32];snprintf(s,sizeof(s),"%dx%d",w,h);return setting("ORBIS_EGL_MODE",s);}
#if defined(__ORBIS__) || defined(PS4JAVA_DISPLAY_REFERENCE)
extern int ps4java_resolution_admit(int,int);
#else
static int ps4java_resolution_admit(int w,int h){return supported(w,h)?0:EINVAL;}
#endif
static _Atomic unsigned resize_ok,resize_failed,reported_width,reported_height;
static _Atomic unsigned rollback_count,confirmed_count;
#if defined(PS4JAVA_DISPLAY_REFERENCE)
#define DISPLAY_PENDING "display.pending"
#else
#define DISPLAY_PENDING "/data/ps4java/orbiscraft-1.76-display.pending"
#endif
static int pending_marker(void){return access(DISPLAY_PENDING,0)==0;}
static int arm_marker(void){
 int fd=open(DISPLAY_PENDING,O_WRONLY|O_CREAT|O_EXCL,0600);if(fd<0)return errno==EEXIST?0:errno;
 int code=write(fd,"1\n",2)==2?0:EIO;if(!code&&fsync(fd))code=errno?errno:EIO;
 if(close(fd)&&!code)code=errno?errno:EIO;return code;
}
static void clear_marker(void){(void)unlink(DISPLAY_PENDING);}

static int confirm_width,confirm_height;
static uint64_t confirm_deadline,confirm_ack;
static void begin_confirmation(int w,int h){
 confirm_width=w==1280?0:w;confirm_height=h;confirm_deadline=0;
#if defined(__ORBIS__) || defined(PS4JAVA_DISPLAY_REFERENCE)
 Ps4JavaGpuVideoStats s={0};ps4java_gpu_video_stats(&s);confirm_ack=s.acknowledged;
#endif
}
static EGLint surface_attrs[8];
static int requested_srgb;
void ps4java_gpu_glfw_cleanup_failure(const char* operation){quarantined=1;_glfwInputError(GLFW_PLATFORM_ERROR,"Orbis GPU: %s failed; resources retained until process shutdown",operation);}
static void (*base_interval)(int);static int last_interval=1;
static void interval(int v){base_interval(v);last_interval=v;}
static GLFWbool (*base_create)(_GLFWwindow*,const _GLFWwndconfig*,const _GLFWctxconfig*,const _GLFWfbconfig*);
static void (*base_destroy)(_GLFWwindow*);

extern GLFWbool __real__glfwConnectNull(int,_GLFWplatform*);
extern int __real_glfwInit(void);
extern void __real_glfwTerminate(void);

static EGLNativeWindowType native_window(_GLFWwindow* window){return window==owner?(EGLNativeWindowType)(uintptr_t)1:NULL;}
static GLFWbool create(_GLFWwindow* window,const _GLFWwndconfig* wc,const _GLFWctxconfig* cc,const _GLFWfbconfig* fc){
    if(owner||quarantined){_glfwInputError(GLFW_PLATFORM_ERROR,"Orbis GPU: physical window already owned or cleanup failed");return GLFW_FALSE;}
    if(!supported(wc->width,wc->height) || cc->share || cc->client!=GLFW_OPENGL_API ||
       cc->source==GLFW_OSMESA_CONTEXT_API){
        _glfwInputError(GLFW_FEATURE_UNAVAILABLE,"Orbis GPU: initial backend requires an unshared supported 16:9 OpenGL window");return GLFW_FALSE;
    }
    requested_srgb=fc->sRGB;int attr=0;
    if(!fc->doublebuffer){surface_attrs[attr++]=EGL_RENDER_BUFFER;surface_attrs[attr++]=EGL_SINGLE_BUFFER;}surface_attrs[attr]=EGL_NONE;
    _GLFWctxconfig target=*cc;target.source=GLFW_EGL_CONTEXT_API;
    if(target.major<3 || (target.major==3&&target.minor<2)){target.major=3;target.minor=2;}
    /* Only an explicitly requested legacy profile changes behavior. Modern core requests retain the proven path. */
    target.profile=cc->profile==GLFW_OPENGL_COMPAT_PROFILE?GLFW_OPENGL_COMPAT_PROFILE:GLFW_OPENGL_CORE_PROFILE;owner=window;
    _GLFWwndconfig chosen=*wc;
    const char* start=getenv("ORBIS_START_MODE");
    if(start){
      if(!strcmp(start,"1920x1080")){chosen.width=1920;chosen.height=1080;}
      else if(!strcmp(start,"1600x900")){chosen.width=1600;chosen.height=900;}
      else if(!strcmp(start,"1280x720")){chosen.width=1280;chosen.height=720;}
      else{owner=NULL;_glfwInputError(GLFW_INVALID_VALUE,"Orbis initial framebuffer mode invalid");return GLFW_FALSE;}
    }
    if(ps4java_resolution_admit(chosen.width,chosen.height)){chosen.width=1280;chosen.height=720;}
    if(chosen.width>1280&&(pending_marker()||arm_marker())){chosen.width=1280;chosen.height=720;++rollback_count;}

    if(mode(chosen.width,chosen.height)){owner=NULL;return GLFW_FALSE;}
    /* The null desktop backend would silently fit a 1920x1080 fake monitor.
     * Keep console framebuffer geometry authoritative in fullscreen as well. */
    _GLFWmonitor* monitor=window->monitor;window->monitor=NULL;
    GLFWbool result=base_create(window,&chosen,&target,fc);
    if(result){base_interval=window->context.swapInterval;window->context.swapInterval=interval;}
    if(result&&monitor){_glfwInputWindowMonitor(window,monitor);_glfwInputMonitorWindow(monitor,window);}
    if(result){atomic_store(&reported_width,window->null.width);atomic_store(&reported_height,window->null.height);begin_confirmation(window->null.width,window->null.height);}
    return result;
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
static void geometry(_GLFWwindow* w,int width,int height){
    double x=w->virtualCursorPosX,y=w->virtualCursorPosY,px=0,py=0;_glfw.platform.getCursorPos(w,&px,&py);
    int ow=w->null.width,oh=w->null.height;
    w->null.width=width;w->null.height=height;atomic_store(&reported_width,width);atomic_store(&reported_height,height);
    if(ow>0&&oh>0&&w->cursorMode!=GLFW_CURSOR_DISABLED){_glfw.platform.setCursorPos(w,px*width/ow,py*height/oh);}
    else {w->virtualCursorPosX=x;w->virtualCursorPosY=y;}
    _glfwInputFramebufferSize(w,width,height);_glfwInputWindowSize(w,width,height);
    if(ow>0&&oh>0&&w->cursorMode!=GLFW_CURSOR_DISABLED)_glfwInputCursorPos(w,px*width/ow,py*height/oh);
}
static int resize_surface(_GLFWwindow* w,int width,int height){
    if(!supported(width,height)||quarantined||w!=owner)return EINVAL;
    if(width==w->null.width&&height==w->null.height)return 0;
    if(ps4java_resolution_admit(width,height))return ENOMEM;
    if(width>1280){int marker_code=arm_marker();if(marker_code)return marker_code;}
    if(glfwGetCurrentContext()!=(GLFWwindow*)w)return EBUSY;
    int oldw=w->null.width,oldh=w->null.height;
    EGLSurface old=w->context.egl.surface;
    if(!_glfw.egl.MakeCurrent(_glfw.egl.display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT))return EIO;
    if(!_glfw.egl.DestroySurface(_glfw.egl.display,old)){
        if(!_glfw.egl.MakeCurrent(_glfw.egl.display,old,old,w->context.egl.handle))quarantined=1;
        return EIO;
    }
    w->context.egl.surface=EGL_NO_SURFACE;
    /* The current Minecraft core framebuffer is double buffered/non-sRGB.
     * Preserve the EGL config and all GL objects; only the WSI surface changes. */
    EGLint attrs[8];int attr=0;if(requested_srgb&&_glfw.egl.KHR_gl_colorspace){attrs[attr++]=EGL_GL_COLORSPACE_KHR;attrs[attr++]=EGL_GL_COLORSPACE_SRGB_KHR;}
    for(int i=0;surface_attrs[i]!=EGL_NONE;i++)attrs[attr++]=surface_attrs[i];attrs[attr]=EGL_NONE;
    if(!mode(width,height))w->context.egl.surface=_glfw.egl.CreateWindowSurface(_glfw.egl.display,w->context.egl.config,(EGLNativeWindowType)(uintptr_t)1,attrs);
    if(w->context.egl.surface&&_glfw.egl.MakeCurrent(_glfw.egl.display,w->context.egl.surface,w->context.egl.surface,w->context.egl.handle)){
        w->context.swapInterval(last_interval);geometry(w,width,height);begin_confirmation(width,height);++resize_ok;return 0;
    }
    ++resize_failed;
    if(w->context.egl.surface){
        if(!_glfw.egl.DestroySurface(_glfw.egl.display,w->context.egl.surface)){quarantined=1;return EIO;}
        w->context.egl.surface=EGL_NO_SURFACE;
    }
    if(!mode(1280,720))w->context.egl.surface=_glfw.egl.CreateWindowSurface(_glfw.egl.display,w->context.egl.config,(EGLNativeWindowType)(uintptr_t)1,attrs);
    if(!w->context.egl.surface||!_glfw.egl.MakeCurrent(_glfw.egl.display,w->context.egl.surface,w->context.egl.surface,w->context.egl.handle))quarantined=1;
    if(!quarantined){w->context.swapInterval(last_interval);geometry(w,1280,720);begin_confirmation(1280,720);++rollback_count;}
    return EIO;
}
void ps4java_display_tick(void){
#if defined(__ORBIS__) || defined(PS4JAVA_DISPLAY_REFERENCE)
 if(!owner||quarantined||glfwGetCurrentContext()!=(GLFWwindow*)owner)return;
 static int held;int pressed=glfwGetKey((GLFWwindow*)owner,GLFW_KEY_F8)==GLFW_PRESS;
 if(pressed&&!held){if(!resize_surface(owner,1280,720))++rollback_count;}held=pressed;
 if(!confirm_width)return;
 uint64_t now=ps4java_mc_now_us();if(!confirm_deadline)confirm_deadline=now+5000000;
 Ps4JavaGpuVideoStats s={0};ps4java_gpu_video_stats(&s);
 if(s.handle>=0&&s.width==confirm_width&&s.height==confirm_height&&s.acknowledged>=confirm_ack+2){++confirmed_count;confirm_width=0;clear_marker();return;}
 if(now>=confirm_deadline){
  confirm_width=0;++rollback_count;
  int code=resize_surface(owner,1280,720);
  _glfwInputError(GLFW_PLATFORM_ERROR,"Orbis high-resolution presentation unconfirmed; 720p recovery code %d",code);
 }
#endif
}
static void resize(_GLFWwindow* w,int width,int height){
    int code=resize_surface(w,width,height);
    if(code)_glfwInputError(GLFW_PLATFORM_ERROR,"Orbis framebuffer resize rejected/restored (%d)",code);
}
static void monitor(_GLFWwindow* w,_GLFWmonitor* m,int x,int y,int width,int height,int refresh){
    (void)x;(void)y;(void)refresh;
    /* Fullscreen is a console presentation state, never a desktop mode switch. */
    if(!supported(width,height)){width=w->null.width;height=w->null.height;}
    int code=resize_surface(w,width,height);
    if(code){w->videoMode.width=w->null.width;w->videoMode.height=w->null.height;_glfwInputError(GLFW_PLATFORM_ERROR,"Orbis fullscreen resize rejected/restored (%d)",code);return;}
    if(w->monitor)_glfwInputMonitorWindow(w->monitor,NULL);
    _glfwInputWindowMonitor(w,m);if(m)_glfwInputMonitorWindow(m,w);
    w->null.visible=GLFW_TRUE;_glfwFocusWindowNull(w);
}
static GLFWvidmode* modes(_GLFWmonitor* m,int* count){
    (void)m;GLFWvidmode* p=_glfw_calloc(3,sizeof(*p));if(!p){*count=0;return NULL;}
    for(int i=0;i<3;i++){p[i].width=(int[]){1280,1600,1920}[i];p[i].height=(int[]){720,900,1080}[i];p[i].redBits=p[i].greenBits=p[i].blueBits=8;p[i].refreshRate=60;}*count=3;return p;
}
static GLFWbool current_mode(_GLFWmonitor* m,GLFWvidmode* v){
    (void)m;*v=(GLFWvidmode){owner?owner->null.width:1280,owner?owner->null.height:720,8,8,8,60};return GLFW_TRUE;
}
void ps4java_display_json(FILE* f){fprintf(f,",\"display\":{\"width\":%d,\"height\":%d,\"resizeSuccess\":%u,\"resizeFailure\":%u,\"quarantined\":%s,\"presentationConfirmedTransitions\":%u,\"rollbackCount\":%u,\"confirmationPending\":%s,\"physicalOutputVerified\":false}",atomic_load(&reported_width),atomic_load(&reported_height),atomic_load(&resize_ok),atomic_load(&resize_failed),quarantined?"true":"false",atomic_load(&confirmed_count),atomic_load(&rollback_count),confirm_width?"true":"false");}
GLFWbool __wrap__glfwConnectNull(int id,_GLFWplatform* platform){
    if(!__real__glfwConnectNull(id,platform))return GLFW_FALSE;
    base_create=platform->createWindow;base_destroy=platform->destroyWindow;
    platform->createWindow=create;platform->destroyWindow=destroy;platform->setWindowSize=resize;
    platform->setWindowMonitor=monitor;platform->getVideoModes=modes;platform->getVideoMode=current_mode;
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
    if(!getenv("ORBIS_EGL_MODE")&&mode(1280,720))return GLFW_FALSE;
    if(quarantined||setting("ORBIS_WSI_NO_DEFER","1")||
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
    __real_glfwTerminate();ps4java_gpu_input_stop();owner=NULL;base_create=NULL;base_destroy=NULL;
}
