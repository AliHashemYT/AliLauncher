// AliLauncher by AliHashemYT. Native Vanilla bindings, not a Minecraft mod.
// 2.62: motion is integrated over the real frame time with a short low-pass on the sticks. Before, it
// used the gap between 125 Hz pad polls seen by consecutive ~58 Hz frames (16 or 24 ms, alternating),
// so the pointer and the camera stepped unevenly ("jittery").
#pragma once
#include <stdint.h>
#include <math.h>
namespace ali263pad {
enum Button {Cross=1,Circle=2,Square=4,Triangle=8,Options=16,R1=32,L1=64,Up=128,Down=256,Left=512,Right=1024};
struct State {bool connected;uint32_t buttons;uint8_t lx,ly,rx,ry,l2,r2;};
enum Kind {Key,Mouse,Motion,Wheel};
struct Event {Kind kind;int code;bool down;float x,y;};
struct Events {Event rows[64];unsigned count=0;void add(Kind k,int c,bool d,float x=0,float y=0){if(count<64)rows[count++]={k,c,d,x,y};}};
class Policy {
    bool held[15]={},mouse[2]={},armed=false,mode=false,hasMode=false,pointer=false;
    uint32_t previous=0;
    float smooth[2]={0,0};bool smoothRelative=false;
    static float axis(uint8_t n){float v=(int(n)-128)/127.0f;if(fabsf(v)<0.18f)return 0;float a=(fabsf(v)-0.18f)/0.82f;return copysignf(a*a,v);}
    void release(Events&e){static const int codes[]={26,22,4,7,44,225,8,9,41,82,81,80,79,40,43};for(unsigned n=0;n<15;n++)if(held[n]){e.add(Key,codes[n],false);held[n]=false;}for(unsigned n=0;n<2;n++)if(mouse[n]){e.add(Mouse,n+1,false);mouse[n]=false;}}
public:
    void sample(const State&s,bool relative,float seconds,float pointerScale,Events&e){
        if(!hasMode||relative!=mode){release(e);mode=relative;hasMode=true;armed=false;previous=s.buttons;smooth[0]=smooth[1]=0;}
        if(!s.connected){release(e);armed=false;previous=0;return;}
        if(!armed){if(!s.buttons&&s.l2<12&&s.r2<12&&fabsf(axis(s.lx))<0.02f&&fabsf(axis(s.ly))<0.02f&&fabsf(axis(s.rx))<0.02f&&fabsf(axis(s.ry))<0.02f)armed=true;previous=s.buttons;return;}
        float dt=seconds<0?0:seconds>0.06f?0.06f:seconds;
        uint32_t rise=s.buttons&~previous;previous=s.buttons;
        if(!relative){if(rise&(Up|Down|Left|Right))pointer=false;if(axis(s.lx)||axis(s.ly))pointer=true;}
        const bool desired[]={relative&&s.ly<88,relative&&s.ly>168,relative&&s.lx<88,relative&&s.lx>168,
            relative&&bool(s.buttons&Cross),relative&&bool(s.buttons&Circle),relative&&bool(s.buttons&Square),relative&&bool(s.buttons&Triangle),
            bool(s.buttons&Options)||(!relative&&bool(s.buttons&Circle)),!relative&&bool(s.buttons&Up),!relative&&bool(s.buttons&Down),!relative&&bool(s.buttons&Left),!relative&&bool(s.buttons&Right),!relative&&!pointer&&bool(s.buttons&Cross),false};
        static const int codes[]={26,22,4,7,44,225,8,9,41,82,81,80,79,40,43};
        for(unsigned n=0;n<15;n++)if(held[n]!=desired[n]){held[n]=desired[n];e.add(Key,codes[n],held[n]);}
        bool desiredMouse[]={relative?s.r2>30:pointer&&bool(s.buttons&Cross),relative&&s.l2>30};
        for(unsigned n=0;n<2;n++)if(mouse[n]!=desiredMouse[n]){mouse[n]=desiredMouse[n];e.add(Mouse,n+1,mouse[n]);}
        // ~25 ms time constant: removes the 125 Hz stair-step and stick noise without noticeable lag.
        float k=dt>0?1.0f-expf(-dt/0.025f):0.0f;
        float tx=axis(relative?s.rx:s.lx),ty=axis(relative?s.ry:s.ly);
        if(smoothRelative!=relative){smooth[0]=smooth[1]=0;smoothRelative=relative;}
        smooth[0]+=(tx-smooth[0])*k;smooth[1]+=(ty-smooth[1])*k;
        if(!tx)smooth[0]=0;if(!ty)smooth[1]=0; // releasing the stick stops at once: no glide
        float speed=relative?1000.0f:900.0f*(pointerScale>0?pointerScale:1.0f);
        float x=smooth[0]*dt*speed,y=smooth[1]*dt*speed;
        if(x||y)e.add(Motion,0,false,x,y);
        if(relative&&(rise&R1))e.add(Wheel,0,false,0,-1);if(relative&&(rise&L1))e.add(Wheel,0,false,0,1);
    }
};
}
