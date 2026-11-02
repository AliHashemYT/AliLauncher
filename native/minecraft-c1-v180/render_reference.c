#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include <EGL/egl.h>
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "fps.h"
static int width=1280,height=720,queries,egl_ok=1;
static GLFWwindow* current=(GLFWwindow*)(uintptr_t)1;
int ps4java_runtime_overlay(void){return 2;}
GLFWwindow* glfwGetCurrentContext(void){return current;}
void glfwGetWindowSize(GLFWwindow* w,int* a,int* b){(void)w;*a=width;*b=height;}
void glfwGetFramebufferSize(GLFWwindow* w,int* a,int* b){glfwGetWindowSize(w,a,b);}
static void get_integer(unsigned n,int* out){++queries;if(n==0x0ba2){out[0]=out[1]=0;out[2]=width;out[3]=height;}else *out=0;}
GLFWglproc __real_glfwGetProcAddress(const char* name){return !strcmp(name,"glGetIntegerv")?(GLFWglproc)get_integer:NULL;}
EGLDisplay eglGetCurrentDisplay(void){return(EGLDisplay)(uintptr_t)1;}
EGLSurface eglGetCurrentSurface(EGLint type){assert(type==EGL_DRAW);return(EGLSurface)(uintptr_t)1;}
EGLBoolean eglQuerySurface(EGLDisplay d,EGLSurface s,EGLint attr,EGLint* out){assert(d&&s);if(!egl_ok)return EGL_FALSE;assert(attr==EGL_WIDTH||attr==EGL_HEIGHT);*out=attr==EGL_WIDTH?width:height;return EGL_TRUE;}
extern void ps4java_render_sample(GLFWwindow*,uint64_t);
extern void ps4java_render_sample_json(FILE*);
static char text[4096];
static const char* capture(void(*writer)(FILE*)){FILE* f=tmpfile();assert(f);writer(f);rewind(f);size_t n=fread(text,1,sizeof(text)-1,f);text[n]=0;fclose(f);return text;}
int main(void){
 GLFWwindow* w=current;
 ps4java_render_sample(w,1000000);assert(queries==3);assert(strstr(capture(ps4java_render_sample_json),"\"eglSurfaceWidth\":1280"));
 ps4java_render_sample(w,1100000);assert(queries==3);
 width=1920;height=1080;ps4java_render_sample(w,2000000);assert(queries==6);assert(strstr(capture(ps4java_render_sample_json),"\"eglSurfaceHeight\":1080"));
 current=NULL;ps4java_render_sample(w,3000000);assert(queries==6);current=w;
 egl_ok=0;ps4java_render_sample(w,3000000);assert(strstr(capture(ps4java_render_sample_json),"\"queryValid\":false"));
 ps4java_fps_resolution(1280,720);uint64_t t=1000000;ps4java_fps_frame(t);for(int i=0;i<600;i++){t+=20000;ps4java_fps_frame(t);}assert(strstr(capture(ps4java_fps_json),"\"averageTenths\":500"));
 ps4java_fps_resolution(1920,1080);assert(strstr(capture(ps4java_fps_json),"\"averageTenths\":0"));t+=10000000;ps4java_fps_frame(t);for(int i=0;i<100;i++){t+=25000;ps4java_fps_frame(t);}assert(strstr(capture(ps4java_fps_json),"\"averageTenths\":400"));
 ps4java_fps_resolution(1920,1080);assert(strstr(capture(ps4java_fps_json),"\"averageTenths\":400"));
 puts("RENDER_REFERENCE_PASS sampled_queries_context_guard_resolution_reset_no_mixed_modes");return 0;
}
