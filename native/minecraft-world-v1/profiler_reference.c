#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include <GL/glcorearb.h>
#include <stdint.h>
#include <errno.h>
#include <string.h>
#include <assert.h>
#include <stdio.h>
#include "profiler.h"
#include "logging_policy.h"
extern GLFWglproc __wrap_glfwGetProcAddress(const char*);
extern int __wrap_fsync(int);
static int active=1,executed;static uint64_t clock_us=1;
unsigned long long ps4java_mc_now_us(void){clock_us+=100;return clock_us;}
int ps4java_mc_invoked(void){return active;}
int __real_fsync(int fd){assert(fd==17);errno=EINTR;return -1;}
static void APIENTRY draw(GLenum m,GLsizei n,GLenum t,const void* p){assert(m==4&&n==15&&t==0x1405&&p==(void*)(uintptr_t)0x123456789ULL);++executed;errno=71;}
static void APIENTRY arrays(GLenum m,GLint first,GLsizei n){assert(m==4&&first==8&&n==15);++executed;}
static void APIENTRY base(GLenum m,GLsizei n,GLenum t,const void* p,GLint b){draw(m,n,t,p);assert(b==-7);}
static void APIENTRY range(GLenum m,GLuint a,GLuint b,GLsizei n,GLenum t,const void* p){draw(m,n,t,p);assert(a==8&&b==99);}
static void APIENTRY image(GLenum t,GLint l,GLint i,GLsizei w,GLsizei h,GLint b,GLenum f,GLenum k,const void* p){assert(t==3553&&l==2&&i==0x8058&&w==8&&h==9&&b==0&&f==0x1908&&k==0x1401&&p==(void*)(uintptr_t)0x123456789ULL);++executed;}
static void APIENTRY sub(GLenum t,GLint l,GLint x,GLint y,GLsizei w,GLsizei h,GLenum f,GLenum k,const void* p){assert(t==3553&&l==2&&x==3&&y==4&&w==8&&h==9&&f==0x1908&&k==0x1401&&p==(void*)(uintptr_t)0x123456789ULL);++executed;}
static void APIENTRY buffer(GLenum t,GLsizeiptr n,const void* p,GLenum u){assert(t==34962&&n==INT64_C(0x123456789)&&p==(void*)(uintptr_t)0x123456789ULL&&u==35044);++executed;}
static void APIENTRY buffer_sub(GLenum t,GLintptr o,GLsizeiptr n,const void* p){assert(t==34962&&o==INT64_C(0x223456789)&&n==INT64_C(0x123456789)&&p==(void*)(uintptr_t)0x123456789ULL);++executed;}
static void APIENTRY sync_call(void){++executed;}
static void APIENTRY blit(GLint a,GLint b,GLint c,GLint d,GLint e,GLint f,GLint g,GLint h,GLbitfield m,GLenum k){assert(a==1&&b==2&&c==3&&d==4&&e==5&&f==6&&g==7&&h==8&&m==0x4000&&k==0x2600);++executed;}
static void APIENTRY clear(GLbitfield m){assert(m==0x4000);++executed;}
GLFWglproc __real_glfwGetProcAddress(const char* n){
 if(!n||!strcmp(n,"absent"))return 0;
 #define MAP(name,fun) if(!strcmp(n,name))return (GLFWglproc)fun;
 MAP("glDrawElements",draw) MAP("glDrawArrays",arrays) MAP("glDrawElementsBaseVertex",base) MAP("glDrawRangeElements",range) MAP("glTexImage2D",image) MAP("glTexSubImage2D",sub) MAP("glBufferData",buffer) MAP("glBufferSubData",buffer_sub) MAP("glFinish",sync_call) MAP("glFlush",sync_call) MAP("glBlitFramebuffer",blit) MAP("glClear",clear)
 return (GLFWglproc)sync_call;
}
int main(void){
 #define GET(name,type) ((type)__wrap_glfwGetProcAddress(name))
 const void* p=(void*)(uintptr_t)0x123456789ULL;
 GET("glDrawElements",PFNGLDRAWELEMENTSPROC)(4,15,0x1405,p);assert(errno==71);
 GET("glDrawArrays",PFNGLDRAWARRAYSPROC)(4,8,15);GET("glDrawElementsBaseVertex",PFNGLDRAWELEMENTSBASEVERTEXPROC)(4,15,0x1405,p,-7);GET("glDrawRangeElements",PFNGLDRAWRANGEELEMENTSPROC)(4,8,99,15,0x1405,p);
 GET("glTexImage2D",PFNGLTEXIMAGE2DPROC)(3553,2,0x8058,8,9,0,0x1908,0x1401,p);GET("glTexSubImage2D",PFNGLTEXSUBIMAGE2DPROC)(3553,2,3,4,8,9,0x1908,0x1401,p);
 GET("glBufferData",PFNGLBUFFERDATAPROC)(34962,INT64_C(0x123456789),p,35044);GET("glBufferSubData",PFNGLBUFFERSUBDATAPROC)(34962,INT64_C(0x223456789),INT64_C(0x123456789),p);
 GET("glFinish",PFNGLFINISHPROC)();GET("glFlush",PFNGLFLUSHPROC)();GET("glBlitFramebuffer",PFNGLBLITFRAMEBUFFERPROC)(1,2,3,4,5,6,7,8,0x4000,0x2600);GET("glClear",PFNGLCLEARPROC)(0x4000);assert(executed==12);
 assert(!__wrap_glfwGetProcAddress(0)&&!__wrap_glfwGetProcAddress("absent"));assert(__wrap_glfwGetProcAddress("other")==__real_glfwGetProcAddress("other"));
 active=0;assert(__wrap_glfwGetProcAddress("glDrawElements")==__real_glfwGetProcAddress("glDrawElements"));active=1;assert(__wrap_fsync(17)==-1&&errno==EINTR);
 assert(ps4java_game_trace_classification("after-sceGnmAreSubmitsAllowed",1)==0);assert(ps4java_game_trace_classification("after-sceGnmAreSubmitsAllowed",0)==EACCES);assert(ps4java_game_trace_classification("genuine-error",12)==12);
 assert(!ps4java_game_trace_sync("success",0,1));assert(ps4java_game_trace_sync("failure",5,1));assert(ps4java_game_trace_sync("shell-exit-request",0,1));assert(ps4java_game_trace_sync("success",0,0));
 ps4java_profile_cursor_result(1,15);ps4java_profile_cursor_result(0,0);ps4java_profile_cursor_result(1,-5);fputs("{\"reference\":true",stdout);ps4java_profile_json(stdout);puts("}");return 0;
}
