/* Original USB HID-to-GLFW adapter. Controller data stays in the gamepad API. */
#include "internal.h"
#include "hid_hooks.h"
#include <errno.h>
#include <string.h>
static Ps4JavaHidHooks hooks;
static Ps4JavaHidStats stats;
static void (*base_poll)(void),(*base_terminate)(void);
static _GLFWwindow* owner;
static uint8_t held[256],mouse_buttons;
static uint64_t repeats[256];
static int polling,mods;
int ps4java_glfw_hid_key(uint16_t u){
    if(u>=4 && u<=29)return GLFW_KEY_A+u-4;
    if(u>=30 && u<=38)return GLFW_KEY_1+u-30;
    if(u==39)return GLFW_KEY_0;
    if(u>=58 && u<=69)return GLFW_KEY_F1+u-58;
    if(u>=104 && u<=115)return GLFW_KEY_F13+u-104;
    if(u>=89 && u<=97)return GLFW_KEY_KP_1+u-89;
    static const struct {uint16_t usage;int key;} map[]={
        {40,GLFW_KEY_ENTER},{41,GLFW_KEY_ESCAPE},{42,GLFW_KEY_BACKSPACE},{43,GLFW_KEY_TAB},{44,GLFW_KEY_SPACE},
        {45,GLFW_KEY_MINUS},{46,GLFW_KEY_EQUAL},{47,GLFW_KEY_LEFT_BRACKET},{48,GLFW_KEY_RIGHT_BRACKET},
        {49,GLFW_KEY_BACKSLASH},{50,GLFW_KEY_WORLD_1},{51,GLFW_KEY_SEMICOLON},{52,GLFW_KEY_APOSTROPHE},
        {53,GLFW_KEY_GRAVE_ACCENT},{54,GLFW_KEY_COMMA},{55,GLFW_KEY_PERIOD},{56,GLFW_KEY_SLASH},
        {57,GLFW_KEY_CAPS_LOCK},{70,GLFW_KEY_PRINT_SCREEN},{71,GLFW_KEY_SCROLL_LOCK},{72,GLFW_KEY_PAUSE},
        {73,GLFW_KEY_INSERT},{74,GLFW_KEY_HOME},{75,GLFW_KEY_PAGE_UP},{76,GLFW_KEY_DELETE},{77,GLFW_KEY_END},
        {78,GLFW_KEY_PAGE_DOWN},{79,GLFW_KEY_RIGHT},{80,GLFW_KEY_LEFT},{81,GLFW_KEY_DOWN},{82,GLFW_KEY_UP},
        {83,GLFW_KEY_NUM_LOCK},{84,GLFW_KEY_KP_DIVIDE},{85,GLFW_KEY_KP_MULTIPLY},{86,GLFW_KEY_KP_SUBTRACT},
        {87,GLFW_KEY_KP_ADD},{88,GLFW_KEY_KP_ENTER},{98,GLFW_KEY_KP_0},{99,GLFW_KEY_KP_DECIMAL},
        {100,GLFW_KEY_WORLD_2},{101,GLFW_KEY_MENU},{103,GLFW_KEY_KP_EQUAL},
        {224,GLFW_KEY_LEFT_CONTROL},{225,GLFW_KEY_LEFT_SHIFT},{226,GLFW_KEY_LEFT_ALT},{227,GLFW_KEY_LEFT_SUPER},
        {228,GLFW_KEY_RIGHT_CONTROL},{229,GLFW_KEY_RIGHT_SHIFT},{230,GLFW_KEY_RIGHT_ALT},{231,GLFW_KEY_RIGHT_SUPER}};
    for(unsigned i=0;i<sizeof(map)/sizeof(map[0]);++i)if(map[i].usage==u)return map[i].key;
    return GLFW_KEY_UNKNOWN;
}
static int live(_GLFWwindow* w){for(_GLFWwindow* p=_glfw.windowListHead;p;p=p->next)if(p==w)return 1;return 0;}
static void release_keys(void){
    if(owner && live(owner))for(unsigned u=0;u<256;++u)if(held[u]){
        _glfwInputKey(owner,ps4java_glfw_hid_key(u),u,GLFW_RELEASE,0);++stats.key_events;
    }
    memset(held,0,sizeof(held));memset(repeats,0,sizeof(repeats));mods=0;
}
static void release_mouse(void){
    if(owner && live(owner))for(int b=0;b<5;++b)if(mouse_buttons&(1u<<b)){
        _glfwInputMouseClick(owner,b,GLFW_RELEASE,0);++stats.mouse_events;
    }
    mouse_buttons=0;
}
static int sample_fresh(uint64_t now,uint64_t stamp){return stamp<=now && now-stamp<=250000;}
static uint32_t native_mods,native_locks;
static void emit_character(uint16_t usage){
    if(!hooks.key_to_unicode || (mods&(GLFW_MOD_CONTROL|GLFW_MOD_ALT|GLFW_MOD_SUPER)) || usage>=224)return;
    uint32_t cp=0;stats.last_character_code=hooks.key_to_unicode(hooks.context,usage,native_mods,native_locks,&cp);
    if(stats.last_character_code){++stats.character_errors;return;}
    if(cp>=32 && cp<=0x10ffff && !(cp>=0xd800 && cp<=0xdfff)){
        _glfwInputChar(owner,cp,mods,GLFW_TRUE);++stats.character_events;
    }
}
static void poll_keyboard(uint64_t now){
    Ps4JavaKeyboardSample sample;memset(&sample,0,sizeof(sample));++stats.keyboard_reads;
    int code=hooks.read_keyboard(hooks.context,&sample);stats.last_keyboard_code=code;
    now=hooks.now_micros(hooks.context);
    if(code || !sample.connected || sample.count>32 || sample.modifiers>255 || sample.locks>7){
        if(code || sample.count>32 || sample.modifiers>255 || sample.locks>7)++stats.keyboard_errors;
        release_keys();return;
    }
    if(!sample_fresh(now,sample.received_micros)){++stats.stale_samples;release_keys();return;}
    uint8_t current[256]={0};
    for(unsigned i=0;i<sample.count;++i){unsigned u=sample.usages[i];
        if(u>=1 && u<=3){++stats.keyboard_errors;release_keys();return;} /* HID rollover/error report */
        if(u<256 && ps4java_glfw_hid_key(u)!=GLFW_KEY_UNKNOWN)current[u]=1;
    }
    for(unsigned bit=0;bit<8;++bit)if(sample.modifiers&(1u<<bit))current[224+bit]=1;
    mods=0;native_mods=sample.modifiers;native_locks=sample.locks;
    if(sample.modifiers&0x11)mods|=GLFW_MOD_CONTROL;if(sample.modifiers&0x22)mods|=GLFW_MOD_SHIFT;
    if(sample.modifiers&0x44)mods|=GLFW_MOD_ALT;if(sample.modifiers&0x88)mods|=GLFW_MOD_SUPER;
    if(sample.locks&1)mods|=GLFW_MOD_NUM_LOCK;if(sample.locks&2)mods|=GLFW_MOD_CAPS_LOCK;
    for(unsigned phase=0;phase<2;++phase)for(unsigned u=phase?0:224;u<(phase?224:232);++u){
        if(current[u]!=held[u]){
            int press=current[u];held[u]=current[u];repeats[u]=press?now+400000:0;
            _glfwInputKey(owner,ps4java_glfw_hid_key(u),u,press?GLFW_PRESS:GLFW_RELEASE,mods);++stats.key_events;
            if(press){emit_character(u);if(u==26)stats.movement_mask|=1;if(u==4)stats.movement_mask|=2;if(u==22)stats.movement_mask|=4;if(u==7)stats.movement_mask|=8;}
        }else if(current[u] && u<224 && repeats[u] && now>=repeats[u]){
            /* GLFW derives REPEAT from a PRESS for an already-held key. */
            repeats[u]=now+33000;_glfwInputKey(owner,ps4java_glfw_hid_key(u),u,GLFW_PRESS,mods);
            ++stats.key_events;emit_character(u);
        }
    }
}
static void poll_mouse(uint64_t now){
    Ps4JavaMouseBatch batch;memset(&batch,0,sizeof(batch));++stats.mouse_reads;
    int code=hooks.read_mouse(hooks.context,&batch);stats.last_mouse_code=code;
    now=hooks.now_micros(hooks.context);
    if(code || batch.count>8){++stats.mouse_errors;release_mouse();return;}
    if(!sample_fresh(now,batch.received_micros)){++stats.stale_samples;release_mouse();return;}
    for(unsigned i=0;i<batch.count;++i){
        Ps4JavaMouseEvent* event=&batch.events[i];
        if(!event->connected){release_mouse();continue;}
        if(event->buttons>31 || event->dx < -32768 || event->dx>32767 || event->dy < -32768 || event->dy>32767 ||
           event->wheel < -128 || event->wheel>127 || event->tilt < -128 || event->tilt>127){++stats.mouse_errors;release_mouse();continue;}
        double x,y;glfwGetCursorPos((GLFWwindow*)owner,&x,&y);x+=event->dx;y+=event->dy;
        if(owner->cursorMode!=GLFW_CURSOR_DISABLED){
            int w,h;_glfw.platform.getWindowSize(owner,&w,&h);
            if(x<0)x=0;if(y<0)y=0;if(x>w-1)x=w-1;if(y>h-1)y=h-1;
        }
        if(event->dx || event->dy){_glfw.platform.setCursorPos(owner,x,y);_glfwInputCursorPos(owner,x,y);++stats.mouse_events;}
        /* USB primary/secondary/middle slots match GLFW left/right/middle. */
        for(int b=0;b<5;++b)if((mouse_buttons^event->buttons)&(1u<<b)){
            int press=(event->buttons&(1u<<b))!=0;_glfwInputMouseClick(owner,b,press?GLFW_PRESS:GLFW_RELEASE,mods);++stats.mouse_events;
            if(press)stats.mouse_press_mask|=1u<<b;
        }
        mouse_buttons=(uint8_t)event->buttons;
        if(event->wheel || event->tilt){_glfwInputScroll(owner,event->tilt,event->wheel);++stats.scroll_events;}
    }
}
static void poll_hid(void){
    if(polling)return;polling=1;base_poll();
    _GLFWwindow* focus=NULL;
    for(_GLFWwindow* w=_glfw.windowListHead;w;w=w->next)if(_glfw.platform.windowFocused(w)){focus=w;break;}
    if(owner!=focus){release_keys();release_mouse();owner=focus;}
    if(owner){uint64_t now=hooks.now_micros(hooks.context);poll_keyboard(now);poll_mouse(now);}
    polling=0;
}
static void terminate_hid(void){
    release_keys();release_mouse();owner=NULL;memset(&hooks,0,sizeof(hooks));
    void (*terminate)(void)=base_terminate;base_poll=base_terminate=NULL;if(terminate)terminate();
}
int ps4java_glfw_install_hid(const Ps4JavaHidHooks* value){
    if(!_glfw.initialized || !value || !value->read_keyboard || !value->read_mouse || !value->now_micros ||
       _glfw.platform.platformID!=GLFW_PLATFORM_NULL)return EINVAL;
    if(base_poll)return EBUSY;
    hooks=*value;memset(&stats,0,sizeof(stats));memset(held,0,sizeof(held));memset(repeats,0,sizeof(repeats));
    owner=NULL;mouse_buttons=0;mods=0;polling=0;
    base_poll=_glfw.platform.pollEvents;base_terminate=_glfw.platform.terminate;
    _glfw.platform.pollEvents=poll_hid;_glfw.platform.terminate=terminate_hid;return 0;
}
Ps4JavaHidStats ps4java_glfw_hid_stats(void){return stats;}
