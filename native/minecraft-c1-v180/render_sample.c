/* Read-only render-thread extent queries, published atomically once a second.
 * Never force a GL finish, read pixels, allocate, or query from the log thread. */
#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include <EGL/egl.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
extern GLFWglproc __real_glfwGetProcAddress(const char*);
static _Atomic unsigned serial,valid,window_w,window_h,fb_w,fb_h,egl_w,egl_h;
static _Atomic int viewport[4],draw_fbo,read_fbo;
static uint64_t last;
void ps4java_render_sample(GLFWwindow* w,uint64_t now){
 if(now-last<1000000||glfwGetCurrentContext()!=w)return;last=now;
 typedef void(*GetInteger)(unsigned,int*);GetInteger get=(GetInteger)__real_glfwGetProcAddress("glGetIntegerv");
 if(!get)return;
 int ww=0,wh=0,fw=0,fh=0,vp[4]={},draw=0,read=0;EGLint ew=0,eh=0;
 glfwGetWindowSize(w,&ww,&wh);glfwGetFramebufferSize(w,&fw,&fh);
 EGLDisplay d=eglGetCurrentDisplay();EGLSurface s=eglGetCurrentSurface(EGL_DRAW);
 unsigned ok=d!=EGL_NO_DISPLAY&&s!=EGL_NO_SURFACE&&eglQuerySurface(d,s,EGL_WIDTH,&ew)&&eglQuerySurface(d,s,EGL_HEIGHT,&eh);
 get(0x0ba2,vp);get(0x8ca6,&draw);get(0x8caa,&read);
 atomic_fetch_add_explicit(&serial,1,memory_order_acq_rel);
 atomic_store(&window_w,ww);atomic_store(&window_h,wh);atomic_store(&fb_w,fw);atomic_store(&fb_h,fh);atomic_store(&egl_w,ew);atomic_store(&egl_h,eh);
 for(int i=0;i<4;i++)atomic_store(&viewport[i],vp[i]);atomic_store(&draw_fbo,draw);atomic_store(&read_fbo,read);atomic_store(&valid,ok);
 atomic_fetch_add_explicit(&serial,1,memory_order_release);
}
void ps4java_render_sample_json(FILE* f){
 unsigned a=0,b=1,ww=0,wh=0,fw=0,fh=0,ew=0,eh=0,ok=0;int vp[4]={},draw=0,read=0;
 for(int tries=0;tries<3;tries++){
  a=atomic_load_explicit(&serial,memory_order_acquire);if(a&1)continue;
  ww=atomic_load(&window_w);wh=atomic_load(&window_h);fw=atomic_load(&fb_w);fh=atomic_load(&fb_h);ew=atomic_load(&egl_w);eh=atomic_load(&egl_h);ok=atomic_load(&valid);
  for(int i=0;i<4;i++)vp[i]=atomic_load(&viewport[i]);draw=atomic_load(&draw_fbo);read=atomic_load(&read_fbo);b=atomic_load_explicit(&serial,memory_order_acquire);if(a==b)break;
 }
 fprintf(f,",\"renderExtents\":{\"snapshotConsistent\":%s,\"queryValid\":%s,\"windowWidth\":%u,\"windowHeight\":%u,\"glfwFramebufferWidth\":%u,\"glfwFramebufferHeight\":%u,\"eglSurfaceWidth\":%u,\"eglSurfaceHeight\":%u,\"viewport\":[%d,%d,%d,%d],\"drawFramebuffer\":%d,\"readFramebuffer\":%d,\"scope\":\"read_only_render_thread_sample_not_Minecraft_FBO_texture_size_or_pixel_proof\"}",a==b&&!(a&1)?"true":"false",ok?"true":"false",ww,wh,fw,fh,ew,eh,vp[0],vp[1],vp[2],vp[3],draw,read);
}
