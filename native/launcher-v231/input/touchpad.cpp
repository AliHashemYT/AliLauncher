// AliLauncher — by AliHashemYT. Native DS4 pointer adapter, not a game mod.
#include "touchpad.h"
#include <algorithm>
#include <math.h>
namespace orbiscraft {
static const uint32_t CLICK=0x100000,CROSS=0x4000,SQUARE=0x8000,CIRCLE=0x2000,DIRECTIONS=0xf0;
void TouchpadPointer::resolution(int x,int y){if(x>=256&&x<=8192&&y>=256&&y<=8192){width_=x;height_=y;}}
void TouchpadPointer::point(Input&input,Events&events,float x,float y,int w,int h){unsigned before=events.count;input.absolute(x*w/1280.f,y*h/720.f,events);if(events.count>before)events.items[events.count-1].device=Controller;}
void TouchpadPointer::button(Input&input,Events&events,int which,bool down){Event e;e.type=down?PointerDown:PointerUp;e.button=which;e.device=Controller;e.x=input.x();e.y=input.y();events.push(e);if(down)owned_|=1U<<which;else owned_&=~(1U<<which);}
void TouchpadPointer::cancel(Events&events){if(owned_){Event e;e.type=PointerCancel;events.push(e);}owned_=0;count_=0;id0_=id1_=-1;tap_=false;scroll_=0;}
uint32_t TouchpadPointer::sample(const OrbisPadData&p,int code,uint64_t now,Input&input,Events&events,int ow,int oh,bool enabled){
 stats.samples++;uint32_t buttons=!code&&p.connected?p.buttons:0;
 if(code||!p.connected||!enabled){cancel(events);active_=false;armed_=false;previous_=buttons;lastTime_=now;return 0;}
 if(!armed_){previous_=buttons;lastTime_=now;if(!(buttons&(CLICK|CROSS|SQUARE|CIRCLE))&&!p.touch.fingers)armed_=true;return 0;}
 uint32_t rising=buttons&~previous_;float elapsed=lastTime_&&now>=lastTime_?std::min(0.04f,float(now-lastTime_)/1000000.f):0;lastTime_=now;
 int count=p.touch.fingers;bool valid=count<=2;for(int n=0;valid&&n<count;n++)valid=p.touch.touch[n].x<width_&&p.touch.touch[n].y<height_&&(p.touch.touch[n].finger&0x80)==0;
 if(!valid){stats.rejected++;cancel(events);previous_=buttons;return active_?(CLICK|CROSS|SQUARE|CIRCLE):CLICK;}
 if(count==2&&p.touch.touch[0].finger==p.touch.touch[1].finger){stats.rejected++;cancel(events);previous_=buttons;return active_?(CLICK|CROSS|SQUARE|CIRCLE):CLICK;}
 if(buttons&DIRECTIONS){cancel(events);active_=false;previous_=buttons;return CLICK;}
 if(rising&CLICK)active_=true;
 if(count>0){
  int first=0,second=1;if(count==2&&p.touch.touch[0].finger>p.touch.touch[1].finger){first=1;second=0;}
  const auto&a=p.touch.touch[first];int id=a.finger;float x=a.x,y=a.y;int other=-1;
  if(count==2){const auto&b=p.touch.touch[second];x=(x+b.x)*.5f;y=(y+b.y)*.5f;other=b.finger;}
  active_=true;
  if(count_!=count||id0_!=id||id1_!=other){
   lastX_=startX_=x;lastY_=startY_=y;started_=now;scroll_=0;tap_=count==1&&!owned_&&!(buttons&(CLICK|CROSS|SQUARE));
   // Adding a second finger must not leave a text drag or button held.
   if(count==2&&owned_){Event e;e.type=PointerCancel;events.push(e);owned_=0;}
  }else if(count==1){
   float dx=(x-lastX_)*1320.f/width_,dy=(y-lastY_)*720.f/height_;
   // Ignore a corrupt discontinuity rather than teleporting across the UI.
   if(fabsf(x-lastX_)>width_*.55f||fabsf(y-lastY_)>height_*.55f){tap_=false;stats.rejected++;}
   else if(dx||dy){point(input,events,input.x()+dx,input.y()+dy,ow,oh);stats.moves++;}
   if(fabsf(x-startX_)*1280/width_>10||fabsf(y-startY_)*720/height_>10)tap_=false;
  }else{
   tap_=false;scroll_+=(y-lastY_)*720.f/height_;int lines=int(scroll_/28.f);
   if(lines){lines=std::max(-8,std::min(8,lines));Event e;e.type=Scroll;e.wheel=-lines;e.x=input.x();e.y=input.y();events.push(e);scroll_-=lines*28;stats.scrolls++;}
  }
  lastX_=x;lastY_=y;count_=count;id0_=id;id1_=other;
 }else if(count_){
  if(count_==1&&tap_&&now>=started_&&now-started_<=260000&&!owned_&&!(buttons&(CLICK|CROSS|SQUARE))){button(input,events,0,true);button(input,events,0,false);stats.taps++;}
  count_=0;id0_=id1_=-1;tap_=false;scroll_=0;
 }
 if(active_){
  // Optional stick fallback after touching the pad; the D-pad still explicitly
  // returns to focus navigation. No per-frame log writes or extra native reads.
  if(!count&&!owned_){auto axis=[](int v){float d=v-128;return fabsf(d)>28?(d+(d<0?28:-28))/100.f:0.f;};float dx=axis(p.leftStick.x)*736*elapsed,dy=axis(p.leftStick.y)*736*elapsed;if(dx||dy){point(input,events,input.x()+dx,input.y()+dy,ow,oh);stats.moves++;}}
  bool left=(buttons&(CLICK|CROSS))!=0,oldLeft=(previous_&(CLICK|CROSS))!=0;
  if(left&&!oldLeft){button(input,events,0,true);tap_=false;stats.presses++;}
  else if(!left&&(owned_&1))button(input,events,0,false);
  if((rising&SQUARE)&&!(owned_&2)){button(input,events,1,true);tap_=false;}
  else if(!(buttons&SQUARE)&&(owned_&2))button(input,events,1,false);
  if(rising&CIRCLE){cancel(events);Event e;e.type=PointerBack;e.device=Controller;events.push(e);}
  // Publish a hover at the shared pointer even when the finger lifts. Keeping
  // this logical position is what lets Cross click without moving the finger.
  point(input,events,input.x(),input.y(),ow,oh);
 }
 previous_=buttons;return active_?(CLICK|CROSS|SQUARE|CIRCLE):CLICK;
}
}
