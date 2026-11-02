// AliLauncher by AliHashemYT — execute the actual touch adapter + UI bridge.
#include "touchpad.h"
#include "ui.h"
#include "ui_layout.h"
#include "r4_bridge.h"
#include <assert.h>
#include <stdio.h>
#include <fstream>
#include <windows.h>
using namespace orbiscraft;
struct Harness{
 TouchpadPointer touch;Input input;Events events;UiInput ui;OrbisPadData pad={};Actions actions;uint64_t time=1000000;int w;
 Harness(int width=1280):w(width){pad.connected=1;pad.leftStick={128,128};pad.rightStick={128,128};input.viewport(w,w*9/16);sample();ui.begin();ui.add({{0,0,1280,720},11,0,Focusable|Clickable});}
 uint32_t sample(bool enabled=true,int code=0){events.clear();time+=16667;uint32_t taken=touch.sample(pad,code,time,input,events,w,w*9/16,enabled);actions.clear();ui.consume(events,actions);return taken;}
 void finger(int x,int y,int id=1){pad.touch.fingers=1;pad.touch.touch[0].x=x;pad.touch.touch[0].y=y;pad.touch.touch[0].finger=id;}
 int count(ActionType type){int n=0;for(unsigned i=0;i<actions.count;i++)n+=actions.items[i].type==type;return n;}
};
static int pixelsChanged(const std::vector<uint32_t>&p,uint32_t background){int n=0;for(auto v:p)n+=v!=background;return n;}
int main(int argc,char**argv){
 // A finger establishes an anchor without teleporting. Movement is identical
 // at both physical scanout resolutions. Lifting retains the pointer.
 for(int width:{1280,1920}){Harness h(width);h.finger(800,400);h.sample();assert(h.touch.active()&&h.input.x()==640);h.finger(928,464);h.sample();assert(h.input.x()>749&&h.input.x()<751&&h.input.y()>420&&h.input.y()<422);float x=h.input.x();h.pad.touch.fingers=0;h.sample();assert(h.input.x()==x&&h.count(Activate)==0);h.finger(10,10,4);h.sample();assert(h.input.x()==x);}
 Harness h;h.finger(700,350);h.sample();h.pad.touch.fingers=0;h.sample();assert(h.count(Activate)==1&&h.touch.stats.taps==1);h.sample();assert(h.count(Activate)==0);
 h.finger(700,350);h.sample();h.pad.buttons=0x100000;assert(h.sample()&0x100000);assert(h.ui.pressed());h.pad.buttons=0;h.sample();assert(h.count(Activate)==1&&!h.ui.pressed());h.pad.touch.fingers=0;h.sample();assert(h.count(Activate)==0); // physical press is not a second tap
 h.pad.buttons=0x4000;assert(h.sample()&0x4000);h.sample();assert(h.count(Activate)==0);h.pad.buttons=0;h.sample();assert(h.count(Activate)==1);
 h.pad.buttons=0x8000;assert(h.sample()&0x8000);h.pad.buttons=0;h.sample();assert(h.count(Context)==1);
 h.pad.buttons=0x2000;assert(h.sample()&0x2000);assert(h.count(Back)==1);h.pad.buttons=0;h.sample();assert(h.count(Back)==0);
 h.finger(400,300);h.sample();h.pad.touch.fingers=2;h.pad.touch.touch[1]={700,300,2,{}};h.sample();float before=h.input.y();h.pad.touch.touch[0].y+=90;h.pad.touch.touch[1].y+=90;h.sample();assert(h.count(Wheel)==1&&h.input.y()==before);for(unsigned n=0;n<h.actions.count;n++)if(h.actions.items[n].type==Wheel)assert(h.actions.items[n].delta<0);h.pad.touch.fingers=0;h.sample();assert(h.count(Activate)==0);
 // Reject malformed samples; no tap or click on disconnect, read error,
 // controller replug while held, busy UI, second-finger drag or D-pad takeover.
 h.pad.buttons=0x4000;h.sample();assert(h.ui.pressed());h.pad.connected=0;h.sample();assert(!h.ui.pressed()&&h.count(Activate)==0&&!h.touch.active());h.pad.connected=1;h.sample();assert(h.count(Activate)==0);h.pad.buttons=0;h.sample();h.finger(700,300);h.sample();h.pad.buttons=0x4000;h.sample();h.sample(false);assert(!h.ui.pressed()&&h.count(Activate)==0);h.pad.buttons=0;h.pad.touch.fingers=0;h.sample();h.finger(700,300);h.sample();h.pad.buttons=0x4000;h.sample();h.sample(true,-1);assert(!h.ui.pressed()&&h.count(Activate)==0);h.pad.buttons=0;h.pad.touch.fingers=0;h.sample();h.finger(65535,65535);h.sample();assert(h.touch.stats.rejected>0&&h.count(Activate)==0);h.pad.touch.fingers=0;h.sample();h.pad.buttons=0x10;assert(!(h.sample()&0x10)&&!h.touch.active());
 // Cursor stays within the supplied buffer and anchors exactly at the hit
 // coordinate, with a visibly connected outlined body at 720p and 1080p.
 for(int width:{1280,1920}){int height=width*9/16;const uint32_t bg=0xff777777,guard=0x12345678;std::vector<uint32_t>p(width*height+2,bg);p.front()=p.back()=guard;drawCursor(p.data()+1,width,height,100,100);assert(p.front()==guard&&p.back()==guard);assert(p[1+int(100*float(height)/720)*width+int(100*float(width)/1280)]==0xffffffff);assert(pixelsChanged(p,bg)>140);drawCursor(p.data()+1,width,height,1279,719,true);assert(p.front()==guard&&p.back()==guard);FILE*f=fopen(width==1280?"cursor-720.ppm":"cursor-1080.ppm","wb");assert(f);fprintf(f,"P6\n%d %d\n255\n",width,height);for(size_t n=1;n+1<p.size();n++){auto c=p[n];unsigned char b[]={static_cast<unsigned char>(c>>16),static_cast<unsigned char>(c>>8),static_cast<unsigned char>(c)};fwrite(b,1,3,f);}fclose(f);}
 // Feed pointer events from the actual pad adapter into the actual launcher
 // hit regions. The hovered Create button must open, not the old focus item.
 assert(argc==2);LcStore store;assert(!lc_init(&store,argv[1]));LcInstance out;assert(!lc_create(&store,"Keep Me","vanilla",1536,&out));LcUi u;LegacyBridge bridge;Harness real;real.input.absolute(245,163,real.events);real.finger(700,350);real.sample();bridge.input(real.events,u,store,&out);real.pad.touch.fingers=0;real.sample();bridge.input(real.events,u,store,&out);assert(u.tab==1);u.modal=0;u.tab=0;real.input.absolute(245,163,real.events);u.toolbarFocus=true;u.navFocus=true;real.pad.buttons=0x4000;auto consumed=real.sample();assert(consumed&LC_CROSS);bridge.input(real.events,u,store,&out);real.pad.buttons=0;real.sample();bridge.input(real.events,u,store,&out);assert(u.tab==1&&!u.toolbarFocus&&!u.navFocus);
 u.tab=0;u.profile=false;u.modal=0;real.input.absolute(280,50,real.events);real.finger(200,150,5);real.sample();bridge.input(real.events,u,store,&out);real.pad.touch.fingers=0;real.sample();bridge.input(real.events,u,store,&out);assert(u.modal==5); // native controller search keyboard
 // Existing USB pointer still owns the same position; changing devices cannot
 // jump back to an obsolete touchpad coordinate.
 real.input.absolute(500,210,real.events);real.finger(200,150,8);real.sample();assert(real.input.x()==500&&real.input.y()==210);
 puts("Actual native touch adapter: move/tap/press/Cross/context/back/scroll, neutral rearm, disconnect/busy/error cancellation, no duplicate activation, shared USB position, 720p/1080p cursor bounds and real Create action passed (PC only)");
}
