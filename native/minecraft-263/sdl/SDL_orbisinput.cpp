// AliLauncher by AliHashemYT. Native pad -> genuine SDL3 gamepad; USB HID -> SDL.
// No custom Minecraft mod, no changes to the existing GLFW controller path.
#include "SDL_internal.h"
extern "C" {
#include "events/SDL_keyboard_c.h"
#include "events/SDL_mouse_c.h"
}
#include <SDL3/SDL.h>
#include <orbis/Pad.h>
#include <orbis/UserService.h>
#include <orbis/libkernel.h>
#include <orbis/Keyboard.h>
#include <orbis/Sysmodule.h>
#include "orbis_hid_source.h"
#include "orbis_mouse_abi.h"
#include "keyboard_loader.h"
#include "input.h"
static int pad=-1,user=-1;
static SDL_Joystick *joystick;
static SDL_JoystickID id;
static Uint64 last_poll;
static orbiscraft::Input model;
static Ps4JavaHidSource hid={-1,-1};
static bool keyboard_initialized,mouse_initialized,pad_initialized,keyboard_added,mouse_added;
static Uint64 retry,pad_retry;
static Uint32 mouse_buttons;
static bool initialized;
static float last_x=640,last_y=360;
extern "C" bool AliSDL_WarpMouse(SDL_Window* window,float x,float y){
    int w=0,h=0;if(!window||!SDL_GetWindowSize(window,&w,&h)||w<1||h<1)return false;
    last_x=SDL_clamp(x,0.0f,float(w-1));last_y=SDL_clamp(y,0.0f,float(h-1));
    SDL_SendMouseMotion(SDL_GetTicksNS(),window,1,false,last_x,last_y);return true;
}
static void no_trace(const char*){}
static void open_hid(Uint64 now){
    if(now<retry)return;retry=now+2000000;
    if(hid.keyboard_handle<0){int code=0;if(!keyboard_initialized){Ps4JavaKeyboardLoader loader={};code=ps4java_glfw_load_keyboard(&loader,no_trace);if(!code)code=sceKeyboardInit();if(!code)keyboard_initialized=true;}
        if(!code)hid.keyboard_handle=sceKeyboardOpen(user,0,0,nullptr);}
    if(hid.mouse_handle<0){int code=0;if(!mouse_initialized){code=sceSysmoduleLoadModule(ORBIS_SYSMODULE_MOUSE);if(!code)code=sceMouseInit();if(!code)mouse_initialized=true;}
        if(!code){Ps4JavaMouseOpenParam p={};hid.mouse_handle=sceMouseOpen(user,0,0,&p);}}
}
static void mouse_state(SDL_Window*w,Uint64 stamp,Uint32 next){
    const Uint8 mapping[]={SDL_BUTTON_LEFT,SDL_BUTTON_RIGHT,SDL_BUTTON_MIDDLE,SDL_BUTTON_X1,SDL_BUTTON_X2};
    for(unsigned n=0;n<5;n++)if((next^mouse_buttons)&(1u<<n))SDL_SendMouseButton(stamp,w,1,mapping[n],(next&(1u<<n))!=0);
    mouse_buttons=next&31;
}
static const Uint32 buttons[]={ORBIS_PAD_BUTTON_CROSS,ORBIS_PAD_BUTTON_CIRCLE,ORBIS_PAD_BUTTON_SQUARE,ORBIS_PAD_BUTTON_TRIANGLE,
    0,0,ORBIS_PAD_BUTTON_OPTIONS,ORBIS_PAD_BUTTON_L3,ORBIS_PAD_BUTTON_R3,ORBIS_PAD_BUTTON_L1,ORBIS_PAD_BUTTON_R1,
    ORBIS_PAD_BUTTON_UP,ORBIS_PAD_BUTTON_DOWN,ORBIS_PAD_BUTTON_LEFT,ORBIS_PAD_BUTTON_RIGHT,0,0,0,0,0,ORBIS_PAD_BUTTON_TOUCH_PAD};
static_assert(SDL_GAMEPAD_BUTTON_TOUCHPAD==20 && SDL_arraysize(buttons)==21,"SDL3 touchpad is not GLFW button16");
static bool SDLCALL rumble(void*,Uint16 low,Uint16 high){if(pad<0)return false;OrbisPadVibeParam p={(Uint8)(low>>8),(Uint8)(high>>8)};return scePadSetVibration(pad,&p)==0;}
static Sint16 stick_axis(Uint8 n){return n>=128?Sint16((unsigned(n)-128)*32767/127):Sint16((int(n)-128)*256);}
static void release_pad(){
    if(joystick){for(unsigned i=0;i<SDL_arraysize(buttons);i++)SDL_SetJoystickVirtualButton(joystick,i,false);
        for(int i=0;i<6;i++)SDL_SetJoystickVirtualAxis(joystick,i,i>=4?-32768:0);
        SDL_CloseJoystick(joystick);joystick=nullptr;}
    if(id){SDL_DetachVirtualJoystick(id);id=0;}
}
static void poll_pad(){
    if(pad<0)return;OrbisPadData state={};int code=scePadReadState(pad,&state);
    if(code||!state.connected){release_pad();return;}
    if(!joystick){
        SDL_VirtualJoystickDesc desc;SDL_INIT_INTERFACE(&desc);
        desc.type=SDL_JOYSTICK_TYPE_GAMEPAD;desc.vendor_id=0x054c;desc.product_id=0x09cc;
        desc.name="DualShock 4 (native Orbis)";desc.naxes=6;desc.nbuttons=SDL_arraysize(buttons);
        desc.axis_mask=0x3f;for(unsigned n=0;n<SDL_arraysize(buttons);n++)if(buttons[n])desc.button_mask|=1u<<n;
        desc.Rumble=rumble;id=SDL_AttachVirtualJoystick(&desc);if(!id)return;joystick=SDL_OpenJoystick(id);if(!joystick){SDL_DetachVirtualJoystick(id);id=0;return;}
        // Touchpad position, LED and gyro are not advertised without new-runtime validation.
    }
    const Sint16 axes[]={stick_axis(state.leftStick.x),stick_axis(state.leftStick.y),stick_axis(state.rightStick.x),stick_axis(state.rightStick.y),
        Sint16(int(state.analogButtons.l2)*65535/255-32768),Sint16(int(state.analogButtons.r2)*65535/255-32768)};
    for(int i=0;i<6;i++)SDL_SetJoystickVirtualAxis(joystick,i,axes[i]);
    for(unsigned n=0;n<SDL_arraysize(buttons);n++)SDL_SetJoystickVirtualButton(joystick,n,(state.buttons&buttons[n])!=0);
}
extern "C" void AliSDL_PumpInput(SDL_Window *window){
    Uint64 now=sceKernelGetProcessTime();if(now-last_poll<8000)return;last_poll=now;
    if(!initialized){OrbisUserServiceInitializeParams p={};p.priority=ORBIS_KERNEL_PRIO_FIFO_LOWEST;
        sceUserServiceInitialize(&p);if(sceUserServiceGetInitialUser(&user)||user<0)return;
        if(!pad_initialized){if(scePadInit())return;pad_initialized=true;}initialized=true;}
    if(pad<0&&now>=pad_retry){pad_retry=now+2000000;pad=scePadOpen(user,0,0,nullptr);}
    poll_pad();int w=0,h=0;SDL_GetWindowSize(window,&w,&h);if(w<1||h<1)return;
    open_hid(now);Uint64 stamp=SDL_GetTicksNS();orbiscraft::Events events;
    Ps4JavaKeyboardSample keyboard={};int kc=hid.keyboard_handle<0?1:ps4java_glfw_read_orbis_keyboard(&hid,&keyboard);
    model.keyboardSample(keyboard,kc,now,ps4java_glfw_orbis_key_char,&hid,events);
    if(!kc&&!keyboard_added){SDL_AddKeyboard(1,"PS4 USB keyboard");keyboard_added=true;}
    if(kc&&keyboard_added){SDL_RemoveKeyboard(1);keyboard_added=false;}
    if(kc&&hid.keyboard_handle>=0&&sceKeyboardClose(hid.keyboard_handle)==0)hid.keyboard_handle=-1;
    for(unsigned n=0;n<events.count;n++){
        auto&e=events.items[n];
        if(e.type==orbiscraft::KeyDown||e.type==orbiscraft::KeyUp)SDL_SendKeyboardKey(stamp,1,e.key,SDL_Scancode(e.key),e.type==orbiscraft::KeyDown);
        else if(e.type==orbiscraft::Text){
            // Text events must not synthesize another key-down/up pair.
            Uint32 c=e.codepoint;char text[5]={};
            if(c&&c<0x80)text[0]=char(c);
            else if(c<0x800){text[0]=char(0xc0|(c>>6));text[1]=char(0x80|(c&63));}
            else if(c<0x10000&&(c<0xd800||c>0xdfff)){text[0]=char(0xe0|(c>>12));text[1]=char(0x80|((c>>6)&63));text[2]=char(0x80|(c&63));}
            else if(c>=0x10000&&c<=0x10ffff){text[0]=char(0xf0|(c>>18));text[1]=char(0x80|((c>>12)&63));text[2]=char(0x80|((c>>6)&63));text[3]=char(0x80|(c&63));}
            if(text[0])SDL_SendKeyboardText(text);
        }
    }
    Ps4JavaMouseBatch mouse={};int mc=hid.mouse_handle<0?1:ps4java_glfw_read_orbis_mouse(&hid,&mouse);
    if(mc){mouse_state(window,stamp,0);if(mouse_added){SDL_RemoveMouse(1);mouse_added=false;}if(hid.mouse_handle>=0&&sceMouseClose(hid.mouse_handle)==0)hid.mouse_handle=-1;return;}
    for(unsigned n=0;n<mouse.count&&n<8;n++){
        auto&m=mouse.events[n];if(!m.connected){mouse_state(window,stamp,0);continue;}
        if(!mouse_added){SDL_AddMouse(1,"PS4 USB mouse");mouse_added=true;}
        if(m.dx<-32768||m.dx>32768||m.dy<-32768||m.dy>32768)continue;
        bool relative=SDL_GetWindowRelativeMouseMode(window);
        last_x=SDL_clamp(last_x+m.dx,0.0f,float(w-1));last_y=SDL_clamp(last_y+m.dy,0.0f,float(h-1));
        // Raw deltas never clamp at a screen edge in relative camera mode.
        SDL_SendMouseMotion(stamp,window,1,relative,relative?float(m.dx):last_x,relative?float(m.dy):last_y);
        mouse_state(window,stamp,m.buttons);
        if(m.wheel||m.tilt)SDL_SendMouseWheel(stamp,window,1,float(m.tilt),float(m.wheel),SDL_MOUSEWHEEL_NORMAL);
    }
}
extern "C" void AliSDL_CloseInput(){
    if(mouse_buttons)mouse_state(SDL_GetMouseFocus(),SDL_GetTicksNS(),0);
    orbiscraft::Events events;model.release(events);
    for(unsigned n=0;n<events.count;n++){auto&e=events.items[n];if(e.type==orbiscraft::KeyUp)SDL_SendKeyboardKey(0,1,e.key,SDL_Scancode(e.key),false);}
    if(hid.keyboard_handle>=0&&sceKeyboardClose(hid.keyboard_handle)==0)hid.keyboard_handle=-1;
    if(hid.mouse_handle>=0&&sceMouseClose(hid.mouse_handle)==0)hid.mouse_handle=-1;
    release_pad();if(pad>=0){OrbisPadVibeParam p={0,0};scePadSetVibration(pad,&p);scePadClose(pad);pad=-1;}
    if(keyboard_added){SDL_RemoveKeyboard(1);keyboard_added=false;}if(mouse_added){SDL_RemoveMouse(1);mouse_added=false;}
    initialized=false;last_poll=0;retry=0;pad_retry=0;mouse_buttons=0;
}
