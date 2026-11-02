/* PC ownership tests of the real adapter with typed EGL/JNI responses.
 * These responses prove no console execution, rendering or GPU capability. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define KHRONOS_STATIC 1
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GL/glcorearb.h>
#include <jni.h>
enum { INITIALIZE=1, BIND, CHOOSE, CREATE_CONTEXT, SURFACE, MAKE, QUERY, UNBIND, DROP_SURFACE, DROP_CONTEXT, TERMINATE, RELEASE };
static int fail, calls, checks, alive_display, alive_context, alive_surface, current, requested_platform;
static EGLContext actual_current;
static const char *renderer="zink Vulkan 1.3(PlayStation 4 Liverpool (MESA_RADV))";
static int profile=1, gl_major=4, gl_minor=6, gl_error, egl_error=EGL_SUCCESS;
static struct {const char* name;char value[32];int set;} vars[9]={
    {"MESA_GL_VERSION_OVERRIDE","",0},{"MESA_GLES_VERSION_OVERRIDE","",0},{"MESA_GLSL_VERSION_OVERRIDE","",0},
    {"MESA_EXTENSION_OVERRIDE","",0},{"ZINK_USE_LAVAPIPE","",0},{"LIBGL_ALWAYS_SOFTWARE","",0},
    {"D3D_ALWAYS_SOFTWARE","",0},{"LIBGL_KOPPER_DISABLE","",0},{"MESA_LOADER_DRIVER_OVERRIDE","",0}};
static char* test_getenv(const char* name){for(unsigned i=0;i<9;++i)if(!strcmp(name,vars[i].name))return vars[i].set?vars[i].value:NULL;return NULL;}
static int test_setenv(const char* name,const char* value,int overwrite){(void)overwrite;for(unsigned i=0;i<9;++i)if(!strcmp(name,vars[i].name)){snprintf(vars[i].value,sizeof(vars[i].value),"%s",value);vars[i].set=1;return 0;}return -1;}
#define getenv test_getenv
#define setenv test_setenv
#include "../java/opengl_bridge.c"
#undef getenv
#undef setenv
typedef struct {void* address;jlong capacity;} Buffer;
static jlong JNICALL capacity(JNIEnv* env,jobject obj){(void)env;return ((Buffer*)obj)->capacity;}
static void* JNICALL address(JNIEnv* env,jobject obj){(void)env;return ((Buffer*)obj)->address;}
static jint JNICALL get_env(JavaVM* vm,void** env,jint version){(void)vm;if(version!=JNI_VERSION_1_8)return JNI_EVERSION;*env=(void*)1;return JNI_OK;}
static struct JNINativeInterface_ table;
static JNIEnv jni=&table;
static struct JNIInvokeInterface_ invoke;
static JavaVM vm=&invoke;
static const GLubyte* APIENTRY gl_string(GLenum name){return name==GL_RENDERER?(const GLubyte*)renderer:NULL;}
static void APIENTRY gl_integer(GLenum name,GLint* result){*result=name==GL_MAJOR_VERSION?gl_major:name==GL_MINOR_VERSION?gl_minor:profile;}
static GLenum APIENTRY gl_get_error(void){return (GLenum)gl_error;}
static void APIENTRY gl_valid(void){}
EGLDisplay EGLAPIENTRY eglGetPlatformDisplay(EGLenum platform,void* display,const EGLAttrib* attrs){(void)display;(void)attrs;++calls;requested_platform=platform;return (EGLDisplay)(uintptr_t)0x100;}
EGLBoolean EGLAPIENTRY eglInitialize(EGLDisplay display,EGLint* major,EGLint* minor){(void)display;++calls;if(fail==INITIALIZE)return EGL_FALSE;alive_display=1;*major=1;*minor=5;return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglBindAPI(EGLenum api){++calls;return fail!=BIND&&api==EGL_OPENGL_API;}
EGLBoolean EGLAPIENTRY eglChooseConfig(EGLDisplay display,const EGLint* attrs,EGLConfig* config,EGLint size,EGLint* count){(void)display;(void)attrs;(void)size;++calls;if(fail==CHOOSE)return EGL_FALSE;*config=(EGLConfig)(uintptr_t)0x200;*count=1;return EGL_TRUE;}
EGLContext EGLAPIENTRY eglCreateContext(EGLDisplay display,EGLConfig config,EGLContext share,const EGLint* attrs){(void)display;(void)config;(void)share;(void)attrs;++calls;if(fail==CREATE_CONTEXT)return EGL_NO_CONTEXT;alive_context=1;return (EGLContext)(uintptr_t)0x300;}
EGLSurface EGLAPIENTRY eglCreatePbufferSurface(EGLDisplay display,EGLConfig config,const EGLint* attrs){(void)display;(void)config;(void)attrs;++calls;if(fail==SURFACE)return EGL_NO_SURFACE;alive_surface=1;return (EGLSurface)(uintptr_t)0x400;}
EGLBoolean EGLAPIENTRY eglMakeCurrent(EGLDisplay display,EGLSurface draw,EGLSurface read,EGLContext ctx){(void)display;(void)draw;(void)read;++calls;if((ctx&&fail==MAKE)||(!ctx&&fail==UNBIND))return EGL_FALSE;actual_current=ctx;current=!!ctx;return EGL_TRUE;}
EGLContext EGLAPIENTRY eglGetCurrentContext(void){return actual_current;}
EGLDisplay EGLAPIENTRY eglGetCurrentDisplay(void){return current?(EGLDisplay)(uintptr_t)0x100:EGL_NO_DISPLAY;}
EGLSurface EGLAPIENTRY eglGetCurrentSurface(EGLint which){(void)which;return current?(EGLSurface)(uintptr_t)0x400:EGL_NO_SURFACE;}
EGLBoolean EGLAPIENTRY eglQuerySurface(EGLDisplay display,EGLSurface surface,EGLint attr,EGLint* value){(void)display;(void)surface;++calls;if(fail==QUERY)return EGL_FALSE;*value=attr==EGL_WIDTH?640:360;return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglDestroySurface(EGLDisplay display,EGLSurface surface){(void)display;(void)surface;++calls;if(fail==DROP_SURFACE)return EGL_FALSE;alive_surface=0;return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglDestroyContext(EGLDisplay display,EGLContext ctx){(void)display;(void)ctx;++calls;if(fail==DROP_CONTEXT)return EGL_FALSE;alive_context=0;return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglTerminate(EGLDisplay display){(void)display;++calls;if(fail==TERMINATE)return EGL_FALSE;alive_display=0;return EGL_TRUE;}
EGLBoolean EGLAPIENTRY eglReleaseThread(void){++calls;return fail!=RELEASE;}
EGLint EGLAPIENTRY eglGetError(void){return egl_error;}
__eglMustCastToProperFunctionPointerType EGLAPIENTRY eglGetProcAddress(const char* name){
    if(!strcmp(name,"glGetString"))return (__eglMustCastToProperFunctionPointerType)gl_string;
    if(!strcmp(name,"glGetIntegerv"))return (__eglMustCastToProperFunctionPointerType)gl_integer;
    if(!strcmp(name,"glGetError"))return (__eglMustCastToProperFunctionPointerType)gl_get_error;
    if(!strcmp(name,"glValid"))return (__eglMustCastToProperFunctionPointerType)gl_valid;
    return NULL;
}
static void check(int result,const char* reason){++checks;if(!result){fprintf(stderr,"check %d: %s\n",checks,reason);exit(1);}}
static void reset(void){
    check(!alive_display&&!alive_context&&!alive_surface&&!current,"all previous native resources released");
    memset(&active,0,sizeof(active));fail=calls=requested_platform=0;actual_current=EGL_NO_CONTEXT;
    renderer="zink Vulkan 1.3(PlayStation 4 Liverpool (MESA_RADV))";profile=1;gl_major=4;gl_minor=6;gl_error=0;egl_error=EGL_SUCCESS;
    for(unsigned i=0;i<9;++i){vars[i].set=0;vars[i].value[0]=0;}
}
static Buffer pixels={(void*)(uintptr_t)0x10000,640*360*4};
static jlong create(void){return Java_org_lwjgl_opengl_Ps4JavaGLProbe_createContext(&jni,NULL,(jobject)&pixels);}
static int destroy(jlong token){return Java_org_lwjgl_opengl_Ps4JavaGLProbe_destroyContext(&jni,NULL,token);}
int main(void){
    table.GetDirectBufferAddress=address;table.GetDirectBufferCapacity=capacity;invoke.GetEnv=get_env;
    check(JNI_OnLoad_lwjgl_opengl(&vm,NULL)==JNI_VERSION_1_8,"real JNI version handshake");
    check(JNI_OnLoad_lwjgl_opengl(NULL,NULL)==JNI_ERR,"missing VM rejected");
    reset();pixels.capacity=8;check(create()==0&&calls==0,"invalid capacity performs no native calls");pixels.capacity=640*360*4;
    pixels.address=NULL;check(create()==0&&calls==0,"non-direct buffer performs no native calls");pixels.address=(void*)(uintptr_t)0x10000;
    for(unsigned i=0;i<5;++i){reset();vars[i].set=1;check(create()==0&&calls==0,"override rejected before native calls");}
    for(int phase=INITIALIZE;phase<=QUERY;++phase){reset();fail=phase;check(create()==0,"failed native creation rejected");check(!active.token&&!active.initialized&&!active.current&&!alive_display&&!alive_context&&!alive_surface,"failed creation releases all acquired resources");}
    const char* invalid[]={"llvmpipe","zink Vulkan 1.3 Liverpool MESA_RADV software","zink Vulkan 1.3 other MESA_RADV"};
    for(unsigned i=0;i<3;++i){reset();renderer=invalid[i];check(create()==0,"unaccepted renderer rejected");check(!alive_display&&!alive_context&&!alive_surface,"renderer failure cleanup");}
    for(int mode=0;mode<4;++mode){reset();if(mode==0)profile=2;if(mode==1)gl_major=2;if(mode==2)gl_error=GL_INVALID_OPERATION;if(mode==3)egl_error=EGL_BAD_ACCESS;
        check(create()==0,"real API/profile/error gate rejected");check(!alive_display&&!alive_context&&!alive_surface,"API gate failure cleanup");}
    reset();jlong token=create();check(token==0x300&&requested_platform==EGL_PLATFORM_ORBIS_MESA,"native platform/opaque context token");
    int before=calls;check(create()==0&&calls==before,"second context blocked without native calls");
    check(!destroy(token+1)&&calls==before,"foreign token rejected");
    char valid[]="glValid";Buffer name={valid,sizeof(valid)};
    check(Java_org_lwjgl_opengl_Ps4JavaGLProbe_getProcAddress(&jni,NULL,(jobject)&name)!=0,"real native function lookup");
    const char* bad_names[]={"eglValid","glBad!","glMissing","gl"};
    for(unsigned i=0;i<4;++i){name.address=(void*)bad_names[i];name.capacity=(jlong)strlen(bad_names[i])+1;check(!Java_org_lwjgl_opengl_Ps4JavaGLProbe_getProcAddress(&jni,NULL,(jobject)&name),"invalid/absent GL function rejected");}
    char unterminated[3]={'g','l','X'};name.address=unterminated;name.capacity=3;check(!Java_org_lwjgl_opengl_Ps4JavaGLProbe_getProcAddress(&jni,NULL,(jobject)&name),"bounded missing terminator rejected");
    name.address=valid;name.capacity=257;check(!Java_org_lwjgl_opengl_Ps4JavaGLProbe_getProcAddress(&jni,NULL,(jobject)&name),"oversized name buffer rejected");
    name.capacity=sizeof(valid);actual_current=EGL_NO_CONTEXT;check(!Java_org_lwjgl_opengl_Ps4JavaGLProbe_getProcAddress(&jni,NULL,(jobject)&name),"non-current owner rejected");actual_current=(EGLContext)(uintptr_t)token;
    check(destroy(token),"successful ownership release");check(!destroy(token),"double destruction rejected");
    for(int phase=UNBIND;phase<=RELEASE;++phase){reset();token=create();check(token!=0,"cleanup case starts with context");fail=phase;
        check(!destroy(token)&&active.token==(EGLContext)(uintptr_t)token,"failed cleanup retains opaque ownership token");
        before=calls;check(create()==0&&calls==before,"failed cleanup blocks new allocation");
        if(phase==UNBIND)check(active.current&&alive_surface&&alive_context&&alive_display,"unbind failure preserves all ownership");
        if(phase==DROP_SURFACE)check(!active.current&&active.surface&&active.context&&active.initialized,"surface failure preserves remaining ownership");
        if(phase==DROP_CONTEXT)check(!active.surface&&active.context&&active.initialized,"context failure preserves remaining ownership");
        if(phase==TERMINATE)check(!active.surface&&!active.context&&active.initialized,"terminate failure preserves display ownership");
        if(phase==RELEASE)check(!active.surface&&!active.context&&!active.initialized,"release failure does not resurrect destroyed resources");
        fail=0;check(destroy(token)&&!active.token&&!alive_display&&!alive_context&&!alive_surface,"same-token cleanup retry releases remaining resources");}
    reset();printf("{\"status\":\"passed_typed_egl_jni_ownership_reference\",\"checks\":%d,\"consoleTested\":false,\"hardwareRenderingVerified\":false}\n",checks);return 0;
}
