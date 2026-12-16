// AliLauncher - created and maintained by AliHashemYT.
// Runs the PS4 SDL_orbisinput.cpp on this PC against the real Windows SDL3 joystick/gamepad code with a fake
// pad, and records the key and mouse events it would send. INPUT_SOURCE is the file under test.
#include <stdio.h>
#include <string>
#define SDL_GetWindowSize fake_GetWindowSize
#define SDL_GetWindowRelativeMouseMode fake_GetRelative
#define SDL_GetMouseFocus fake_GetMouseFocus
#include INPUT_SOURCE
#undef SDL_GetWindowSize
#undef SDL_GetWindowRelativeMouseMode
#undef SDL_GetMouseFocus
static OrbisPadData g;static bool relative_mode;static std::string sent;static Uint64 clock_us=1000000;static int vibration=-1;
extern "C" {
bool fake_GetWindowSize(SDL_Window*,int*w,int*h){if(w)*w=1920;if(h)*h=1080;return true;}
bool fake_GetRelative(SDL_Window*){return relative_mode;}
SDL_Window* fake_GetMouseFocus(){return nullptr;}
void SDL_AddKeyboard(SDL_KeyboardID,const char*){} void SDL_RemoveKeyboard(SDL_KeyboardID){sent+="kbgone ";}
bool SDL_SendKeyboardKey(Uint64,SDL_KeyboardID,int code,SDL_Scancode,bool d){char b[32];snprintf(b,32,"k%d%c ",code,d?'+':'-');sent+=b;return true;}
void SDL_SendKeyboardText(const char*){} void SDL_AddMouse(SDL_MouseID,const char*){} void SDL_RemoveMouse(SDL_MouseID){}
void SDL_SendMouseMotion(Uint64,SDL_Window*,SDL_MouseID,bool,float,float){sent+="move ";}
void SDL_SendMouseButton(Uint64,SDL_Window*,SDL_MouseID,Uint8 n,bool d){char b[32];snprintf(b,32,"m%d%c ",n,d?'+':'-');sent+=b;}
void SDL_SendMouseWheel(Uint64,SDL_Window*,SDL_MouseID,float,float,SDL_MouseWheelDirection){sent+="wheel ";}
int ps4java_glfw_load_keyboard(Ps4JavaKeyboardLoader*,void(*)(const char*)){return -1;}
int ps4java_glfw_read_orbis_keyboard(void*,Ps4JavaKeyboardSample*){return 1;} int ps4java_glfw_read_orbis_mouse(void*,Ps4JavaMouseBatch*){return 1;}
int ps4java_glfw_orbis_key_char(void*,uint16_t,uint32_t,uint32_t,uint32_t*){return 0;}
uint64_t fake_time(){return clock_us+=10000;}
int fake_read(int,OrbisPadData*s){*s=g;return 0;}
int fake_vibe(int,const OrbisPadVibeParam*p){vibration=p->lgMotor*256+p->smMotor;return 0;}
}
static int fails,checks;
static void ok(bool c,const char*w){checks++;if(!c)fails++;printf("%s %s\n",c?"ok":"FAIL",w);}
static void pump(int n=1){while(n--){AliSDL_PumpInput(nullptr);SDL_UpdateJoysticks();SDL_Event e;while(SDL_PollEvent(&e)){}}}
static void neutral(){g=OrbisPadData{};g.connected=1;g.leftStick.x=g.leftStick.y=g.rightStick.x=g.rightStick.y=128;}
int main(){
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS,"1");
    neutral();pump(3);ok(id==0,"no SDL gamepad is attached before the joystick subsystem runs");
    g.buttons=ORBIS_PAD_BUTTON_DOWN;pump();ok(sent=="k81+ ","today's controls: D-pad down sends the Down key");
    g.buttons=0;pump();sent.clear();
    ok(SDL_InitSubSystem(SDL_INIT_GAMEPAD),"gamepad subsystem");pump(2);
    ok(id!=0&&SDL_IsGamepad(id),"the pad appears as an SDL gamepad");
    SDL_Gamepad*p=SDL_OpenGamepad(id);ok(p!=nullptr,"gamepad opens");
    ok(SDL_GetGamepadType(p)==SDL_GAMEPAD_TYPE_PS4,"type is PS4");
    const struct{Uint32 raw;SDL_GamepadButton b;}rows[]={{ORBIS_PAD_BUTTON_CROSS,SDL_GAMEPAD_BUTTON_SOUTH},{ORBIS_PAD_BUTTON_CIRCLE,SDL_GAMEPAD_BUTTON_EAST},{ORBIS_PAD_BUTTON_SQUARE,SDL_GAMEPAD_BUTTON_WEST},{ORBIS_PAD_BUTTON_TRIANGLE,SDL_GAMEPAD_BUTTON_NORTH},{ORBIS_PAD_BUTTON_OPTIONS,SDL_GAMEPAD_BUTTON_START},{ORBIS_PAD_BUTTON_L3,SDL_GAMEPAD_BUTTON_LEFT_STICK},{ORBIS_PAD_BUTTON_R3,SDL_GAMEPAD_BUTTON_RIGHT_STICK},{ORBIS_PAD_BUTTON_L1,SDL_GAMEPAD_BUTTON_LEFT_SHOULDER},{ORBIS_PAD_BUTTON_R1,SDL_GAMEPAD_BUTTON_RIGHT_SHOULDER},{ORBIS_PAD_BUTTON_UP,SDL_GAMEPAD_BUTTON_DPAD_UP},{ORBIS_PAD_BUTTON_DOWN,SDL_GAMEPAD_BUTTON_DPAD_DOWN},{ORBIS_PAD_BUTTON_LEFT,SDL_GAMEPAD_BUTTON_DPAD_LEFT},{ORBIS_PAD_BUTTON_RIGHT,SDL_GAMEPAD_BUTTON_DPAD_RIGHT},{ORBIS_PAD_BUTTON_TOUCH_PAD,SDL_GAMEPAD_BUTTON_TOUCHPAD}};
    int right=0;for(auto&r:rows){g.buttons=r.raw;pump();int down=0;bool self=false;for(int b=0;b<SDL_GAMEPAD_BUTTON_COUNT;b++)if(SDL_GetGamepadButton(p,(SDL_GamepadButton)b)){down++;if(b==r.b)self=true;else printf("   button %d arrives as %d\n",r.b,b);}if(down==1&&self)right++;g.buttons=0;pump();}
    printf("   %d of 14 buttons correct\n",right);ok(right==14,"every pad button arrives as itself");
    g.leftStick.x=255;g.rightStick.y=0;g.analogButtons.l2=255;pump();
    ok(SDL_GetGamepadAxis(p,SDL_GAMEPAD_AXIS_LEFTX)==32767&&SDL_GetGamepadAxis(p,SDL_GAMEPAD_AXIS_RIGHTY)==-32768&&SDL_GetGamepadAxis(p,SDL_GAMEPAD_AXIS_LEFT_TRIGGER)==32767&&SDL_GetGamepadAxis(p,SDL_GAMEPAD_AXIS_RIGHT_TRIGGER)==0,"sticks and triggers");
    neutral();pump(3);SDL_RumbleGamepad(p,0xffff,0x8000,100);ok(vibration==255*256+128,"rumble reaches the pad");
    ok(SDL_GetHint("ALILAUNCHER_PAD_HANDOVER")!=nullptr,"the handover is announced");
    g.buttons=ORBIS_PAD_BUTTON_CROSS;relative_mode=true;neutral();pump(3);g.buttons=ORBIS_PAD_BUTTON_CROSS;sent.clear();pump();ok(sent=="k44+ ","in game: Cross holds Space");
    SDL_SetHint("ALILAUNCHER_PAD_OWNER","1");sent.clear();pump();ok(sent=="k44- ","handover releases the held key and keeps the devices");
    sent.clear();g.buttons=ORBIS_PAD_BUTTON_DOWN|ORBIS_PAD_BUTTON_R1;g.rightStick.x=255;g.analogButtons.r2=255;pump(5);
    ok(sent.empty(),"while Controlify has the pad no key or mouse event is sent");
    ok(SDL_GetGamepadButton(p,SDL_GAMEPAD_BUTTON_DPAD_DOWN),"the gamepad itself keeps working");
    SDL_SetHint("ALILAUNCHER_PAD_OWNER","0");pump(2);ok(sent.empty(),"handing back waits for the buttons to be released");
    neutral();pump(2);g.buttons=ORBIS_PAD_BUTTON_CROSS;pump();ok(sent=="k44+ ","then today's controls are back");
    g.connected=0;sent.clear();pump();ok(id==0&&sent.find("k44- ")!=std::string::npos&&sent.find("kbgone")!=std::string::npos,"unplugging removes the gamepad and the devices");
    neutral();pump(2);ok(id!=0,"plugging in attaches it again");
    AliSDL_CloseInput();ok(id==0,"close detaches it");
    SDL_Quit();printf("PAD_INPUT_TEST %s checks=%d failed=%d\n",fails?"FAILED":"ok",checks,fails);return fails?1:0;
}
