#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include <GL/glcorearb.h>
#include <stdatomic.h>
#include <stdint.h>
#include <errno.h>
#include <string.h>
#include "profiler.h"
extern unsigned long long ps4java_mc_now_us(void);
extern int ps4java_mc_invoked(void);
extern int __real_fsync(int);
extern GLFWglproc __real_glfwGetProcAddress(const char*);
static _Atomic uint64_t calls[PS4J_PROFILE_COUNT],micros[PS4J_PROFILE_COUNT],cursor_drawn,cursor_skipped,cursor_failures;
uint64_t ps4java_profile_clock(void){return ps4java_mc_now_us();}
void ps4java_profile_add(unsigned kind,uint64_t elapsed){if(kind>=PS4J_PROFILE_COUNT)return;atomic_fetch_add(&calls[kind],1);atomic_fetch_add(&micros[kind],elapsed);}
void ps4java_profile_cursor_result(int visible,int result){if(result<0)atomic_fetch_add(&cursor_failures,1);else if(visible&&result>0)atomic_fetch_add(&cursor_drawn,1);else atomic_fetch_add(&cursor_skipped,1);}
void ps4java_profile_json(FILE* f){
 static const char* names[]={"swap","pollIncludingJavaCallbacks","drawApi","uploadApi","syncApi","cursor","trace","fsyncAllIncludingGameFiles"};
 fputs(",\"profileCpuWallCalls\":{\"scope\":\"cumulative_call_wall_time_includes_waits_overlapping_categories_not_gpu_busy\"",f);
 for(unsigned i=0;i<PS4J_PROFILE_COUNT;++i)fprintf(f,",\"%s\":{\"calls\":%llu,\"microseconds\":%llu}",names[i],(unsigned long long)atomic_load(&calls[i]),(unsigned long long)atomic_load(&micros[i]));
 fprintf(f,",\"cursorFramesDrawn\":%llu,\"cursorFramesSkipped\":%llu,\"cursorFailures\":%llu}",(unsigned long long)atomic_load(&cursor_drawn),(unsigned long long)atomic_load(&cursor_skipped),(unsigned long long)atomic_load(&cursor_failures));
}
int __wrap_fsync(int fd){int active=ps4java_mc_invoked();uint64_t begun=active?ps4java_profile_clock():0;int result=__real_fsync(fd),saved=errno;if(active)ps4java_profile_add(PS4J_FSYNC,ps4java_profile_clock()-begun);errno=saved;return result;}
#define PROFILE_BEGIN uint64_t begun=ps4java_profile_clock()
#define PROFILE_END(kind) do{int saved=errno;ps4java_profile_add(kind,ps4java_profile_clock()-begun);errno=saved;}while(0)
static PFNGLDRAWELEMENTSPROC draw_elements;
static void APIENTRY prof_draw_elements(GLenum m,GLsizei n,GLenum t,const void* p){PROFILE_BEGIN;draw_elements(m,n,t,p);PROFILE_END(PS4J_DRAW_API);}
static PFNGLDRAWARRAYSPROC draw_arrays;
static void APIENTRY prof_draw_arrays(GLenum m,GLint first,GLsizei n){PROFILE_BEGIN;draw_arrays(m,first,n);PROFILE_END(PS4J_DRAW_API);}
static PFNGLDRAWELEMENTSBASEVERTEXPROC draw_base;
static void APIENTRY prof_draw_base(GLenum m,GLsizei n,GLenum t,const void* p,GLint b){PROFILE_BEGIN;draw_base(m,n,t,p,b);PROFILE_END(PS4J_DRAW_API);}
static PFNGLDRAWRANGEELEMENTSPROC draw_range;
static void APIENTRY prof_draw_range(GLenum m,GLuint a,GLuint b,GLsizei n,GLenum t,const void* p){PROFILE_BEGIN;draw_range(m,a,b,n,t,p);PROFILE_END(PS4J_DRAW_API);}
static PFNGLTEXIMAGE2DPROC tex_image;
static void APIENTRY prof_tex_image(GLenum t,GLint l,GLint i,GLsizei w,GLsizei h,GLint b,GLenum f,GLenum k,const void* p){PROFILE_BEGIN;tex_image(t,l,i,w,h,b,f,k,p);PROFILE_END(PS4J_UPLOAD_API);}
static PFNGLTEXSUBIMAGE2DPROC tex_sub;
static void APIENTRY prof_tex_sub(GLenum t,GLint l,GLint x,GLint y,GLsizei w,GLsizei h,GLenum f,GLenum k,const void* p){PROFILE_BEGIN;tex_sub(t,l,x,y,w,h,f,k,p);PROFILE_END(PS4J_UPLOAD_API);}
static PFNGLBUFFERDATAPROC buffer_data;
static void APIENTRY prof_buffer_data(GLenum t,GLsizeiptr n,const void* p,GLenum u){PROFILE_BEGIN;buffer_data(t,n,p,u);PROFILE_END(PS4J_UPLOAD_API);}
static PFNGLBUFFERSUBDATAPROC buffer_sub;
static void APIENTRY prof_buffer_sub(GLenum t,GLintptr o,GLsizeiptr n,const void* p){PROFILE_BEGIN;buffer_sub(t,o,n,p);PROFILE_END(PS4J_UPLOAD_API);}
static PFNGLFINISHPROC finish;
static void APIENTRY prof_finish(void){PROFILE_BEGIN;finish();PROFILE_END(PS4J_SYNC_API);}
static PFNGLFLUSHPROC flush;
static void APIENTRY prof_flush(void){PROFILE_BEGIN;flush();PROFILE_END(PS4J_SYNC_API);}
static PFNGLBLITFRAMEBUFFERPROC blit;
static void APIENTRY prof_blit(GLint a,GLint b,GLint c,GLint d,GLint e,GLint f,GLint g,GLint h,GLbitfield m,GLenum k){PROFILE_BEGIN;blit(a,b,c,d,e,f,g,h,m,k);PROFILE_END(PS4J_DRAW_API);}
static PFNGLCLEARPROC clear;
static void APIENTRY prof_clear(GLbitfield m){PROFILE_BEGIN;clear(m);PROFILE_END(PS4J_DRAW_API);}
GLFWglproc __wrap_glfwGetProcAddress(const char* name){
 GLFWglproc p=__real_glfwGetProcAddress(name);if(!p||!name||!ps4java_mc_invoked())return p;
 #define SELECT(symbol,slot,type,wrapper) if(!strcmp(name,symbol)){slot=(type)p;return (GLFWglproc)wrapper;}
 SELECT("glDrawElements",draw_elements,PFNGLDRAWELEMENTSPROC,prof_draw_elements)
 SELECT("glDrawArrays",draw_arrays,PFNGLDRAWARRAYSPROC,prof_draw_arrays)
 SELECT("glDrawElementsBaseVertex",draw_base,PFNGLDRAWELEMENTSBASEVERTEXPROC,prof_draw_base)
 SELECT("glDrawRangeElements",draw_range,PFNGLDRAWRANGEELEMENTSPROC,prof_draw_range)
 SELECT("glTexImage2D",tex_image,PFNGLTEXIMAGE2DPROC,prof_tex_image)
 SELECT("glTexSubImage2D",tex_sub,PFNGLTEXSUBIMAGE2DPROC,prof_tex_sub)
 SELECT("glBufferData",buffer_data,PFNGLBUFFERDATAPROC,prof_buffer_data)
 SELECT("glBufferSubData",buffer_sub,PFNGLBUFFERSUBDATAPROC,prof_buffer_sub)
 SELECT("glFinish",finish,PFNGLFINISHPROC,prof_finish)
 SELECT("glFlush",flush,PFNGLFLUSHPROC,prof_flush)
 SELECT("glBlitFramebuffer",blit,PFNGLBLITFRAMEBUFFERPROC,prof_blit)
 SELECT("glClear",clear,PFNGLCLEARPROC,prof_clear)
 return p;
}
