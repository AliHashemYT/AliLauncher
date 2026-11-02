#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include <errno.h>
#include <string.h>
#include "cursor.h"
#include "fps.h"
#include "profiler.h"
#include "../minecraft-interactive-v1/session_policy.h"
extern void __real_glfwSwapBuffers(GLFWwindow*);
extern void __real_glfwPollEvents(void);
extern GLFWglproc __real_glfwGetProcAddress(const char*);
extern int ps4java_mc_invoked(void);
extern void ps4java_session_input_snapshot(void);
extern void ps4java_display_tick(void);
extern void ps4java_render_sample(GLFWwindow*,uint64_t);
extern void ps4java_transition_swap_begin(void);
extern void ps4java_transition_swap_end(void);
extern void ps4java_transition_input(void);
extern void __real__glfwInputKey(GLFWwindow*,int,int,int,int);
extern void __real__glfwInputMouseClick(GLFWwindow*,int,int,int);
void __wrap__glfwInputKey(GLFWwindow* w,int key,int sc,int action,int mods){if(action==GLFW_PRESS)ps4java_transition_input();__real__glfwInputKey(w,key,sc,action,mods);}
void __wrap__glfwInputMouseClick(GLFWwindow* w,int button,int action,int mods){if(action==GLFW_PRESS)ps4java_transition_input();__real__glfwInputMouseClick(w,button,action,mods);}
static Ps4JavaCursorGl cursor;static int initialized;
static int draw_cursor(GLFWwindow* window){
 int mode=glfwGetInputMode(window,GLFW_CURSOR),visible=mode==GLFW_CURSOR_NORMAL&&glfwGetWindowAttrib(window,GLFW_FOCUSED)&&glfwGetWindowAttrib(window,GLFW_VISIBLE);

 if(glfwGetCurrentContext()!=window)return -1;
 if(!initialized){const char* names[]={"glGetIntegerv","glGetFloatv","glGetBooleanv","glIsEnabled","glEnable","glDisable","glBindFramebuffer","glDrawBuffer","glColorMask","glClearColor","glScissor","glClear"};GLFWglproc p[12];for(unsigned i=0;i<12;++i)p[i]=__real_glfwGetProcAddress(names[i]);_Static_assert(sizeof(p)==sizeof(cursor),"cursor table ABI");memcpy(&cursor,p,sizeof(cursor));initialized=1;}
 int w,h,fw,fh;double x,y;glfwGetWindowSize(window,&w,&h);glfwGetFramebufferSize(window,&fw,&fh);glfwGetCursorPos(window,&x,&y);
 ps4java_fps_resolution(fw,fh);ps4java_render_sample(window,ps4java_profile_clock());
 ps4java_fps_toggle(glfwGetKey(window,GLFW_KEY_F7)==GLFW_PRESS);ps4java_fps_draw(&cursor,fw,fh);
 int result=ps4java_cursor_draw(&cursor,w,h,fw,fh,x,y,visible);ps4java_profile_cursor_result(visible,result);return result;
}
void __wrap_glfwSwapBuffers(GLFWwindow* window){
 int active=ps4java_mc_invoked(),saved=errno;
 if(active){uint64_t start=ps4java_profile_clock();draw_cursor(window);ps4java_profile_add(PS4J_CURSOR,ps4java_profile_clock()-start);}errno=saved;
 uint64_t start=active?ps4java_profile_clock():0;if(active)ps4java_transition_swap_begin();__real_glfwSwapBuffers(window);if(active)ps4java_transition_swap_end();saved=errno;ps4java_display_tick();
 if(active){uint64_t now=ps4java_profile_clock();ps4java_profile_add(PS4J_SWAP,now-start);ps4java_session_frame(now);ps4java_fps_frame(now);}errno=saved;
}
void __wrap_glfwPollEvents(void){
 int active=ps4java_mc_invoked();uint64_t start=active?ps4java_profile_clock():0;__real_glfwPollEvents();int saved=errno;ps4java_display_tick();
 if(active){uint64_t now=ps4java_profile_clock();ps4java_profile_add(PS4J_POLL_CALLBACKS,now-start);ps4java_session_poll(now);ps4java_session_input_snapshot();}errno=saved;
}
