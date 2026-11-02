#include "input.h"
#include <algorithm>
#include <cmath>

namespace orbiscraft {
static bool shift(uint32_t m){return (m&0x22)!=0;}
static bool ctrl(uint32_t m){return (m&0x11)!=0;}
void Input::viewport(int ow,int oh,int lw,int lh){
 if(ow<1||oh<1||lw<1||lh<1)return;
 logicalW=float(lw);logicalH=float(lh);scaleX=logicalW/ow;scaleY=logicalH/oh;
 pointerX=std::max(0.f,std::min(logicalW-1,pointerX));pointerY=std::max(0.f,std::min(logicalH-1,pointerY));
}
void Input::absolute(float x,float y,Events&out){
 pointerX=std::max(0.f,std::min(logicalW-1,x*scaleX));pointerY=std::max(0.f,std::min(logicalH-1,y*scaleY));
 Event e;e.type=PointerMove;e.x=pointerX;e.y=pointerY;out.push(e);
}
void Input::key(Events&out,uint16_t usage,bool down,bool repeat,ToUnicode convert,void*ctx){
 Event e;e.type=down?KeyDown:KeyUp;e.key=usage;e.modifiers=modifiers;e.repeat=repeat;out.push(e);
 if(down){++stats_.keyPresses;uint32_t cp=0;
  // Ctrl/Alt commands must not also type text. AltGr remains the layout converter's concern.
  bool command=(modifiers&0x11)!=0||((modifiers&0x44)!=0&&(modifiers&0x40)==0);
  if(!command&&convert&&!convert(ctx,usage,modifiers,locks,&cp)&&cp>=32&&cp<=0x10ffff&&!(cp>=0xd800&&cp<=0xdfff)){
   e.type=Text;e.codepoint=cp;out.push(e);++stats_.characters;
  }
 }
}
void Input::keyboardSample(const Ps4JavaKeyboardSample&s,int code,uint64_t now,ToUnicode convert,void*ctx,Events&out){
 bool live=!code&&s.connected&&s.count<=32&&s.modifiers<=255&&s.locks<=7&&
   (!s.received_micros||now<s.received_micros||now-s.received_micros<=250000);
 if(!live){
  if(keyboard){Event e;e.type=DeviceChange;e.device=Keyboard;e.connected=false;out.push(e);++stats_.disconnects;}
  modifiers=0;for(unsigned i=0;i<256;i++)if(keys[i]){keys[i]=false;key(out,uint16_t(i),false,false,nullptr,nullptr);}
  keyboard=false;repeating=0;repeatAt=0;return;
 }
 ++stats_.keyboardReports;
 if(!keyboard){Event e;e.type=DeviceChange;e.device=Keyboard;e.connected=true;out.push(e);keyboard=true;}
 modifiers=s.modifiers;locks=s.locks;bool nextKeys[256]={};
 for(unsigned i=0;i<s.count;i++)if(s.usages[i]>=4&&s.usages[i]<256)nextKeys[s.usages[i]]=true;
 for(unsigned i=0;i<256;i++)if(keys[i]&&!nextKeys[i]){key(out,uint16_t(i),false,false,nullptr,nullptr);if(repeating==i){repeating=0;repeatAt=0;}}
 for(unsigned i=0;i<256;i++)if(nextKeys[i]&&!keys[i]){
  key(out,uint16_t(i),true,false,convert,ctx);
  if(i<224){repeating=uint16_t(i);repeatAt=now+450000;}
 }
 for(unsigned i=0;i<256;i++)keys[i]=nextKeys[i];
 if(repeating&&keys[repeating]&&now>=repeatAt){
  // One repeat per poll, never a catch-up storm after a stalled disk operation.
  key(out,repeating,true,true,convert,ctx);repeatAt=now+45000;
 }
 stats_.dropped+=out.dropped;
}
void Input::pointerButtons(Events&out,uint32_t next){
 // HID firmware bits: left/right/middle/back/forward.
 for(int i=0;i<5;i++)if((buttons^(next))&(1u<<i)){
  Event e;e.type=(next&(1u<<i))?PointerDown:PointerUp;e.button=i;e.x=pointerX;e.y=pointerY;
  out.push(e);if(e.type==PointerDown)++stats_.clicks;
 }
 buttons=next&31;
}
void Input::mouseSample(const Ps4JavaMouseBatch&batch,int code,Events&out){
 if(code||batch.count>8){
  pointerButtons(out,0);if(mouse){Event e;e.type=DeviceChange;e.device=Mouse;e.connected=false;out.push(e);++stats_.disconnects;}mouse=false;return;
 }
 ++stats_.mouseReports;
 for(unsigned i=0;i<batch.count;i++){
  const auto&s=batch.events[i];
  if(!s.connected){pointerButtons(out,0);if(mouse){Event e;e.type=DeviceChange;e.device=Mouse;e.connected=false;out.push(e);++stats_.disconnects;}mouse=false;continue;}
  if(!mouse){Event e;e.type=DeviceChange;e.device=Mouse;e.connected=true;out.push(e);mouse=true;}
  // Bounds prevent malformed deltas overflowing pointer calculations.
  pointerX=std::max(0.f,std::min(logicalW-1,pointerX+std::max(-16384,std::min(16384,s.dx))*scaleX));
  pointerY=std::max(0.f,std::min(logicalH-1,pointerY+std::max(-16384,std::min(16384,s.dy))*scaleY));
  if(s.dx||s.dy){Event e;e.type=PointerMove;e.x=pointerX;e.y=pointerY;out.push(e);}
  pointerButtons(out,s.buttons);
  if(s.wheel||s.tilt){Event e;e.type=Scroll;e.x=pointerX;e.y=pointerY;e.wheel=std::max(-120,std::min(120,s.wheel));e.tilt=std::max(-120,std::min(120,s.tilt));out.push(e);++stats_.scrolls;}
 }
}
void Input::release(Events&out){
 Ps4JavaKeyboardSample k={};keyboardSample(k,1,0,nullptr,nullptr,out);
 Ps4JavaMouseBatch m={};mouseSample(m,1,out);
}

size_t TextEdit::previous(size_t p)const{if(!p)return 0;--p;while(p&&(uint8_t(value_[p])&0xc0)==0x80)--p;return p;}
size_t TextEdit::next(size_t p)const{if(p>=value_.size())return value_.size();++p;while(p<value_.size()&&(uint8_t(value_[p])&0xc0)==0x80)++p;return p;}
void TextEdit::set(const std::string&s){
 value_.clear();
 for(size_t i=0;i<s.size();){
  unsigned char c=s[i];size_t n=c<128?1:(c>=0xc2&&c<=0xdf?2:(c>=0xe0&&c<=0xef?3:(c>=0xf0&&c<=0xf4?4:0)));
  bool valid=n&&i+n<=s.size();for(size_t j=1;valid&&j<n;j++)valid=(uint8_t(s[i+j])&0xc0)==0x80;
  if(valid&&n>=3){unsigned char second=s[i+1];if((c==0xe0&&second<0xa0)||(c==0xed&&second>=0xa0)||(c==0xf0&&second<0x90)||(c==0xf4&&second>=0x90))valid=false;}
  if(valid){if(c>=32)value_.append(s,i,n);i+=n;}else{value_+='?';i++;}
 }
 caret_=anchor_=value_.size();
}
bool TextEdit::eraseSelection(){if(caret_==anchor_)return false;size_t a=std::min(caret_,anchor_),b=std::max(caret_,anchor_);value_.erase(a,b-a);caret_=anchor_=a;return true;}
void TextEdit::move(size_t p,bool extend){caret_=std::min(p,value_.size());if(!extend)anchor_=caret_;}
void TextEdit::caret(size_t p,bool extend){p=std::min(p,value_.size());while(p>0&&p<value_.size()&&(uint8_t(value_[p])&0xc0)==0x80)--p;move(p,extend);}
void TextEdit::insert(uint32_t cp,size_t max){
 if(cp<32||cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff)||cp==127)return;
 size_t a=std::min(caret_,anchor_),b=std::max(caret_,anchor_),count=0;
 for(size_t i=0;i<value_.size();i=next(i))if(i<a||i>=b)++count;
 if(count>=max)return;
 std::string encoded;
 if(cp<128)encoded+=char(cp);
 else if(cp<2048){encoded+=char(0xc0|(cp>>6));encoded+=char(0x80|(cp&63));}
 else if(cp<65536){encoded+=char(0xe0|(cp>>12));encoded+=char(0x80|((cp>>6)&63));encoded+=char(0x80|(cp&63));}
 else{encoded+=char(0xf0|(cp>>18));encoded+=char(0x80|((cp>>12)&63));encoded+=char(0x80|((cp>>6)&63));encoded+=char(0x80|(cp&63));}
 eraseSelection();value_.insert(caret_,encoded);caret_+=encoded.size();anchor_=caret_;
}
void TextEdit::backspace(){if(eraseSelection()||!caret_)return;size_t p=previous(caret_);value_.erase(p,caret_-p);caret_=anchor_=p;}
void TextEdit::eraseForward(){if(eraseSelection()||caret_==value_.size())return;value_.erase(caret_,next(caret_)-caret_);}
TextEdit::Result TextEdit::apply(const Event&e,size_t max){
 if(e.type==Text){std::string old=value_;insert(e.codepoint,max);return old==value_?None:Changed;}
 if(e.type!=KeyDown)return None;
 bool extend=shift(e.modifiers);
 switch(e.key){
 case Enter:return e.repeat?None:Accepted;
 case Escape:return e.repeat?None:Cancelled;
 case Tab:return e.repeat?None:FocusNext;
 case Backspace:backspace();return Changed;
 case Delete:eraseForward();return Changed;
 case Home:move(0,extend);return None;
 case End:move(value_.size(),extend);return None;
 case Left:move(!extend&&caret_!=anchor_?std::min(caret_,anchor_):previous(caret_),extend);return None;
 case Right:move(!extend&&caret_!=anchor_?std::max(caret_,anchor_):next(caret_),extend);return None;
 case 4:if(ctrl(e.modifiers))selectAll();return None; // Ctrl+A.
 default:return None;
 }
}

bool UiInput::add(const Region&r){if(count==160||r.id<=0||r.rect.w<=0||r.rect.h<=0)return false;regions[count++]=r;return true;}
int UiInput::find(int id,int v)const{for(unsigned i=0;i<count;i++)if(regions[i].id==id&&regions[i].value==v)return int(i);return -1;}
int UiInput::hit(float x,float y)const{for(int i=int(count)-1;i>=0;i--)if(!(regions[i].flags&Disabled)&&regions[i].rect.contains(x,y))return i;return -1;}
void UiInput::focus(int index,Actions&out){
 if(index<0||!(regions[index].flags&Focusable))return;const auto&r=regions[index];
 if(focusId==r.id&&focusValue==r.value)return;focusId=r.id;focusValue=r.value;Action a;a.type=Focus;a.id=r.id;a.value=r.value;out.push(a);
}
void UiInput::consume(const Events&events,Actions&out,bool busy){
 if(busy){capturedId=0;captureButton=0;pointerButtons_=0;return;}
 for(unsigned n=0;n<events.count;n++){
  const Event&e=events.items[n];Action a;a.event=e;a.x=e.x;a.y=e.y;
  if(e.type==PointerCancel||(e.type==DeviceChange&&!e.connected&&e.device==Mouse)){capturedId=0;captureButton=0;pointerButtons_=0;continue;}
  if(e.type==PointerBack){capturedId=0;captureButton=0;pointerButtons_=0;a.type=Back;out.push(a);continue;}
  if(e.type==PointerMove||e.type==PointerDown||e.type==PointerUp||e.type==Scroll){
   pointerUsed_=true;px=e.x;py=e.y;int h=hit(px,py);
   hoverId=h>=0?regions[h].id:0;hoverValue=h>=0?regions[h].value:0;
   if(h>=0){a.id=regions[h].id;a.value=regions[h].value;}
   if(e.type==PointerMove){
    a.type=Hover;out.push(a);
    int cap=find(capturedId,capturedValue);if(cap>=0&&(regions[cap].flags&Draggable)){a.type=Drag;a.id=capturedId;a.value=capturedValue;out.push(a);}
   }else if(e.type==PointerDown){
    if(e.button>=0&&e.button<8)pointerButtons_|=1U<<e.button;
    if(h>=0){focus(h,out);capturedId=a.id;capturedValue=a.value;captureButton=e.button;}
   }else if(e.type==PointerUp){
    if(e.button>=0&&e.button<8)pointerButtons_&=~(1U<<e.button);
    if(h>=0&&a.id==capturedId&&a.value==capturedValue&&e.button==captureButton&&(regions[h].flags&Clickable)){
     if(e.button==0){a.type=Activate;out.push(a);}else if(e.button==1){a.type=Context;out.push(a);}
    }
    capturedId=0;captureButton=0;
   }else if(e.type==Scroll){a.type=Wheel;a.delta=e.wheel;a.tilt=e.tilt;out.push(a);}
   continue;
  }
  if(e.type==KeyUp)continue;
  int f=find(focusId,focusValue);
  if(e.type==Text){if(f>=0&&(regions[f].flags&TextField)){a.type=KeyboardEvent;a.id=focusId;a.value=focusValue;out.push(a);}continue;}
  if(e.type!=KeyDown)continue;
  pointerUsed_=false;
  // Text fields receive editor keys before directional/Enter UI actions.
  if(f>=0&&(regions[f].flags&TextField)&&e.key!=Tab){a.type=KeyboardEvent;a.id=focusId;a.value=focusValue;out.push(a);continue;}
  if(e.key==Tab){
   int step=shift(e.modifiers)?-1:1;int at=f;
   for(unsigned k=0;k<count;k++){at=(at+step+int(count))%int(count);if((regions[at].flags&Focusable)&&!(regions[at].flags&Disabled)){focus(at,out);break;}}
  }else if(e.key==Escape){if(!e.repeat){a.type=Back;out.push(a);}}
  else if(e.key==Enter||e.key==Space){if(!e.repeat&&f>=0&&(regions[f].flags&Clickable)){a.type=Activate;a.id=focusId;a.value=focusValue;out.push(a);}}
  else{a.type=Navigation;a.id=focusId;a.value=focusValue;a.delta=e.key;out.push(a);}
 }
}
void drawCursor(uint32_t*p,int w,int h,float x,float y,bool pressed,int lw,int lh){
 if(!p||w<1||h<1||lw<1||lh<1||!std::isfinite(x)||!std::isfinite(y))return;
 // Conventional connected arrow, with its top-left tip exactly at the click
 // hotspot. Pixel coverage scales continuously (including 1080p's 1.5x).
 static const float vx[]={0,0,6,12,17,11,23},vy[]={0,27,21,33,30,19,19};
 const float sx=float(w)/lw,sy=float(h)/lh;const int ox=int(x*sx),oy=int(y*sy);
 auto inside=[&](float xx,float yy){bool hit=false;for(int i=0,j=6;i<7;j=i++){if((vy[i]>yy)!=(vy[j]>yy)&&xx<(vx[j]-vx[i])*(yy-vy[i])/(vy[j]-vy[i])+vx[i])hit=!hit;}return hit;};
 for(int yy=std::max(0,oy);yy<std::min(h,oy+int(36*sy)+1);yy++)for(int xx=std::max(0,ox);xx<std::min(w,ox+int(27*sx)+1);xx++){
  float dx=(xx-ox+.5f)/sx,dy=(yy-oy+.5f)/sy;
  if(inside(dx-2,dy-2))p[yy*w+xx]=0xff192027;
  if(!inside(dx,dy))continue;bool edge=false;
  for(int i=0,j=6;i<7;j=i++){float ax=vx[i],ay=vy[i],bx=vx[j],by=vy[j],ex=bx-ax,ey=by-ay;float t=std::max(0.f,std::min(1.f,((dx-ax)*ex+(dy-ay)*ey)/(ex*ex+ey*ey)));float qx=dx-ax-t*ex,qy=dy-ay-t*ey;if(qx*qx+qy*qy<1.5f)edge=true;}
  p[yy*w+xx]=edge?0xff071015:pressed?0xff3ce1cd:0xffffffff;
 }
 // Always retain the exact hotspot at all four clipped screen edges.
 if(ox>=0&&oy>=0&&ox<w&&oy<h)p[oy*w+ox]=0xffffffff;
}
}
