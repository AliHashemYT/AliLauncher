#include "input.h"
#include "r4_bridge.h"
#include "font.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <vector>
#include <fstream>
using namespace orbiscraft;
static int ascii(void*,uint16_t u,uint32_t m,uint32_t,uint32_t*out){*out=u>=4&&u<=29?('a'+u-4):0;if((m&0x22)&&*out)*out-=32;return 0;}
static Event key(uint16_t k,uint32_t m=0){Event e;e.type=KeyDown;e.key=k;e.modifiers=m;return e;}
static void mouse(Events&e,float x,float y,int button=0){Event v;v.x=x;v.y=y;v.type=PointerDown;v.button=button;e.push(v);v.type=PointerUp;e.push(v);}
static unsigned eventCount(const Events&e,EventType t){unsigned n=0;for(unsigned i=0;i<e.count;i++)if(e.items[i].type==t)++n;return n;}
static bool action(const Actions&a,ActionType t,int id){for(unsigned i=0;i<a.count;i++)if(a.items[i].type==t&&a.items[i].id==id)return true;return false;}
int main(int argc,char**argv){
 assert(argc==3);
 Input input;Events e;Ps4JavaKeyboardSample k={};k.connected=1;k.count=1;k.usages[0]=4;k.received_micros=1000;
 input.keyboardSample(k,0,1000,ascii,nullptr,e);assert(eventCount(e,KeyDown)==1&&eventCount(e,Text)==1);
 e.clear();k.received_micros=2000;input.keyboardSample(k,0,2000,ascii,nullptr,e);assert(!e.count);
 k.received_micros=451000;input.keyboardSample(k,0,451000,ascii,nullptr,e);assert(eventCount(e,KeyDown)==1&&e.items[0].repeat);
 e.clear();k.received_micros=900000;input.keyboardSample(k,0,900000,ascii,nullptr,e);assert(eventCount(e,KeyDown)==1);
 e.clear();input.keyboardSample(k,1,901000,ascii,nullptr,e);assert(eventCount(e,KeyUp)==1&&!input.keyboardConnected());
 e.clear();k.modifiers=1;k.received_micros=902000;input.keyboardSample(k,0,902000,ascii,nullptr,e);assert(eventCount(e,Text)==0); // Ctrl+A only a command.
 e.clear();input.release(e);assert(eventCount(e,KeyUp)==1);
 input.viewport(1920,1080);e.clear();input.absolute(960,540,e);assert(input.x()==640&&input.y()==360);
 Ps4JavaMouseBatch m={};m.count=1;m.events[0].connected=1;m.events[0].dx=150;m.events[0].dy=-150;m.events[0].buttons=1;
 e.clear();input.mouseSample(m,0,e);assert(input.x()==740&&input.y()==260&&eventCount(e,PointerDown)==1);
 e.clear();input.mouseSample(m,0,e);assert(eventCount(e,PointerDown)==0);
 e.clear();input.mouseSample(m,1,e);assert(eventCount(e,PointerUp)==1&&!input.mouseConnected());
 e.clear();input.mouseSample(m,1,e);assert(!e.count);
 // UTF-8 selection/caret/deletion, including invalid encodings and bounded text.
 TextEdit text;text.set("Ab");text.caret(1);Event ch;ch.type=Text;ch.codepoint=0x1f431;text.apply(ch);
 assert(text.value()=="A\xf0\x9f\x90\xb1""b"&&text.caret()==5);
 text.apply(key(Left));assert(text.caret()==1);text.apply(key(Delete));assert(text.value()=="Ab");
 text.apply(key(End));text.apply(key(Left,2));text.apply(key(Backspace));assert(text.value()=="A");
 text.apply(key(4,1));ch.codepoint='z';text.apply(ch);assert(text.value()=="z");
 text.set("A\xe0\x80\x80""Z");assert(text.value()=="A???Z");text.set("");text.insert('a',1);text.insert('b',1);assert(text.value()=="a");
 assert(text.apply(key(Enter))==TextEdit::Accepted&&text.apply(key(Escape))==TextEdit::Cancelled);
 // Same positions drive the visible software cursor and real hit tests.
 UiInput ui;ui.begin();ui.add({{10,10,100,50},1,0,Focusable|Clickable});ui.add({{120,10,100,50},2,0,Focusable|Clickable|TextField});ui.add({{230,10,100,50},3,0,Focusable|Clickable|Disabled});
 Actions actions;e.clear();mouse(e,20,20);ui.consume(e,actions);assert(action(actions,Activate,1));
 actions.clear();e.clear();mouse(e,20,20,1);ui.consume(e,actions);assert(action(actions,Context,1)&&!action(actions,Activate,1));
 actions.clear();e.clear();Event p;p.type=PointerDown;p.x=20;p.y=20;e.push(p);p.type=PointerUp;p.x=300;e.push(p);ui.consume(e,actions);assert(!action(actions,Activate,1));
 actions.clear();e.clear();mouse(e,240,20);ui.consume(e,actions);assert(!action(actions,Activate,3));
 ui.setFocus(1);actions.clear();e.clear();e.push(key(Tab));e.push(key(Enter));ui.consume(e,actions);assert(action(actions,KeyboardEvent,2));
 actions.clear();e.clear();e.push(key(Tab));e.push(key(Enter));ui.consume(e,actions);assert(action(actions,Activate,1)); // Disabled item skipped.
 actions.clear();e.clear();mouse(e,20,20);ui.consume(e,actions,true);assert(!actions.count);
 Events saturated;Event v;for(int i=0;i<200;i++)saturated.push(v);assert(saturated.count==160&&saturated.dropped==40);
 std::vector<uint32_t>guard(1920*1080+2,0x12345678);drawCursor(guard.data()+1,1920,1080,1279,719);assert(guard.front()==0x12345678&&guard.back()==0x12345678);assert(guard[1079*1920+1918+1]!=0x12345678);
 // Actual r4 store and UI bridge: click navigation, physical naming, click clone, play.
 LcStore store;LcInstance instance;assert(!lc_init(&store,argv[1]));assert(!lc_create(&store,"Initial","vanilla",1536,&instance));LcUi legacy;LegacyBridge bridge;
 e.clear();mouse(e,70,240);assert(!bridge.input(e,legacy,store,&instance)&&legacy.tab==1);
 e.clear();mouse(e,600,200);bridge.input(e,legacy,store,&instance);assert(legacy.modal==1);
 e.clear();e.push(key(4,1));ch.codepoint='P';e.push(ch);ch.codepoint='S';e.push(ch);ch.codepoint='4';e.push(ch);e.push(key(Enter));
 bridge.input(e,legacy,store,&instance);assert(legacy.modal==0&&store.count==2&&!strcmp(store.items[legacy.selected].name,"PS4"));
 e.clear();mouse(e,330,280,1);bridge.input(e,legacy,store,&instance);
 e.clear();mouse(e,350,296);assert(!bridge.input(e,legacy,store,&instance)&&legacy.modal==2);
 e.clear();e.push(key(Enter));assert(bridge.input(e,legacy,store,&instance)==3);
 legacy.modal=0;legacy.tab=0;e.clear();mouse(e,430,496);assert(bridge.input(e,legacy,store,&instance)==1);assert(!lc_release(&store));
 std::ifstream file(argv[2],std::ios::binary);assert(file);std::vector<unsigned char>font(LC_FONT_BYTES);file.read((char*)font.data(),font.size());assert(file.gcount()==LC_FONT_BYTES);
 std::vector<uint32_t>pixels(1280*720);legacy.modal=4;legacy.edit="Physical keyboard";e.clear();e.push(key(Home));bridge.input(e,legacy,store,&instance);bridge.draw(pixels.data(),font.data(),legacy,store,true,false);
 FILE*f=fopen("native-input.ppm","wb");assert(f);fprintf(f,"P6\n1280 720\n255\n");for(auto color:pixels){unsigned char rgb[]={(unsigned char)(color>>16),(unsigned char)(color>>8),(unsigned char)color};fwrite(rgb,1,3,f);}fclose(f);
 puts("NATIVE_INPUT_REFERENCE_PASS actual_r4_store_click_play_context_clone_physical_text_caret_utf8_disconnect_release_repeat_scale_tab_busy_bounds=true");
}
