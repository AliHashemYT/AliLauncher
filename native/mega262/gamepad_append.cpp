/* AliLauncher by AliHashemYT. Included after the genuine Orbis SDL input. 2.62: frame-timed motion. */
#include "gamepad_policy.h"
static ali263pad::Policy vanilla_pad;
static Uint64 vanilla_stamp,vanilla_frame;
static bool vanilla_devices;
static void vanilla_events(SDL_Window* window,const ali263pad::State& state,bool relative,float seconds){
    if(state.connected&&!vanilla_devices){SDL_AddKeyboard(2,"DualShock 4 Vanilla bindings");SDL_AddMouse(2,"DualShock 4 pointer");vanilla_devices=true;}
    int pw=0,ph=0;float scale=window&&SDL_GetWindowSize(window,&pw,&ph)&&ph>0?float(ph)/1080.0f:1.0f;
    ali263pad::Events events;vanilla_pad.sample(state,relative,seconds,scale,events);Uint64 stamp=SDL_GetTicksNS();
    for(unsigned n=0;n<events.count;n++){const auto&e=events.rows[n];
        if(e.kind==ali263pad::Key)SDL_SendKeyboardKey(stamp,2,e.code,SDL_Scancode(e.code),e.down);
        else if(e.kind==ali263pad::Mouse)SDL_SendMouseButton(stamp,window,2,Uint8(e.code),e.down);
        else if(e.kind==ali263pad::Wheel)SDL_SendMouseWheel(stamp,window,2,e.x,e.y,SDL_MOUSEWHEEL_NORMAL);
        else if(e.kind==ali263pad::Motion){int w=0,h=0;if(!window||!SDL_GetWindowSize(window,&w,&h)||w<1||h<1)continue;last_x=SDL_clamp(last_x+e.x,0.0f,float(w-1));last_y=SDL_clamp(last_y+e.y,0.0f,float(h-1));SDL_SendMouseMotion(stamp,window,2,relative,relative?e.x:last_x,relative?e.y:last_y);}
    }
    if(!state.connected&&vanilla_devices){SDL_RemoveKeyboard(2);SDL_RemoveMouse(2);vanilla_devices=false;}
}
extern "C" void AliSDL_PumpInput(SDL_Window* window){
    AliSDL_PumpInputRaw263(window);
    // Every pump (once per frame) integrates motion over the real time since the previous pump, using
    // the newest pad state; a frame without a new pad poll still moves smoothly.
    Uint64 now=SDL_GetTicksNS();
    float seconds=vanilla_frame?float(now-vanilla_frame)/1000000000.0f:0.0f;vanilla_frame=now;vanilla_stamp=last_poll;
    const auto&p=vanilla_state;uint32_t b=0;
    const uint32_t raw[]={ORBIS_PAD_BUTTON_CROSS,ORBIS_PAD_BUTTON_CIRCLE,ORBIS_PAD_BUTTON_SQUARE,ORBIS_PAD_BUTTON_TRIANGLE,ORBIS_PAD_BUTTON_OPTIONS,ORBIS_PAD_BUTTON_R1,ORBIS_PAD_BUTTON_L1,ORBIS_PAD_BUTTON_UP,ORBIS_PAD_BUTTON_DOWN,ORBIS_PAD_BUTTON_LEFT,ORBIS_PAD_BUTTON_RIGHT};
    for(unsigned i=0;i<11;i++)if(p.buttons&raw[i])b|=1u<<i;
    ali263pad::State state={vanilla_connected,b,p.leftStick.x,p.leftStick.y,p.rightStick.x,p.rightStick.y,p.analogButtons.l2,p.analogButtons.r2};
    vanilla_events(window,state,SDL_GetWindowRelativeMouseMode(window),seconds);
}
extern "C" void AliSDL_CloseInput(){
    ali263pad::State none={false,0,128,128,128,128,0,0};vanilla_events(SDL_GetMouseFocus(),none,false,0);vanilla_stamp=0;vanilla_frame=0;AliSDL_CloseInputRaw263();
}
