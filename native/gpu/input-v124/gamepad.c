/* GPU input-only gamepad route, derived from the separately tested device adapter. */
#include "internal.h"
#include "device_hooks.h"
#include <errno.h>
#include <string.h>

static Ps4JavaGlfwDeviceHooks hooks;
static Ps4JavaGlfwDeviceStats stats;
static _GLFWjoystick* joystick;
static int polling;
/* Project virtual GUID describes the standardized arrays, not a USB VID/PID. */
static const char guid[]="5053344a415641000000000000000001";
static const char mapping[]="5053344a415641000000000000000001,Orbis DualShock 4,"
    "a:b0,b:b1,x:b2,y:b3,leftshoulder:b4,rightshoulder:b5,back:b6,start:b7,"
    "guide:b8,leftstick:b9,rightstick:b10,dpup:b11,dpright:b12,dpdown:b13,dpleft:b14,"
    "leftx:a0,lefty:a1,rightx:a2,righty:a3,lefttrigger:a4,righttrigger:a5,";

static void disconnect_pad(void) {
    if(!joystick)return;
    /* Clear held state before delivering the disconnect callback. */
    for(int i=0;i<15;++i)_glfwInputJoystickButton(joystick,i,GLFW_RELEASE);
    for(int i=0;i<6;++i)_glfwInputJoystickAxis(joystick,i,i<4?0.f:-1.f);
    _glfwInputJoystick(joystick,GLFW_DISCONNECTED);
    _glfwFreeJoystick(joystick);joystick=NULL;++stats.disconnections;
}
static float stick_axis(uint8_t value) {
    int delta=(int)value-128;
    if(delta>=-16 && delta<=16)return 0.f;
    return delta<0 ? (delta+16)/112.f : (delta-16)/111.f;
}
static void poll_pad_inner(void) {
    Ps4JavaPadSample pad;memset(&pad,0,sizeof(pad));++stats.pad_reads;
    int code=hooks.read_pad(hooks.context,&pad);stats.last_pad_code=code;
    if(code || !pad.connected){if(code)++stats.pad_errors;disconnect_pad();return;}
    uint64_t now=hooks.now_micros(hooks.context);
    if(now<pad.received_micros || now-pad.received_micros>250000){++stats.stale_samples;disconnect_pad();return;}
    int new_connection=0;
    if(!joystick){
        joystick=_glfwAllocJoystick("Orbis DualShock 4",guid,6,15,0);
        if(!joystick){stats.last_pad_code=ENOMEM;++stats.pad_errors;return;}
        ++stats.connections;new_connection=1;
    }
    for(int i=0;i<4;++i)_glfwInputJoystickAxis(joystick,i,stick_axis(pad.sticks[i]));
    for(int i=0;i<2;++i)_glfwInputJoystickAxis(joystick,i+4,2.f*pad.triggers[i]/255.f-1.f);
    /* Masks use the independently developed OpenOrbis ScePad button layout.
     * Touchpad supplies back; the firmware PS button has no public Pad mask. */
    static const uint32_t masks[15]={0x4000,0x2000,0x8000,0x1000,0x400,0x800,0x100000,8,0,2,4,0x10,0x20,0x40,0x80};
    for(int i=0;i<15;++i)_glfwInputJoystickButton(joystick,i,(pad.buttons&masks[i])?GLFW_PRESS:GLFW_RELEASE);
    if(new_connection)_glfwInputJoystick(joystick,GLFW_CONNECTED);
}
static void poll_pad(void){if(polling)return;polling=1;poll_pad_inner();polling=0;}
static GLFWbool init_joysticks(void){poll_pad();return GLFW_TRUE;}
static void terminate_joysticks(void){disconnect_pad();memset(&hooks,0,sizeof(hooks));}
static GLFWbool poll_joystick(_GLFWjoystick* js,int mode){(void)mode;poll_pad();return js==joystick && js->connected;}
static const char* mapping_name(void){return "Orbis";}
static void update_guid(char* value){(void)value;}
int ps4java_glfw_install_devices(const Ps4JavaGlfwDeviceHooks* value) {
    if(!_glfw.initialized || !value || !value->read_pad || !value->now_micros ||
       _glfw.platform.platformID!=GLFW_PLATFORM_NULL)return EINVAL;
    if(hooks.read_pad || value->present_rgba)return EBUSY;
    for(int i=0;i<=GLFW_JOYSTICK_LAST;++i)if(_glfw.joysticks[i].allocated)return EBUSY;
    hooks=*value;memset(&stats,0,sizeof(stats));joystick=NULL;
    _glfw.platform.getMappingName=mapping_name;_glfw.platform.updateGamepadGUID=update_guid;
    if(!glfwUpdateGamepadMappings(mapping)){memset(&hooks,0,sizeof(hooks));return EINVAL;}
    _glfw.platform.pollEvents=poll_pad;_glfw.platform.initJoysticks=init_joysticks;
    _glfw.platform.terminateJoysticks=terminate_joysticks;_glfw.platform.pollJoystick=poll_joystick;
    /* Ensure glfwTerminate calls our cleanup even if the application never
     * queries a joystick after installation. */
    poll_pad();glfwJoystickPresent(GLFW_JOYSTICK_1);
    return 0;
}
Ps4JavaGlfwDeviceStats ps4java_glfw_device_stats(void){return stats;}
