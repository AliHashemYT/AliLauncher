#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include "device_hooks.h"
#include "hid_hooks.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
static int checks,keys,chars,cursors,clicks,scrolls,last_action,last_key,last_mods;
static unsigned last_char;
static double last_x,last_y,last_sx,last_sy;
static void require(int value,const char* name){++checks;if(!value){fprintf(stderr,"FAIL %s\n",name);exit(1);}}
typedef struct {Ps4JavaKeyboardSample keyboard;Ps4JavaMouseBatch mouse;uint64_t now;int kcode,mcode,ccode;uint32_t cp;} Driver;
static int keyboard(void* ctx,Ps4JavaKeyboardSample* out){Driver* d=ctx;*out=d->keyboard;return d->kcode;}
static int mouse(void* ctx,Ps4JavaMouseBatch* out){Driver* d=ctx;*out=d->mouse;d->mouse.count=0;return d->mcode;}
static int character(void* ctx,uint16_t u,uint32_t modifiers,uint32_t locks,uint32_t* cp){Driver* d=ctx;(void)u;(void)modifiers;(void)locks;*cp=d->cp;return d->ccode;}
static uint64_t now(void* ctx){return ((Driver*)ctx)->now;}
static int pad(void* ctx,Ps4JavaPadSample* out){Driver* d=ctx;memset(out,0,sizeof(*out));out->connected=1;memset(out->sticks,128,4);out->received_micros=d->now;return 0;}
static void key(GLFWwindow* w,int k,int sc,int action,int modifiers){(void)w;(void)sc;++keys;last_key=k;last_action=action;last_mods=modifiers;}
static void text(GLFWwindow* w,unsigned cp){(void)w;++chars;last_char=cp;}
static void cursor(GLFWwindow* w,double x,double y){(void)w;++cursors;last_x=x;last_y=y;}
static void click(GLFWwindow* w,int button,int action,int modifiers){(void)w;(void)button;(void)modifiers;++clicks;last_action=action;}
static void scroll(GLFWwindow* w,double x,double y){(void)w;++scrolls;last_sx=x;last_sy=y;}
static void fresh(Driver* d){d->keyboard.received_micros=d->mouse.received_micros=d->now;}
int main(void){
    Driver d;memset(&d,0,sizeof(d));d.now=10000;d.keyboard.connected=1;d.cp='w';fresh(&d);
    Ps4JavaHidHooks hid={&d,keyboard,mouse,character,now};
    require(ps4java_glfw_install_hid(&hid)==EINVAL,"preinit rejected");
    glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);require(glfwInit(),"actual GLFW init");
    Ps4JavaGlfwDeviceHooks gamepad={&d,pad,now,NULL};require(ps4java_glfw_install_devices(&gamepad)==0,"gamepad backend install");
    require(ps4java_glfw_install_hid(NULL)==EINVAL,"missing HID hooks");
    require(ps4java_glfw_install_hid(&hid)==0,"HID install");require(ps4java_glfw_install_hid(&hid)==EBUSY,"duplicate HID install");
    glfwWindowHint(GLFW_CLIENT_API,GLFW_NO_API);
    GLFWwindow* w=glfwCreateWindow(64,32,"HID reference",NULL,NULL);require(w!=NULL,"real window");
    glfwSetKeyCallback(w,key);glfwSetCharCallback(w,text);glfwSetCursorPosCallback(w,cursor);glfwSetMouseButtonCallback(w,click);glfwSetScrollCallback(w,scroll);
    d.keyboard.count=1;d.keyboard.usages[0]=26;glfwPollEvents();
    require(glfwGetKey(w,GLFW_KEY_W)==GLFW_PRESS && keys==1 && chars==1 && last_char=='w',"W press and actual char callback");
    GLFWgamepadstate gs;require(glfwJoystickIsGamepad(0) && glfwGetGamepadState(0,&gs),"gamepad still available to Fabric");
    require(glfwGetKey(w,GLFW_KEY_SPACE)==GLFW_RELEASE,"neutral gamepad does not synthesize keyboard");
    glfwPollEvents();require(keys==1 && chars==1,"snapshot does not repeat every frame");
    d.now+=400000;fresh(&d);glfwPollEvents();require(last_action==GLFW_REPEAT && keys==2 && chars==2,"bounded key repeat");
    d.keyboard.count=0;glfwPollEvents();require(glfwGetKey(w,GLFW_KEY_W)==GLFW_RELEASE && last_action==GLFW_RELEASE,"key release");
    d.keyboard.modifiers=2;d.keyboard.count=2;d.keyboard.usages[0]=d.keyboard.usages[1]=4;d.cp='A';glfwPollEvents();
    require(glfwGetKey(w,GLFW_KEY_LEFT_SHIFT)==GLFW_PRESS && glfwGetKey(w,GLFW_KEY_A)==GLFW_PRESS,"modifier and A state");
    require(last_key==GLFW_KEY_A && (last_mods&GLFW_MOD_SHIFT) && last_char=='A',"shift character and modifiers");
    int oldchars=chars;glfwPollEvents();require(chars==oldchars,"duplicate usage deduplicated");
    d.keyboard.count=0;d.keyboard.modifiers=0;glfwPollEvents();
    d.keyboard.count=1;d.keyboard.usages[0]=6;d.keyboard.modifiers=1;d.cp='c';oldchars=chars;glfwPollEvents();
    require(glfwGetKey(w,GLFW_KEY_C)==GLFW_PRESS && (last_mods&GLFW_MOD_CONTROL) && chars==oldchars,"Ctrl shortcut emits no text");
    d.kcode=EIO;glfwPollEvents();require(glfwGetKey(w,GLFW_KEY_C)==GLFW_RELEASE && glfwGetKey(w,GLFW_KEY_LEFT_CONTROL)==GLFW_RELEASE,"keyboard failure releases held keys");d.kcode=0;
    d.keyboard.modifiers=0;d.keyboard.usages[0]=4;d.cp=0xd800;oldchars=chars;glfwPollEvents();require(chars==oldchars,"invalid Unicode rejected");
    d.keyboard.usages[0]=7;d.cp=0x1f642;glfwPollEvents();require(last_char==0x1f642,"full Unicode codepoint");
    d.keyboard.count=33;glfwPollEvents();require(glfwGetKey(w,GLFW_KEY_D)==GLFW_RELEASE,"oversized key snapshot rejected");
    d.keyboard.count=1;d.keyboard.usages[0]=1;glfwPollEvents();require(glfwGetKey(w,GLFW_KEY_D)==GLFW_RELEASE,"HID rollover releases held state");
    d.keyboard.count=0;glfwPollEvents();
    glfwSetCursorPos(w,0,0);
    d.mouse.count=2;d.mouse.events[0]=(Ps4JavaMouseEvent){1,1,3,4,0,0};d.mouse.events[1]=(Ps4JavaMouseEvent){1,0,0,0,1,-1};
    oldchars=clicks;glfwPollEvents();require(clicks==oldchars+2 && glfwGetMouseButton(w,0)==GLFW_RELEASE,"ordered mouse click and release within batch");
    require(cursors>=1 && last_x==3 && last_y==4 && scrolls==1 && last_sx==-1 && last_sy==1,"relative pointer and both scroll axes");
    d.mouse.count=1;d.mouse.events[0]=(Ps4JavaMouseEvent){1,0,32767,32767,0,0};glfwPollEvents();require(last_x==63 && last_y==31,"visible cursor clamps to window");
    glfwSetInputMode(w,GLFW_CURSOR,GLFW_CURSOR_DISABLED);d.mouse.count=1;d.mouse.events[0]=(Ps4JavaMouseEvent){1,0,100,70,0,0};glfwPollEvents();
    require(last_x>63 && last_y>31,"captured pointer preserves unbounded relative look");
    d.mouse.count=1;d.mouse.events[0]=(Ps4JavaMouseEvent){1,1,0,0,0,0};glfwPollEvents();require(glfwGetMouseButton(w,0)==GLFW_PRESS,"held mouse");
    d.mcode=EIO;glfwPollEvents();require(glfwGetMouseButton(w,0)==GLFW_RELEASE,"mouse error releases buttons");d.mcode=0;
    d.mouse.count=1;d.mouse.events[0]=(Ps4JavaMouseEvent){1,1,0,0,0,0};glfwPollEvents();
    d.mouse.count=1;d.mouse.events[0]=(Ps4JavaMouseEvent){0,1,0,0,0,0};glfwPollEvents();require(glfwGetMouseButton(w,0)==GLFW_RELEASE,"mouse unplug releases buttons");
    d.mouse.count=9;glfwPollEvents();require(glfwGetMouseButton(w,0)==GLFW_RELEASE,"oversized mouse queue rejected");
    d.keyboard.count=1;d.keyboard.usages[0]=26;d.keyboard.received_micros=d.now-250001;glfwPollEvents();require(glfwGetKey(w,GLFW_KEY_W)==GLFW_RELEASE,"stale keyboard rejected");fresh(&d);
    d.keyboard.usages[0]=4;d.cp='a';glfwPollEvents();require(glfwGetKey(w,GLFW_KEY_A)==GLFW_PRESS,"keyboard recovered");
    glfwDestroyWindow(w);glfwPollEvents();require(glfwJoystickPresent(0),"destroyed window ignored while gamepad remains");
    Ps4JavaHidStats stats=ps4java_glfw_hid_stats();require(stats.movement_mask==11 && stats.mouse_press_mask==1 && stats.stale_samples>=1,"proof counters");
    require(ps4java_glfw_hid_key(40)==GLFW_KEY_ENTER && ps4java_glfw_hid_key(82)==GLFW_KEY_UP && ps4java_glfw_hid_key(89)==GLFW_KEY_KP_1 && ps4java_glfw_hid_key(104)==GLFW_KEY_F13 && ps4java_glfw_hid_key(65535)==GLFW_KEY_UNKNOWN,"special HID translations");
    glfwTerminate();require(glfwInit(),"reinit");require(ps4java_glfw_install_hid(&hid)==0,"reinstall HID after termination");glfwTerminate();
    printf("GLFW_HID_REFERENCE_PASS checks=%d physicalUSB=0\n",checks);return 0;
}
