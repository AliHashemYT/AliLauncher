#pragma once
#include "input.h"
#include <orbis/Pad.h>

namespace orbiscraft {
// Launcher only: consumes the pad report already read by the frontend. It never
// opens another scePad handle and never participates in Minecraft/Controlify.
class TouchpadPointer {
 int width_=1920,height_=944,count_=0,id0_=-1,id1_=-1;
 float lastX_=0,lastY_=0,startX_=0,startY_=0,scroll_=0;
 uint64_t started_=0,lastTime_=0;
 uint32_t previous_=0,owned_=0;
 bool active_=false,tap_=false,armed_=false;
 void point(Input&,Events&,float,float,int,int);
 void button(Input&,Events&,int,bool);
 void cancel(Events&);
public:
 struct Stats {uint64_t samples=0,moves=0,taps=0,presses=0,scrolls=0,rejected=0;};
 Stats stats;
 void resolution(int x,int y);
 // Returns controller buttons handled as pointer actions, so focus navigation
 // cannot also activate the old selection. Two-finger drag scrolls the list.
 uint32_t sample(const OrbisPadData&,int readCode,uint64_t now,Input&,Events&,int outputW,int outputH,bool enabled=true);
 bool active()const{return active_;}
 int width()const{return width_;}int height()const{return height_;}
};
}
