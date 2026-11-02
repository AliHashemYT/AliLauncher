/* Actual GLFW/EGL lifecycle with supplied input and EGL; no hardware claim. */
#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include "input_lifecycle.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern int gpu_reference_main(int,char**);
static int checks,opened,closed,fail_open,fail_close,connected=1,keys,chars,moves,buttons,scrolls;
static uint64_t clock_us=1000000;
static void check(int ok,const char* why){++checks;if(!ok){fprintf(stderr,"%s\n",why);exit(1);}}
static int open_source(void* p){check(!p,"source context");++opened;return fail_open?EIO:0;}
static int close_source(void* p){check(!p&&!glfwGetCurrentContext(),"devices close after context destruction");++closed;return fail_close?EIO:0;}
static int64_t metric(void* p,int n){(void)p;return n;}
static uint64_t now(void* p){(void)p;return clock_us;}
static int pad(void* p,Ps4JavaPadSample* out){(void)p;memset(out,0,sizeof(*out));out->connected=connected;out->buttons=0x4000;memset(out->sticks,128,4);out->received_micros=clock_us;return 0;}
static int keyboard(void* p,Ps4JavaKeyboardSample* out){(void)p;memset(out,0,sizeof(*out));out->connected=connected;out->count=1;out->usages[0]=26;out->received_micros=clock_us;return 0;}
static int mouse(void* p,Ps4JavaMouseBatch* out){(void)p;memset(out,0,sizeof(*out));out->count=1;out->received_micros=clock_us;out->events[0]=(Ps4JavaMouseEvent){connected,1,3,2,1,0};return 0;}
static int unicode(void* p,uint16_t u,uint32_t m,uint32_t l,uint32_t* cp){(void)p;(void)m;(void)l;check(u==26,"real HID usage forwarded");*cp='w';return 0;}
static void key(GLFWwindow* w,int k,int s,int a,int m){(void)w;(void)s;(void)m;check(k==GLFW_KEY_W,"real GLFW key callback");if(a==GLFW_PRESS)++keys;}
static void character(GLFWwindow* w,unsigned cp){(void)w;check(cp=='w',"real GLFW Unicode callback");++chars;}
static void cursor(GLFWwindow* w,double x,double y){(void)w;check(x>=0&&y>=0,"real GLFW cursor callback");++moves;}
static void button(GLFWwindow* w,int b,int a,int m){(void)w;(void)m;check(b==GLFW_MOUSE_BUTTON_LEFT,"real GLFW mouse button");if(a==GLFW_PRESS)++buttons;}
static void scroll(GLFWwindow* w,double x,double y){(void)w;check(x==0&&y==1,"real GLFW wheel");++scrolls;}
static Ps4JavaJavaInputSource input={NULL,open_source,close_source,metric,{NULL,pad,now,NULL},{NULL,keyboard,mouse,unicode,now},0};
int main(int argc,char** argv){
    if(argc==2&&!strcmp(argv[1],"--close-failure")){
        check(!ps4java_gpu_input_configure(&input)&&glfwInit(),"failure-path real GLFW init");fail_close=1;glfwTerminate();
        check(ps4java_gpu_input_stats().quarantined&&closed==1,"failed close quarantined");
        check(!glfwInit()&&closed==1,"failed close not retried during reinit");
        check(ps4java_gpu_input_configure(&input)==EBUSY,"quarantine blocks replacement");
        puts("{\"status\":\"passed_gpu_input_close_failure_quarantine\"}");return 0;
    }
    check(!gpu_reference_main(1,argv),"unchanged GPU routing regression");
    check(ps4java_gpu_input_configure(NULL)==EINVAL,"invalid configuration rejected");
    Ps4JavaJavaInputSource bad=input;bad.devices.present_rgba=(void*)1;
    check(ps4java_gpu_input_configure(&bad)==EINVAL,"software presentation callback refused");
    check(!ps4java_gpu_input_configure(&input),"input configuration");
    check(ps4java_gpu_input_start()==EINVAL,"start before GLFW refused");
    for(int i=0;i<3;++i){
        connected=1;check(glfwInit(),"real GLFW and input initialization");
        check(glfwInit()&&opened==i+1,"duplicate GLFW init does not reopen devices");
        check(ps4java_gpu_input_configure(&input)==EBUSY,"active configuration protected");
        check(ps4java_gpu_input_stop()==EBUSY,"premature input close refused");
        glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);
        GLFWwindow* w=glfwCreateWindow(1280,720,"GPU input",NULL,NULL);check(w!=NULL,"input coexists with real EGL window");
        check(glfwGetWindowAttrib(w,GLFW_CONTEXT_CREATION_API)==GLFW_EGL_CONTEXT_API,"EGL presentation retained");
        glfwSetCursorPos(w,100,100);
        glfwSetKeyCallback(w,key);glfwSetCharCallback(w,character);glfwSetCursorPosCallback(w,cursor);glfwSetMouseButtonCallback(w,button);glfwSetScrollCallback(w,scroll);
        glfwMakeContextCurrent(w);glfwPollEvents();glfwSwapBuffers(w);
        GLFWgamepadstate gp;check(glfwJoystickIsGamepad(GLFW_JOYSTICK_1)&&glfwGetGamepadState(GLFW_JOYSTICK_1,&gp)&&gp.buttons[GLFW_GAMEPAD_BUTTON_A]==GLFW_PRESS,"mapped gamepad on GPU backend");
        check(glfwGetKey(w,GLFW_KEY_W)==GLFW_PRESS&&glfwGetMouseButton(w,GLFW_MOUSE_BUTTON_LEFT)==GLFW_PRESS,"input reaches EGL window");
        connected=0;glfwPollEvents();check(glfwGetKey(w,GLFW_KEY_W)==GLFW_RELEASE&&glfwGetMouseButton(w,GLFW_MOUSE_BUTTON_LEFT)==GLFW_RELEASE&&!glfwJoystickPresent(GLFW_JOYSTICK_1),"disconnect releases held state");
        glfwDestroyWindow(w);glfwTerminate();Ps4JavaGpuInputStats stats=ps4java_gpu_input_stats();
        check(!stats.pending_close&&!stats.active&&!stats.quarantined&&stats.starts==(unsigned)i+1&&stats.stops==stats.starts,"repeated input lifecycle closes");
        check(!stats.pad.presented_frames&&!stats.pad.presentation_errors&&stats.hid.key_events>=2,"input does not supply framebuffer");
        check(closed==opened,"all successful sessions close devices");
        glfwTerminate();check(closed==opened,"duplicate termination harmless");
    }
    if(!(keys==3&&chars==3&&moves>=3&&buttons==3&&scrolls==3))fprintf(stderr,"callbacks key=%d char=%d move=%d button=%d scroll=%d\n",keys,chars,moves,buttons,scrolls);
    check(keys==3&&chars==3&&moves>=3&&buttons==3&&scrolls==3,"all real callbacks observed across sessions");
    fail_open=1;check(!glfwInit()&&closed==opened,"partial open cleaned after GLFW termination");
    check(!ps4java_gpu_input_stats().pending_close&&!ps4java_gpu_input_stats().quarantined,"partial open does not claim resources");
    fail_open=0;check(glfwInit(),"initialization recovers from clean partial open");glfwTerminate();
    printf("{\"status\":\"passed_actual_glfw_gpu_input_lifecycle\",\"checks\":%d,\"starts\":%d,\"closed\":%d,\"consoleTested\":false}\n",checks,opened,closed);return 0;
}
