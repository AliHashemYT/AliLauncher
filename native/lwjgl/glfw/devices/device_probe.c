#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include <GL/osmesa.h>
#include "device_hooks.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <math.h>
static int checks,connections,disconnections;
static void require(int value,const char* name){++checks;if(!value){fprintf(stderr,"FAIL %s\n",name);exit(1);}}
typedef struct {Ps4JavaPadSample sample;uint64_t now;int read_code,present_code;unsigned frames;uint32_t display[32];} Driver;
static int read_pad(void* context,Ps4JavaPadSample* out){Driver* d=context;*out=d->sample;return d->read_code;}
static uint64_t now(void* context){return ((Driver*)context)->now;}
static int present(void* context,const uint8_t* pixels,size_t bytes,int w,int h){
    Driver* d=context;++d->frames;
    if(d->present_code)return d->present_code;
    return ps4java_glfw_blit_rgba(pixels,bytes,w,h,d->display,32,8,4,8);
}
static void connection(int id,int event){
    require(id==GLFW_JOYSTICK_1,"joystick id");GLFWgamepadstate state;
    if(event==GLFW_CONNECTED){++connections;require(glfwGetGamepadState(id,&state),"reentrant connected callback reads coherent gamepad");}
    else{++disconnections;require(!glfwGetGamepadState(id,&state),"reentrant disconnected callback has no active gamepad");}
}
int main(void){
    Driver d;memset(&d,0,sizeof(d));d.sample.connected=1;d.now=d.sample.received_micros=100000;
    memset(d.sample.sticks,128,4);Ps4JavaGlfwDeviceHooks hooks={&d,read_pad,now,present};
    require(ps4java_glfw_install_devices(&hooks)==EINVAL,"preinit rejected");
    glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);require(glfwInit(),"init");
    glfwSetJoystickCallback(connection);
    require(ps4java_glfw_install_devices(NULL)==EINVAL,"missing hooks rejected");
    require(ps4java_glfw_install_devices(&hooks)==0,"install hooks");
    require(ps4java_glfw_install_devices(&hooks)==EBUSY,"duplicate install rejected");
    require(glfwJoystickIsGamepad(GLFW_JOYSTICK_1),"real GLFW gamepad mapping");
    require(connections==1 && disconnections==0,"connection callback");
    GLFWgamepadstate state;require(glfwGetGamepadState(0,&state),"get gamepad");
    for(int i=0;i<4;++i)require(state.axes[i]==0.f,"neutral sticks");
    require(state.axes[4]==-1.f && state.axes[5]==-1.f,"neutral triggers");
    static const unsigned masks[15]={0x4000,0x2000,0x8000,0x1000,0x400,0x800,0x100000,8,0,2,4,0x10,0x20,0x40,0x80};
    for(int i=0;i<15;++i){
        d.sample.buttons=masks[i];require(glfwGetGamepadState(0,&state),"button poll");
        for(int j=0;j<15;++j)require(state.buttons[j]==((i==j && masks[i])?GLFW_PRESS:GLFW_RELEASE),"isolated button mapping");
    }
    d.sample.buttons=0;
    for(int raw=0;raw<256;++raw){
        memset(d.sample.sticks,raw,4);d.sample.triggers[0]=d.sample.triggers[1]=raw;
        require(glfwGetGamepadState(0,&state),"axis poll");
        for(int j=0;j<6;++j)require(isfinite(state.axes[j])&&state.axes[j]>=-1.f&&state.axes[j]<=1.f,"axis range");
        if(raw>=112 && raw<=144)require(state.axes[0]==0.f,"deadzone");
        if(raw==0)require(state.axes[0]==-1.f && state.axes[4]==-1.f,"lower axis endpoint");
        if(raw==255)require(state.axes[0]==1.f && state.axes[4]==1.f,"upper axis endpoint");
    }
    d.now=350001;glfwPollEvents();require(!glfwJoystickPresent(0) && disconnections==1,"stale input disconnects");
    d.sample.received_micros=d.now+1;glfwPollEvents();require(!glfwJoystickPresent(0),"future input rejected");
    d.sample.received_micros=d.now;glfwPollEvents();require(glfwJoystickPresent(0) && connections==2,"input recovers");
    d.read_code=EIO;glfwPollEvents();require(!glfwJoystickPresent(0) && disconnections==2,"read error disconnects");
    d.read_code=0;d.sample.connected=0;glfwPollEvents();require(!glfwJoystickPresent(0),"disconnected pad rejected");
    d.sample.connected=1;glfwPollEvents();require(glfwJoystickPresent(0) && connections==3,"reconnect");
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);
    glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);glfwWindowHint(GLFW_CONTEXT_CREATION_API,GLFW_OSMESA_CONTEXT_API);
    GLFWwindow* window=glfwCreateWindow(4,2,"device reference",NULL,NULL);require(window!=NULL,"window");glfwMakeContextCurrent(window);
    typedef void (APIENTRY *ClearColor)(float,float,float,float);typedef void (APIENTRY *Clear)(unsigned);
    typedef void (APIENTRY *Finish)(void);
    ClearColor color=(ClearColor)glfwGetProcAddress("glClearColor");Clear clear=(Clear)glfwGetProcAddress("glClear");Finish finish=(Finish)glfwGetProcAddress("glFinish");
    require(color && clear && finish,"actual GL functions");color(1,0,0,1);clear(GL_COLOR_BUFFER_BIT);glfwSwapBuffers(window);
    require(d.frames==1 && ps4java_glfw_device_stats().presented_frames==1,"swap reaches consumer");
    for(int i=0;i<32;++i)require(d.display[i]==0xffff0000,"actual red pixels");
    d.present_code=EIO;glfwSwapBuffers(window);require(ps4java_glfw_device_stats().presentation_errors==1 && ps4java_glfw_device_stats().last_present_code==EIO,"presentation error recorded");
    glfwMakeContextCurrent(NULL);glfwSwapBuffers(window);
    require(ps4java_glfw_device_stats().presentation_errors==2 && d.frames==2,"swap without current context rejected before consumer");
    glfwMakeContextCurrent(window);
    uint8_t rgba[]={255,0,0,255,0,255,0,255,0,0,255,255,255,255,255,255};
    uint32_t target[10];for(int i=0;i<10;++i)target[i]=0x12345678;
    require(ps4java_glfw_blit_rgba(rgba,16,2,2,target+1,8,2,2,3)==0,"pitched copy");
    require(target[0]==0x12345678 && target[9]==0x12345678 && target[3]==0x12345678 && target[6]==0x12345678,"copy canaries and padding");
    require(target[1]==0xff0000ff && target[2]==0xffffffff && target[4]==0xffff0000 && target[5]==0xff00ff00,"origin and channel order");
    for(int i=0;i<10;++i)target[i]=0x12345678;
    require(ps4java_glfw_blit_rgba(rgba,15,2,2,target,10,2,2,3)==EINVAL,"short source rejected");
    require(ps4java_glfw_blit_rgba(rgba,16,2,2,target,5,2,2,3)==EINVAL,"short destination rejected");
    require(ps4java_glfw_blit_rgba(rgba,16,2,2,target,10,2,2,1)==EINVAL,"short pitch rejected");
    require(ps4java_glfw_blit_rgba(rgba,16,2,2,(uint32_t*)rgba,4,2,2,2)==EINVAL,"overlap rejected");
    for(int i=0;i<10;++i)require(target[i]==0x12345678,"invalid copy leaves destination untouched");
    Ps4JavaGlfwDeviceStats stats=ps4java_glfw_device_stats();require(stats.stale_samples>=2 && stats.pad_errors>=1,"device errors counted");
    glfwMakeContextCurrent(NULL);glfwDestroyWindow(window);glfwTerminate();
    require(disconnections==2 && ps4java_glfw_device_stats().disconnections==3,"terminate releases state without callbacks after shutdown");
    require(glfwInit(),"reinit");require(ps4java_glfw_install_devices(&hooks)==0,"reinstall after termination");glfwTerminate();
    printf("GLFW_DEVICES_PASS checks=%d physicalPad=0 videoOut=0\n",checks);return 0;
}
