#include "r4_bridge.h"
#include "font.h"
#include <algorithm>
#include <string.h>

namespace orbiscraft {
static const char*keys="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_.";
static void rectangle(uint32_t*p,int x,int y,int w,int h,uint32_t c){for(int yy=std::max(0,y);yy<std::min(720,y+h);yy++)for(int xx=std::max(0,x);xx<std::min(1280,x+w);xx++)p[yy*1280+xx]=c;}
static int width(const std::string&s,size_t end,int size=1){int x=0;for(size_t i=0;i<std::min(end,s.size());i++){unsigned char c=s[i];if((c&0xc0)==0x80)continue;if(c<32||c>126)c='?';x+=LC_GLYPHS[size][c-32].advance;}return x;}
static void text(uint32_t*p,const unsigned char*f,int x,int y,const std::string&s,int size,uint32_t c,int bound){
 for(unsigned char ch:s){if((ch&0xc0)==0x80)continue;if(ch<32||ch>126)ch='?';const auto&g=LC_GLYPHS[size][ch-32];if(x+g.advance>bound)break;
  for(int b=0;b<g.h;b++)for(int a=0;a<g.w;a++){int xx=x+g.left+a,yy=y+g.top+b;if(xx<0||xx>=1280||yy<0||yy>=720)continue;unsigned alpha=f[g.offset+b*g.w+a];uint32_t old=p[yy*1280+xx],v=0xff000000;for(int sh=0;sh<24;sh+=8)v|=((((c>>sh)&255)*alpha+((old>>sh)&255)*(255-alpha))/255)<<sh;p[yy*1280+xx]=v;}x+=g.advance;
 }
}
static size_t position(const std::string&s,float x,int size=1){int at=0;for(size_t i=0;i<s.size();i++){unsigned char c=s[i];if((c&0xc0)==0x80)continue;if(c<32||c>126)c='?';int w=LC_GLYPHS[size][c-32].advance;if(x<at+w*.5f)return i;at+=w;}return s.size();}
void LegacyBridge::sync(LcUi&ui){
 if(!ui.modal&&search_.value()!=ui.query)search_.set(ui.query);
 if(ui.modal!=editingModal_||((ui.modal==1||ui.modal==2||ui.modal==4||ui.modal==5||ui.modal==6)&&ui.edit!=synchronized_)){
  editor_.set(ui.edit);editingModal_=ui.modal;synchronized_=ui.edit;
 }
 if(ui.modal!=1&&ui.modal!=2&&ui.modal!=4&&ui.modal!=5&&ui.modal!=6)draggingText_=false;
}
void LegacyBridge::registerRegions(const LcUi&u,const LcStore&s){
 uiInput_.begin();
 auto add=[&](int id,int val,float x,float y,float w,float h,unsigned flags=Focusable|Clickable){uiInput_.add(Region{{x,y,w,h},id,val,flags});};
 if(u.modal){
  if(u.modal==3){add(DeleteAccept,0,321,386,420,65);add(ModalCancel,0,755,386,420,65);}
  else{
   add(NameField,0,321,225,870,56,Focusable|Clickable|TextField|Draggable);
   for(int k=0;k<40;k++)add(OnscreenKey,k,321+(k%10)*87,304+(k/10)*57,75,46);
   add(NameAccept,0,321,542,290,62);add(NameErase,0,611,542,290,62);add(ModalCancel,0,901,542,290,62);
  }
  return;
 }
 for(int t=0;t<10;t++)add(Sidebar,t,16,135+t*46,214,43);
 if(u.tab==0){
  add(InstanceScroller,0,280,184,954,370,0);
  int start=(u.selected/3)*3;
  for(int col=0;col<3&&start+col<s.count;col++){int x=288+col*316;add(InstanceCard,start+col,x,201,292,328);add(InstancePlay,start+col,x+15,476,262,38);}
 }else if(u.tab==1){
  for(int n=0;n<3;n++)add(CreateTemplate,n,289,174+n*124,936,102);
 }else if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9){add(SearchField,u.tab,289,163,936,64,Focusable|Clickable|TextField|Draggable);int start=u.row/4*4;for(int n=0;n<4&&start+n<(int)u.rows.size();n++){add(1000,start+n,289,273+n*69,936,62);if((u.tab==2||u.tab==3)&&u.listKind=="search")add(1004,start+n,1070,283+n*69,141,42);}}
 else if(u.tab==5)for(int n=0;n<7;n++)add(SettingRow,n,289,206+n*48,936,44);
 else if(u.tab==7)for(int n=0;n<9;n++)add(1001,n,289,165+n*43,936,39);
 else if(u.tab==4)for(int n=0;n<4;n++)add(1002,n,306+n*218,365,208,56);
 if((u.tab==2||u.tab==3)&&u.listKind=="search"){add(1003,-1,289,548,160,29);add(1003,1,1065,548,160,29);}
 if(context_>=0){
  // Registered last, so this genuine context menu captures hits above the cards.
  for(int n=0;n<4;n++)add(ContextChoice,n,contextX_,contextY_+n*48,256,48);
 }
}
void LegacyBridge::regions(const LcUi&u,const LcStore&s){registerRegions(u,s);}
int LegacyBridge::dispatch(const Action&a,LcUi&u,LcStore&s,LcInstance*out){
 if(a.type==Context&&(a.id==InstanceCard||a.id==InstancePlay)){
  if(a.value<0||a.value>=s.count)return 0;
  u.selected=a.value;context_=a.value;contextX_=std::min(1008.f,std::max(270.f,a.x));contextY_=std::min(432.f,std::max(136.f,a.y));return 0;
 }
 if(a.type==Back){if(context_>=0){context_=-1;return 0;}return lc_input(u,s,LC_CIRCLE,out);}
 if(a.type==Wheel){
  if(u.modal)return 0;
  if(a.id==Sidebar){u.tab=std::max(0,std::min(9,u.tab+(a.delta>0?-1:1)));context_=-1;}
  else if(u.tab==0&&s.count){u.selected=std::max(0,std::min(s.count-1,u.selected+(a.delta>0?-1:1)));context_=-1;}
  else if(u.tab==5)u.setting=std::max(0,std::min(6,u.setting+(a.delta>0?-1:1)));
  else if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9)u.row=std::max(0,std::min(std::max(0,(int)u.rows.size()-1),u.row+(a.delta>0?-1:1)));
  return 0;
 }
 if(a.type==KeyboardEvent){
  TextEdit&edit=a.id==NameField?editor_:search_;auto result=edit.apply(a.event,a.id==NameField?48:128);
  if(a.id==NameField){u.edit=edit.value();synchronized_=u.edit;
   if(result==TextEdit::Accepted)return lc_input(u,s,LC_TRIANGLE,out);
   if(result==TextEdit::Cancelled)return lc_input(u,s,LC_CIRCLE,out);
  }else {u.query=edit.value();if(result==TextEdit::Accepted){u.offset=0;lc_search(u,s);}if(result==TextEdit::Cancelled){search_.set("");u.query.clear();u.offset=0;u.message="Search cleared";}}
  return 0;
 }
 if(a.type==Navigation){
  uint32_t b=0;if(a.delta==Left)b=LC_LEFT;else if(a.delta==Right)b=LC_RIGHT;else if(a.delta==Up)b=LC_UP;else if(a.delta==Down)b=LC_DOWN;
  else if(a.delta==PageUp)b=LC_L1;else if(a.delta==PageDown)b=LC_R1;
  // Ctrl+N, Ctrl+D, F2 are safe aliases, never emit printable duplicate text.
  if((a.event.modifiers&0x11)&&a.event.key==17){u.tab=1;u.createKind=0;return lc_input(u,s,LC_CROSS,out);}
  if((a.event.modifiers&0x11)&&a.event.key==7)return lc_input(u,s,LC_SQUARE,out);
  if(a.event.key==59&&s.count){u.tab=5;u.setting=2;return lc_input(u,s,LC_CROSS,out);}
  if(b)return lc_input(u,s,b,out);return 0;
 }
 if(a.type!=Activate)return 0;
 if(a.id!=ContextChoice&&context_>=0)context_=-1;
 switch(a.id){
 case 1000:u.row=a.value;lc_row_action(u,s,1);return 0;
 case 1004:u.row=a.value;lc_row_action(u,s,3);return 0;
 case 1001:u.accountRow=a.value;return lc_input(u,s,LC_CROSS,out);
 case 1002:u.serviceControl=a.value+1;return 0;
 case 1003:lc_page(u,s,a.value);return 0;
 case Sidebar:u.tab=a.value;u.rows.clear();u.listKind.clear();u.offset=0;if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9)lc_search(u,s);return 0;
 case InstanceCard:u.selected=a.value;return 0;
 case InstancePlay:if(a.value<s.count){u.selected=a.value;return lc_input(u,s,LC_CROSS,out);}return 0;
 case CreateTemplate:u.createKind=a.value;return lc_input(u,s,LC_CROSS,out);
 case SettingRow:u.setting=a.value;return lc_input(u,s,LC_CROSS,out);
 case OnscreenKey:
  if(a.value>=0&&a.value<40){editor_.insert(keys[a.value],48);u.edit=editor_.value();synchronized_=u.edit;}return 0;
 case NameAccept:return lc_input(u,s,LC_TRIANGLE,out);
 case NameErase:editor_.backspace();u.edit=editor_.value();synchronized_=u.edit;return 0;
 case ModalCancel:return lc_input(u,s,LC_CIRCLE,out);
 case DeleteAccept:return lc_input(u,s,LC_CROSS,out);
 case ContextChoice:
  if(context_<0||context_>=s.count)return 0;
  u.selected=context_;context_=-1;
  if(a.value==0)return lc_input(u,s,LC_SQUARE,out);
  u.tab=5;u.setting=a.value==1?2:a.value==2?0:3;return lc_input(u,s,LC_CROSS,out);
 default:return 0;
 }
}
int LegacyBridge::input(const Events&events,LcUi&u,LcStore&s,LcInstance*out,bool busy){
 sync(u);registerRegions(u,s);
 if(regionModal_!=u.modal){regionModal_=u.modal;if(u.modal&&u.modal!=3)uiInput_.setFocus(NameField);else gamepadUsed(u);}
 // Native pointer text placement/selection uses the very same font advances as drawing.
 for(unsigned i=0;i<events.count;i++){
  const Event&e=events.items[i];bool name=u.modal&&u.modal!=3;
  bool search=!u.modal&&(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9);Rect field=name?Rect{321,225,870,56}:Rect{289,163,936,64};
  if(!busy&&(name||search)&&e.type==PointerDown&&e.button==0&&field.contains(e.x,e.y)){
   auto&editor=name?editor_:search_;editor.caret(position(editor.value(),e.x-(name?339:312),1));draggingText_=true;
  }else if(!busy&&draggingText_&&e.type==PointerMove){
   auto&editor=name?editor_:search_;editor.caret(position(editor.value(),e.x-(name?339:312),1),true);
  }else if(e.type==PointerUp||(e.type==DeviceChange&&!e.connected&&e.device==Mouse))draggingText_=false;
 }
 Actions&actions=actions_;actions.clear();uiInput_.consume(events,actions,busy);for(unsigned i=0;i<actions.count;i++){
  int code=dispatch(actions.items[i],u,s,out);if(code)return code;
 }
 return 0;
}
void LegacyBridge::gamepadUsed(const LcUi&u){
 context_=-1;uiInput_.gamepadUsed();
 if(u.modal&&u.modal!=3)uiInput_.setFocus(OnscreenKey,u.key);
 else if(u.tab==0)uiInput_.setFocus(InstancePlay,u.selected);
 else if(u.tab==1)uiInput_.setFocus(CreateTemplate,u.createKind);
 else if(u.tab==5)uiInput_.setFocus(SettingRow,u.setting);
 else uiInput_.setFocus(Sidebar,u.tab);
}
void LegacyBridge::draw(uint32_t*p,const unsigned char*f,LcUi&u,const LcStore&s,bool connected,bool busy,bool cursor){
 sync(u);lc_draw(p,f,u,s,connected,busy);
 if(!busy){
  if(u.modal&&u.modal!=3){
   rectangle(p,326,230,860,45,0xff0f1722);
   int left=339,top=233;size_t first=std::min(editor_.caret(),editor_.anchor()),last=std::max(editor_.caret(),editor_.anchor());
   if(first!=last)rectangle(p,left+width(editor_.value(),first),top, width(editor_.value(),last)-width(editor_.value(),first),36,0xff315a70);
   text(p,f,left,top,editor_.value(),1,0xffedf3fb,1180);
   rectangle(p,std::min(1179,left+width(editor_.value(),editor_.caret())),top+2,2,32,0xff78edbc);
   rectangle(p,314,541,887,64,0xff192230);
   text(p,f,330,551,"Done",0,0xff78edbc,600);text(p,f,624,551,"Backspace",0,0xffedf3fb,894);text(p,f,914,551,"Cancel",0,0xffff9aa7,1188);
  }else if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9){
   rectangle(p,304,172,906,45,0xff192230);
   text(p,f,312,174,search_.value().empty()?"Search - Enter":search_.value(),1,0xffedf3fb,1190);
   if(uiInput_.focused(SearchField,u.tab))rectangle(p,std::min(1190,312+width(search_.value(),search_.caret())),175,2,32,0xff78edbc);
  }
  if(context_>=0){
   rectangle(p,int(contextX_)-2,int(contextY_)-2,260,196,0xff78edbc);
   const char*labels[]={"Clone instance","Rename instance","Memory settings","Recoverable delete"};
   for(int n=0;n<4;n++){rectangle(p,int(contextX_),int(contextY_)+n*48,256,48,uiInput_.hovered(ContextChoice,n)?0xff29423f:0xff192230);text(p,f,int(contextX_)+12,int(contextY_)+n*48+7,labels[n],0,0xffedf3fb,int(contextX_)+248);}
  }
  if(uiInput_.pointerUsed()&&uiInput_.hover()){
   const auto&r=uiInput_.hover()->rect;
   rectangle(p,int(r.x),int(r.y),int(r.w),2,0xff78edbc);rectangle(p,int(r.x),int(r.y+r.h)-2,int(r.w),2,0xff78edbc);
   rectangle(p,int(r.x),int(r.y),2,int(r.h),0xff78edbc);rectangle(p,int(r.x+r.w)-2,int(r.y),2,int(r.h),0xff78edbc);
  }
  // Cursor is actual input position, and hit testing uses this exact logical space.
  if(cursor&&uiInput_.pointerUsed())drawCursor(p,1280,720,uiInput_.x(),uiInput_.y());
 }
}
}
