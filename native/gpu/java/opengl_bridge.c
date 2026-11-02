/* Native EGL provider for the existing real LWJGL3.3.1 Java GL probe. */
#include <jni.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <EGL/eglmesaext.h>
#include <GL/glcorearb.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
#include <ctype.h>

static _Thread_local struct {
    EGLDisplay display;
    EGLContext context,token;
    EGLSurface surface;
    int initialized,current,last_error;
} active;

static int contains(const char* text,const char* part){
    size_t length=strlen(part);
    for(;*text;++text){size_t i=0;while(i<length && text[i] && tolower((unsigned char)text[i])==part[i])++i;if(i==length)return 1;}
    return 0;
}
static int environment(void){
    const char* absent[]={"MESA_GL_VERSION_OVERRIDE","MESA_GLES_VERSION_OVERRIDE","MESA_GLSL_VERSION_OVERRIDE","MESA_EXTENSION_OVERRIDE","ZINK_USE_LAVAPIPE"};
    for(unsigned i=0;i<sizeof(absent)/sizeof(absent[0]);++i)if(getenv(absent[i]))return EINVAL;
    const char* names[]={"LIBGL_ALWAYS_SOFTWARE","D3D_ALWAYS_SOFTWARE","LIBGL_KOPPER_DISABLE"};
    for(unsigned i=0;i<sizeof(names)/sizeof(names[0]);++i){if(setenv(names[i],"0",1))return errno?errno:EIO;const char* value=getenv(names[i]);if(!value || strcmp(value,"0"))return EPROTO;}
    if(setenv("MESA_LOADER_DRIVER_OVERRIDE","zink",1))return errno?errno:EIO;
    return 0;
}
static int cleanup(void){
    if(active.current){if(!eglMakeCurrent(active.display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT))return EIO;active.current=0;}
    if(active.surface!=EGL_NO_SURFACE){if(!eglDestroySurface(active.display,active.surface))return EIO;active.surface=EGL_NO_SURFACE;}
    if(active.context!=EGL_NO_CONTEXT){if(!eglDestroyContext(active.display,active.context))return EIO;active.context=EGL_NO_CONTEXT;}
    if(active.initialized){if(!eglTerminate(active.display))return EIO;active.initialized=0;}
    if(!eglReleaseThread())return EIO;
    memset(&active,0,sizeof(active));return 0;
}
int ps4java_gpu_gl_bridge_last_error(void){return active.last_error;}
JNIEXPORT jint JNICALL JNI_OnLoad_lwjgl_opengl(JavaVM* vm,void* reserved){
    (void)reserved;JNIEnv* env=NULL;
    return vm && (*vm)->GetEnv(vm,(void**)&env,JNI_VERSION_1_8)==JNI_OK && env?JNI_VERSION_1_8:JNI_ERR;
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_opengl_Ps4JavaGLProbe_createContext(JNIEnv* env,jclass type,jobject pixels){
    (void)type;
    if(!env || active.token!=EGL_NO_CONTEXT || active.initialized || active.surface!=EGL_NO_SURFACE ||
       !pixels || (*env)->GetDirectBufferCapacity(env,pixels)!=640*360*4 || !(*env)->GetDirectBufferAddress(env,pixels))return 0;
    int code=environment();if(code){active.last_error=code;return 0;}
    active.display=eglGetPlatformDisplay(EGL_PLATFORM_ORBIS_MESA,EGL_DEFAULT_DISPLAY,NULL);
    if(active.display==EGL_NO_DISPLAY){active.last_error=ENODEV;return 0;}
    EGLint major=0,minor=0,count=0,width=0,height=0;EGLConfig config;
    if(!eglInitialize(active.display,&major,&minor)){code=ENODEV;goto fail;}active.initialized=1;
    if(!eglBindAPI(EGL_OPENGL_API)){code=ENOTSUP;goto fail;}
    const EGLint attrs[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_BIT,
        EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_SAMPLE_BUFFERS,0,EGL_SAMPLES,0,EGL_NONE};
    if(!eglChooseConfig(active.display,attrs,&config,1,&count) || count!=1){code=ENOTSUP;goto fail;}
    const EGLint context_attrs[]={EGL_CONTEXT_MAJOR_VERSION_KHR,3,EGL_CONTEXT_MINOR_VERSION_KHR,2,
        EGL_CONTEXT_OPENGL_PROFILE_MASK_KHR,EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR,EGL_NONE};
    active.context=eglCreateContext(active.display,config,EGL_NO_CONTEXT,context_attrs);
    if(active.context==EGL_NO_CONTEXT){code=ENOTSUP;goto fail;}active.token=active.context;
    const EGLint surface_attrs[]={EGL_WIDTH,640,EGL_HEIGHT,360,EGL_NONE};
    active.surface=eglCreatePbufferSurface(active.display,config,surface_attrs);
    if(active.surface==EGL_NO_SURFACE){code=ENOTSUP;goto fail;}
    if(!eglMakeCurrent(active.display,active.surface,active.surface,active.context)){code=EIO;goto fail;}active.current=1;
    if(eglGetCurrentContext()!=active.context || eglGetCurrentDisplay()!=active.display ||
       eglGetCurrentSurface(EGL_DRAW)!=active.surface || eglGetCurrentSurface(EGL_READ)!=active.surface ||
       !eglQuerySurface(active.display,active.surface,EGL_WIDTH,&width) || !eglQuerySurface(active.display,active.surface,EGL_HEIGHT,&height) ||
       width!=640 || height!=360){code=EPROTO;goto fail;}
    PFNGLGETSTRINGPROC getString=(PFNGLGETSTRINGPROC)eglGetProcAddress("glGetString");
    PFNGLGETINTEGERVPROC getInteger=(PFNGLGETINTEGERVPROC)eglGetProcAddress("glGetIntegerv");
    PFNGLGETERRORPROC getError=(PFNGLGETERRORPROC)eglGetProcAddress("glGetError");
    if(!getString || !getInteger || !getError){code=ENOSYS;goto fail;}
    const char* renderer=(const char*)getString(GL_RENDERER);GLint gl_major=0,gl_minor=0,profile=0;
    if(!renderer || strnlen(renderer,512)==512 || strncmp(renderer,"zink Vulkan ",12) || !contains(renderer,"liverpool") ||
       !contains(renderer,"mesa_radv") || contains(renderer,"llvmpipe") || contains(renderer,"softpipe") ||
       contains(renderer,"lavapipe") || contains(renderer,"swrast") || contains(renderer,"software")){code=ENODEV;goto fail;}
    getInteger(GL_MAJOR_VERSION,&gl_major);getInteger(GL_MINOR_VERSION,&gl_minor);getInteger(GL_CONTEXT_PROFILE_MASK,&profile);
    if(gl_major<3 || gl_minor<0 || (gl_major==3 && gl_minor<2) || !(profile&GL_CONTEXT_CORE_PROFILE_BIT) ||
       profile&GL_CONTEXT_COMPATIBILITY_PROFILE_BIT || getError()!=GL_NO_ERROR || eglGetError()!=EGL_SUCCESS){code=ENOTSUP;goto fail;}
    active.last_error=0;return (jlong)(uintptr_t)active.token;
fail:
    {int cleaned=cleanup();active.last_error=cleaned?cleaned:code;return 0;}
}
JNIEXPORT jboolean JNICALL Java_org_lwjgl_opengl_Ps4JavaGLProbe_destroyContext(JNIEnv* env,jclass type,jlong token){
    (void)env;(void)type;
    if(!active.token || (uintptr_t)token!=(uintptr_t)active.token)return JNI_FALSE;
    int code=cleanup();if(code){active.last_error=code;return JNI_FALSE;}return JNI_TRUE;
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_opengl_Ps4JavaGLProbe_getProcAddress(JNIEnv* env,jclass type,jobject name){
    (void)type;
    if(!env || !active.current || active.context==EGL_NO_CONTEXT || eglGetCurrentContext()!=active.context || !name)return 0;
    jlong capacity=(*env)->GetDirectBufferCapacity(env,name);const char* text=(*env)->GetDirectBufferAddress(env,name);
    if(!text || capacity<3 || capacity>256 || text[0]!='g' || text[1]!='l')return 0;
    jlong n;for(n=2;n<capacity && text[n];++n)if(!((text[n]>='a'&&text[n]<='z')||(text[n]>='A'&&text[n]<='Z')||(text[n]>='0'&&text[n]<='9')||text[n]=='_'))return 0;
    if(n==capacity)return 0;return (jlong)(uintptr_t)eglGetProcAddress(text);
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_opengl_Ps4JavaGLProbe_tablePointer(JNIEnv* env,jclass type){(void)type;return (jlong)(uintptr_t)*env;}
JNIEXPORT jlong JNICALL Java_org_lwjgl_opengl_Ps4JavaGLProbe_reservedAddress(JNIEnv* env,jclass type,jint slot){
    (void)type;if(slot==2)return (jlong)(uintptr_t)(*env)->reserved2;if(slot==3)return (jlong)(uintptr_t)(*env)->reserved3;return 0;
}
