#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string>
#include "hid_hooks.h"

namespace orbiscraft {
// USB HID usages, not desktop virtual keys. Modifiers follow the firmware HID ABI.
enum Key { Enter=40,Escape=41,Backspace=42,Tab=43,Space=44,Delete=76,
           Right=79,Left=80,Down=81,Up=82,Home=74,End=77,PageUp=75,PageDown=78 };
enum EventType { KeyDown,KeyUp,Text,PointerMove,PointerDown,PointerUp,Scroll,DeviceChange,PointerCancel,PointerBack };
enum Device { Keyboard=1,Mouse=2,Controller=3 };
struct Event {
 EventType type=DeviceChange;
 uint16_t key=0; uint32_t codepoint=0,modifiers=0;
 float x=0,y=0; int button=0,wheel=0,tilt=0,device=0;
 bool repeat=false,connected=false;
};
struct Events {
 Event items[160]; unsigned count=0,dropped=0;
 void clear(){count=0;dropped=0;}
 bool push(const Event&e){if(count==160){++dropped;return false;}items[count++]=e;return true;}
};
typedef int (*ToUnicode)(void*,uint16_t,uint32_t,uint32_t,uint32_t*);
struct InputStats {uint64_t keyboardReports=0,mouseReports=0,keyPresses=0,characters=0,clicks=0,scrolls=0,disconnects=0,dropped=0;};
class Input {
 bool keys[256]={},keyboard=false,mouse=false;
 uint32_t modifiers=0,locks=0,buttons=0;
 uint16_t repeating=0; uint64_t repeatAt=0;
 float pointerX=640,pointerY=360,logicalW=1280,logicalH=720,scaleX=1,scaleY=1;
 InputStats stats_;
 void key(Events&,uint16_t,bool,bool,ToUnicode,void*);
 void pointerButtons(Events&,uint32_t);
public:
 // Relative counts use physical output pixels. Drawing/hit tests use logical UI coordinates.
 void viewport(int outputW,int outputH,int logicalWidth=1280,int logicalHeight=720);
 void absolute(float outputX,float outputY,Events&);
 void keyboardSample(const Ps4JavaKeyboardSample&,int code,uint64_t now,ToUnicode,void*,Events&);
 void mouseSample(const Ps4JavaMouseBatch&,int code,Events&);
 void release(Events&);
 float x()const{return pointerX;} float y()const{return pointerY;}
 bool keyboardConnected()const{return keyboard;} bool mouseConnected()const{return mouse;}
 bool held()const{if(modifiers||buttons)return true;for(bool down:keys)if(down)return true;return false;}
 const InputStats&stats()const{return stats_;}
};

// UTF-8 editor: selection, insertion, caret movement, range deletion and bounded input.
// The native font may only render a subset; the stored text remains valid UTF-8.
class TextEdit {
 size_t caret_=0,anchor_=0; std::string value_;
 bool eraseSelection(); void move(size_t,bool); size_t previous(size_t)const; size_t next(size_t)const;
public:
 enum Result {None,Changed,Accepted,Cancelled,FocusNext};
 void set(const std::string&); const std::string&value()const{return value_;}
 size_t caret()const{return caret_;} size_t anchor()const{return anchor_;}
 void caret(size_t byteOffset,bool extend=false);
 void selectAll(){anchor_=0;caret_=value_.size();}
 Result apply(const Event&,size_t maxCodepoints=64);
 void insert(uint32_t,size_t maxCodepoints=64);
 void backspace(); void eraseForward();
};

struct Rect {float x=0,y=0,w=0,h=0;bool contains(float px,float py)const{return px>=x&&py>=y&&px<x+w&&py<y+h;}};
enum RegionFlag {Focusable=1,Clickable=2,TextField=4,Draggable=8,Disabled=16};
struct Region {Rect rect;int id=0,value=0;unsigned flags=Focusable|Clickable;};
enum ActionType {Activate,Context,Wheel,Hover,Focus,Drag,Back,Navigation,KeyboardEvent};
struct Action {ActionType type=Hover;int id=0,value=0,delta=0,tilt=0;float x=0,y=0;Event event;};
struct Actions {Action items[192];unsigned count=0,dropped=0;void clear(){count=dropped=0;}void push(const Action&a){if(count<192)items[count++]=a;else ++dropped;}};
class UiInput {
 Region regions[160];unsigned count=0;
 int focusId=0,focusValue=0,hoverId=0,hoverValue=0,capturedId=0,capturedValue=0,captureButton=0;
 uint32_t pointerButtons_=0;
 bool pointerUsed_=false;float px=640,py=360;
 int find(int,int)const;int hit(float,float)const;void focus(int,Actions&);
public:
 // Rebuild each rendered frame; IDs/values must remain stable across frames.
 void begin(){count=0;}
 bool add(const Region&);
 void setFocus(int id,int value=0){focusId=id;focusValue=value;}
 void consume(const Events&,Actions&,bool busy=false);
 bool hovered(int id,int value=0)const{return hoverId==id&&hoverValue==value;}
 bool focused(int id,int value=0)const{return focusId==id&&focusValue==value;}
 bool pointerUsed()const{return pointerUsed_;}
 bool pressed()const{return pointerButtons_!=0;}
 const Region*hover()const{int i=find(hoverId,hoverValue);return i<0?nullptr:&regions[i];}
 const Region*focusRegion()const{int i=find(focusId,focusValue);return i<0?nullptr:&regions[i];}
 float x()const{return px;}float y()const{return py;}
 void gamepadUsed(){pointerUsed_=false;}
};
void drawCursor(uint32_t*pixels,int outputW,int outputH,float logicalX,float logicalY,bool pressed=false,int logicalW=1280,int logicalH=720);

// Physical HID owns only keyboard/mouse handles. Existing frontend retains DS4 ownership.
struct PhysicalStats {
 int keyboardOpen=-1,mouseOpen=-1,keyboardRead=0,mouseRead=0,keyboardClose=0,mouseClose=0;
 uint64_t keyboardRetries=0,mouseRetries=0;
 bool keyboardQuarantined=false,mouseQuarantined=false;
};
class PhysicalInput {
 void* state=nullptr;
public:
 PhysicalInput()=default;~PhysicalInput();
 PhysicalInput(const PhysicalInput&)=delete;PhysicalInput&operator=(const PhysicalInput&)=delete;
 int open(int currentUser);void poll(Input&,Events&);int close(Events*releaseEvents=nullptr,Input*model=nullptr);
 PhysicalStats stats()const;
};
}
