/* Native USB input diagnostic. No Minecraft or Java input proof is claimed. */
#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include "input_console.h"
#include "device_hooks.h"
#include "hid_hooks.h"
#include "orbis_hid_source.h"
#include "orbis_pad_source.h"
#include "orbis_mouse_abi.h"
#include "keyboard_loader.h"
#include <orbis/Keyboard.h>
#include <orbis/Sysmodule.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
namespace {
struct Host {
    Ps4JavaHidSource hid{-1,-1};int pad=-1;
    int keyboard_module=-1,mouse_module=-1,keyboard_init=-1,mouse_init=-1,glfw_code=-1,device_code=-1,hid_code=-1;
    int keyboard_close=-1,mouse_close=-1;
    int keyboard_open=-1,mouse_open=-1;
    Ps4JavaKeyboardLoader keyboard_loader{-1,-1,-1,-1};
    GLFWwindow* window=nullptr;unsigned actions=0,key_callbacks=0,char_callbacks=0,pointer_callbacks=0,button_callbacks=0,scroll_callbacks=0;
    bool initialized=false,gamepad_seen=false;double x=640,y=360;
} host;
int keyboard(void*,Ps4JavaKeyboardSample* out){return ps4java_glfw_read_orbis_keyboard(&host.hid,out);}
int mouse(void*,Ps4JavaMouseBatch* out){return ps4java_glfw_read_orbis_mouse(&host.hid,out);}
int character(void*,uint16_t usage,uint32_t mods,uint32_t locks,uint32_t* out){return ps4java_glfw_orbis_key_char(&host.hid,usage,mods,locks,out);}
int pad(void*,Ps4JavaPadSample* out){return ps4java_glfw_read_orbis_pad(&host.pad,out);}
void key(GLFWwindow*,int k,int,int action,int){
    ++host.key_callbacks;if(action!=GLFW_PRESS)return;
    if(k==GLFW_KEY_ESCAPE)host.actions|=PS4JAVA_INPUT_EXIT;
    if(k==GLFW_KEY_F5)host.actions|=PS4JAVA_INPUT_EXPORT;
    if(k==GLFW_KEY_F1)host.actions|=PS4JAVA_INPUT_PAGE;
}
void text(GLFWwindow*,unsigned){++host.char_callbacks;}
void cursor(GLFWwindow*,double x,double y){++host.pointer_callbacks;host.x=x;host.y=y;}
void button(GLFWwindow*,int,int,int){++host.button_callbacks;}
void scroll(GLFWwindow*,double,double){++host.scroll_callbacks;}
}
extern "C" int ps4java_input_console_start(int user,int pad_handle,void (*trace)(const char*)){
    if(host.initialized)return EBUSY;
    host=Host{};host.pad=pad_handle;
    if(trace)trace("USB keyboard module load");host.keyboard_module=ps4java_glfw_load_keyboard(&host.keyboard_loader,trace);
    if(trace)trace("USB mouse module load");host.mouse_module=sceSysmoduleLoadModule(ORBIS_SYSMODULE_MOUSE);
    if(host.keyboard_module>=0){if(trace)trace("USB sceKeyboardInit");host.keyboard_init=sceKeyboardInit();
        if(host.keyboard_init>=0){if(trace)trace("USB sceKeyboardOpen");host.keyboard_open=host.hid.keyboard_handle=sceKeyboardOpen(user,0,0,nullptr);}}
    if(host.mouse_module>=0){if(trace)trace("USB sceMouseInit");host.mouse_init=sceMouseInit();
        if(host.mouse_init>=0){Ps4JavaMouseOpenParam param{};if(trace)trace("USB sceMouseOpen");host.mouse_open=host.hid.mouse_handle=sceMouseOpen(user,0,0,&param);}}
    if(trace)trace("native GLFW USB input window begin");
    glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);host.glfw_code=glfwInit()?0:EIO;
    if(host.glfw_code)return host.glfw_code;
    host.initialized=true;
    Ps4JavaGlfwDeviceHooks devices{nullptr,pad,ps4java_glfw_orbis_now,nullptr};host.device_code=ps4java_glfw_install_devices(&devices);
    Ps4JavaHidHooks hid{nullptr,keyboard,mouse,character,ps4java_glfw_orbis_now};host.hid_code=ps4java_glfw_install_hid(&hid);
    if(host.device_code || host.hid_code)return host.device_code?host.device_code:host.hid_code;
    glfwDefaultWindowHints();glfwWindowHint(GLFW_CLIENT_API,GLFW_NO_API);
    host.window=glfwCreateWindow(1280,720,"PS4 Java USB input",nullptr,nullptr);if(!host.window)return EIO;
    glfwSetKeyCallback(host.window,key);glfwSetCharCallback(host.window,text);glfwSetCursorPosCallback(host.window,cursor);
    glfwSetMouseButtonCallback(host.window,button);glfwSetScrollCallback(host.window,scroll);
    glfwSetCursorPos(host.window,host.x,host.y);
    if(trace)trace("native GLFW USB input window ready");return 0;
}
extern "C" unsigned ps4java_input_console_poll(void){
    if(host.window){glfwPollEvents();GLFWgamepadstate state{};
        if(glfwJoystickIsGamepad(GLFW_JOYSTICK_1) && glfwGetGamepadState(GLFW_JOYSTICK_1,&state))host.gamepad_seen=true;}
    unsigned actions=host.actions;host.actions=0;return actions;
}
extern "C" void ps4java_input_console_pointer(double* x,double* y){if(x)*x=host.x;if(y)*y=host.y;}
extern "C" int ps4java_input_console_json(char* output,size_t capacity){
    if(!output || !capacity)return EINVAL;output[0]=0;
    Ps4JavaHidStats stats=ps4java_glfw_hid_stats();
    int n=snprintf(output,capacity,
        "{\"keyboardPublicModuleCode\":%d,\"keyboardKernelHandle\":%d,\"keyboardKernelStartCode\":%d,"
        "\"keyboardModuleCode\":%d,\"mouseModuleCode\":%d,\"keyboardInitCode\":%d,\"mouseInitCode\":%d,"
        "\"keyboardHandle\":%d,\"mouseHandle\":%d,\"glfwCode\":%d,\"deviceHookCode\":%d,\"hidHookCode\":%d,"
        "\"keyboardReadCode\":%d,\"mouseReadCode\":%d,\"characterCode\":%d,\"keyCallbacks\":%u,\"charCallbacks\":%u,"
        "\"pointerCallbacks\":%u,\"buttonCallbacks\":%u,\"scrollCallbacks\":%u,\"movementMask\":%u,\"mousePressMask\":%u,"
        "\"keyboardErrors\":%u,\"mouseErrors\":%u,\"staleSamples\":%u,\"gamepadRecognized\":%s,"
        "\"physicalWasdObserved\":%s,\"physicalMouseObserved\":%s,\"javaInputVerified\":false,\"nativePlay\":false}",
        host.keyboard_loader.public_code,host.keyboard_loader.kernel_handle,host.keyboard_loader.start_code,
        host.keyboard_module,host.mouse_module,host.keyboard_init,host.mouse_init,host.keyboard_open,host.mouse_open,
        host.glfw_code,host.device_code,host.hid_code,stats.last_keyboard_code,stats.last_mouse_code,stats.last_character_code,
        host.key_callbacks,host.char_callbacks,host.pointer_callbacks,host.button_callbacks,host.scroll_callbacks,
        stats.movement_mask,stats.mouse_press_mask,stats.keyboard_errors,stats.mouse_errors,stats.stale_samples,
        host.gamepad_seen?"true":"false",stats.movement_mask==15 && stats.last_keyboard_code==0?"true":"false",
        host.pointer_callbacks && (stats.mouse_press_mask&3)==3 && host.scroll_callbacks && stats.last_mouse_code==0?"true":"false");
    if(n<0 || (size_t)n>=capacity){output[0]=0;return ERANGE;}return 0;
}
extern "C" void ps4java_input_console_stop(void){
    if(host.window){glfwDestroyWindow(host.window);host.window=nullptr;}
    if(host.initialized){glfwTerminate();host.initialized=false;}
    if(host.hid.keyboard_handle>=0){host.keyboard_close=sceKeyboardClose(host.hid.keyboard_handle);host.hid.keyboard_handle=-1;}
    if(host.hid.mouse_handle>=0){host.mouse_close=sceMouseClose(host.hid.mouse_handle);host.hid.mouse_handle=-1;}
}
