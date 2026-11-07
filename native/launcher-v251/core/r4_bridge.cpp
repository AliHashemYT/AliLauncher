// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.51: two-pane native USB and instance file management; upstream notices remain intact.
#include "r4_bridge.h"
#include "font.h"
#include "ui_layout.h"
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
 if(ui.modal!=editingModal_||((ui.modal==1||ui.modal==2||ui.modal==4||ui.modal==5||ui.modal==6||ui.modal==8||ui.modal==11)&&ui.edit!=synchronized_)){
  editor_.set(ui.edit);editingModal_=ui.modal;synchronized_=ui.edit;
 }
 if(ui.modal!=1&&ui.modal!=2&&ui.modal!=4&&ui.modal!=5&&ui.modal!=6&&ui.modal!=8&&ui.modal!=11)draggingText_=false;
}
void LegacyBridge::registerRegions(const LcUi&u,const LcStore&s){
 uiInput_.begin();
 for(const auto&t:lc_targets(u,s))uiInput_.add(Region{t.rect,t.id,t.value,t.flags});
 if(u.modal)return;
 auto add=[&](int id,int val,float x,float y,float w,float h,unsigned flags=Focusable|Clickable){uiInput_.add(Region{{x,y,w,h},id,val,flags});};
 if(context_>=0){
  // Registered last, so this genuine context menu captures hits above the cards.
  for(int n=0;n<4;n++)add(ContextChoice,n,contextX_,contextY_+n*48,256,48);
 }
}
void LegacyBridge::regions(const LcUi&u,const LcStore&s){registerRegions(u,s);}
int LegacyBridge::dispatch(const Action&a,LcUi&u,LcStore&s,LcInstance*out){
 if(a.type==Context&&(a.id==InstanceCard||a.id==InstancePlay)){
  if(a.value<0||a.value>=s.count)return 0;
  u.selected=a.value;context_=a.value;contextX_=std::min(740.f,std::max(204.f,a.x));contextY_=std::min(432.f,std::max(136.f,a.y));return 0;
 }
 if(a.type==Context&&a.id==ALI_FM_ROW&&u.listKind=="fm-browser"){
  u.fmPane=a.value/2048;u.fmIndex[u.fmPane]=a.value%2048;context_=LC_INSTANCE_LIMIT+5000;contextX_=std::min(730.f,std::max(204.f,a.x));contextY_=std::min(432.f,std::max(136.f,a.y));return 0;
 }
 if(a.type==Context&&a.id==LC_RESULT&&u.tab==8){u.row=a.value;context_=LC_INSTANCE_LIMIT+a.value;contextX_=std::min(730.f,std::max(204.f,a.x));contextY_=std::min(432.f,std::max(136.f,a.y));return 0;}
 if(a.type==Back){if(a.event.device==Controller){u.toolbarFocus=false;u.navFocus=false;}if(context_>=0){context_=-1;return 0;}return lc_input(u,s,LC_CIRCLE,out);}
 if(a.type==Wheel){
  if(u.modal)return 0;
  if(u.listKind=="fm-browser"){int pane=a.x<602?0:1;u.fmPane=pane;auto&index=u.fmIndex[pane];index=std::max(0,std::min(std::max(0,(int)u.fmRows[pane].size()-1),index+(a.delta>0?-std::min(8,a.delta):std::min(8,-a.delta))));return 0;}
  if(a.id==Sidebar){u.navFocus=true;u.navIndex=std::max(0,std::min(5,u.navIndex+(a.delta>0?-std::min(8,a.delta):std::min(8,-a.delta))));context_=-1;}
  else if(u.tab==0&&!u.profile&&s.count){auto items=ali_library(u,s);auto at=std::find(items.begin(),items.end(),u.selected);int n=at==items.end()?0:int(at-items.begin());if(!items.empty())u.selected=items[std::max(0,std::min(int(items.size()-1),n+(a.delta>0?-std::min(8,a.delta):std::min(8,-a.delta))))];context_=-1;}
  else if(u.tab==5)u.setting=std::max(0,std::min(6,u.setting+(a.delta>0?-std::min(8,a.delta):std::min(8,-a.delta))));
  else if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9||u.tab==10||u.tab==0)u.row=std::max(0,std::min(std::max(0,(int)u.rows.size()-1),u.row+(a.delta>0?-std::min(8,a.delta):std::min(8,-a.delta))));
  return 0;
 }
 if(a.type==KeyboardEvent){
  TextEdit&edit=a.id==NameField?editor_:search_;auto result=edit.apply(a.event,a.id==NameField?48:128);
  if(a.id==NameField){u.edit=edit.value();synchronized_=u.edit;
   if(result==TextEdit::Accepted)return lc_input(u,s,LC_TRIANGLE,out);
   if(result==TextEdit::Cancelled)return lc_input(u,s,LC_CIRCLE,out);
  }else {u.query=edit.value();if(u.tab==0&&!u.profile)u.libraryQuery=u.query;if(result==TextEdit::Accepted){u.offset=0;lc_search(u,s);}if(result==TextEdit::Cancelled){search_.set("");u.query.clear();if(u.tab==0)u.libraryQuery.clear();u.offset=0;u.message="Search cleared";}}
  return 0;
 }
 if(a.type==Navigation){
  if(u.listKind=="fm-browser"){
   if(a.event.modifiers&0x11){if(a.event.key==6)return ali_action(ALI_FM_COPY,0,u,s,out);if(a.event.key==25)return ali_action(ALI_FM_PASTE,0,u,s,out);}
   if(a.event.key==Delete)return ali_action(ALI_FM_DELETE,0,u,s,out);
   if(a.event.key==59)return ali_action(ALI_FM_RENAME,0,u,s,out);
  }

  uint32_t b=0;if(a.delta==Left)b=LC_LEFT;else if(a.delta==Right)b=LC_RIGHT;else if(a.delta==Up)b=LC_UP;else if(a.delta==Down)b=LC_DOWN;
  else if(a.delta==PageUp)b=256;else if(a.delta==PageDown)b=512;
  // Ctrl+N, Ctrl+D, F2 are safe aliases, never emit printable duplicate text.
  if((a.event.modifiers&0x11)&&a.event.key==17){u.tab=1;u.createKind=0;return lc_input(u,s,LC_CROSS,out);}
  if((a.event.modifiers&0x11)&&a.event.key==7)return lc_input(u,s,LC_SQUARE,out);
  if(a.event.key==59&&s.count){u.tab=5;u.setting=1;return lc_input(u,s,LC_CROSS,out);}
  if(b)return lc_input(u,s,b,out);return 0;
 }
 if(a.type!=Activate)return 0;
 if(a.id>=ALI_SORT){int code=ali_action(a.id,a.value,u,s,out);if(code>=0)return code;}
 if(a.id!=ContextChoice&&context_>=0)context_=-1;
 switch(a.id){
 case 1000:u.row=a.value;lc_row_action(u,s,1);return 0;
 case LC_INSTALL:u.row=a.value;lc_row_action(u,s,u.tab==8?1:3);return 0;
 case LC_REMOVE:u.row=a.value;lc_row_action(u,s,2);return 0;
 case LC_UPDATE:u.row=a.value;lc_row_action(u,s,3);return 0;
 case LC_SEARCH:if(a.event.device==Controller){u.edit=u.query;u.key=0;u.modal=5;}return 0;
 case LC_SEARCH_GO:u.offset=0;lc_search(u,s);return 0;
 case LC_CREATE:u.profile=false;u.tab=1;u.createKind=1;return 0;
 case LC_BACK:lc_navigate(u,s,0);return 0;
 case LC_PROFILE_ACTION:
  if(a.value==0){u.tab=0;return lc_input(u,s,LC_TRIANGLE,out);}
  if(a.value==5){u.tab=0;return lc_input(u,s,LC_SQUARE,out);}
  lc_profile_action(u,s,a.value);return 0;
 case 1001:u.accountRow=a.value;return lc_input(u,s,LC_CROSS,out);
 case 1002:u.serviceControl=a.value+1;return 0;
 case 1003:ali_page(u,s,a.value);return 0;
 case Sidebar:u.profile=false;lc_navigate(u,s,a.value);return 0;
 case InstanceCard:u.selected=a.value;u.profile=true;u.profileAction=0;return ali_action(ALI_DETAIL,0,u,s,out);
 case InstancePlay:if(a.value<s.count){u.selected=a.value;return lc_input(u,s,LC_TRIANGLE,out);}return 0;
 case CreateTemplate:u.createKind=a.value;return lc_input(u,s,LC_CROSS,out);
 case SettingRow:u.setting=a.value;return lc_input(u,s,LC_CROSS,out);
 case OnscreenKey:
  if(a.value>=0&&a.value<40){editor_.insert(keys[a.value],48);u.edit=editor_.value();synchronized_=u.edit;}return 0;
 case NameAccept:return lc_input(u,s,u.modal==9||u.modal==12||u.modal==13||u.modal==14?LC_CROSS:LC_TRIANGLE,out);
 case NameErase:editor_.backspace();u.edit=editor_.value();synchronized_=u.edit;return 0;
 case ModalCancel:return lc_input(u,s,LC_CIRCLE,out);
 case DeleteAccept:return lc_input(u,s,LC_CROSS,out);
 case ContextChoice:
  if(context_==LC_INSTANCE_LIMIT+5000){context_=-1;return ali_action(a.value==0?ALI_FM_COPY:a.value==1?ALI_FM_PASTE:a.value==2?ALI_FM_RENAME:ALI_FM_DELETE,0,u,s,out);}
  if(context_>=LC_INSTANCE_LIMIT){u.row=context_-LC_INSTANCE_LIMIT;context_=-1;if(u.row<0||u.row>=int(u.rows.size()))return 0;if(a.value==3){const auto&r=u.rows[u.row];u.message=r.title+" / "+r.version+" / "+(r.author.empty()?"Author not available":r.author);return 0;}lc_row_action(u,s,a.value==0?1:a.value==1?3:2);return 0;}
  if(context_<0||context_>=s.count)return 0;
  u.selected=context_;context_=-1;
  if(a.value==0)return lc_input(u,s,LC_SQUARE,out);
  u.tab=5;u.setting=a.value==1?1:a.value==2?0:2;return lc_input(u,s,LC_CROSS,out);
 default:return 0;
 }
}
int LegacyBridge::input(const Events&events,LcUi&u,LcStore&s,LcInstance*out,bool busy){
 sync(u);for(unsigned n=0;n<events.count;n++)if(events.items[n].type==PointerDown){u.toolbarFocus=false;u.navFocus=false;}registerRegions(u,s);
 if(regionModal_!=u.modal){regionModal_=u.modal;if(u.modal&&u.modal!=3&&u.modal!=7&&u.modal!=9&&u.modal!=10&&u.modal!=12&&u.modal!=13&&u.modal!=14)uiInput_.setFocus(NameField);else gamepadUsed(u);}
 // Native pointer text placement/selection uses the very same font advances as drawing.
 for(unsigned i=0;i<events.count;i++){
  const Event&e=events.items[i];bool name=u.modal&&u.modal!=3&&u.modal!=7&&u.modal!=9&&u.modal!=10&&u.modal!=12&&u.modal!=13&&u.modal!=14;
  bool search=!u.modal&&(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9||u.tab==10||u.tab==11||u.tab==0);Rect field=name?lc_name_rect():lc_search_rect();
  if(!busy&&(name||search)&&e.type==PointerDown&&e.button==0&&field.contains(e.x,e.y)){
   auto&editor=name?editor_:search_;editor.caret(position(editor.value(),e.x-(name?339:216),name?1:0));draggingText_=true;
  }else if(!busy&&draggingText_&&e.type==PointerMove){
   auto&editor=name?editor_:search_;editor.caret(position(editor.value(),e.x-(name?339:216),name?1:0),true);
  }else if(e.type==PointerUp||(e.type==DeviceChange&&!e.connected&&e.device==Mouse))draggingText_=false;
 }
 Actions&actions=actions_;actions.clear();uiInput_.consume(events,actions,busy);for(unsigned i=0;i<actions.count;i++){
  int code=dispatch(actions.items[i],u,s,out);if(code)return code;
 }
 return 0;
}
void LegacyBridge::gamepadUsed(const LcUi&u){
 context_=-1;uiInput_.gamepadUsed();
 if(u.modal==10){uiInput_.setFocus(ALI_MEMORY_APPLY,u.key?2048:1536);return;}
 if(u.modal==3||u.modal==7||u.modal==9||u.modal==12||u.modal==13||u.modal==14){uiInput_.setFocus(u.modal==3?LC_DELETE:LC_ACCEPT);return;}
 if(u.modal&&u.modal!=3&&u.modal!=7&&u.modal!=9&&u.modal!=10&&u.modal!=12&&u.modal!=13&&u.modal!=14)uiInput_.setFocus(OnscreenKey,u.key);
 else if(u.listKind=="fm-browser"){uiInput_.setFocus(ALI_FM_ROW,u.fmPane*2048+u.fmIndex[u.fmPane]);}
 else if(u.navFocus)uiInput_.setFocus(Sidebar,LC_NAV_TABS[u.navIndex]);
 else if(u.toolbarFocus){uiInput_.setFocus(LC_SEARCH,u.tab);}
 else if(u.profile&&u.tab==0)uiInput_.setFocus(LC_PROFILE_ACTION,u.profileAction);
 else if(u.tab==0)uiInput_.setFocus(InstanceCard,u.selected);
 else if(u.tab==1)uiInput_.setFocus(CreateTemplate,u.createKind);
 else if(u.tab==5)uiInput_.setFocus(SettingRow,u.setting);
 else if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9||u.tab==10||u.tab==0)uiInput_.setFocus(LC_RESULT,u.row);
 else uiInput_.setFocus(Sidebar,u.tab);
}
void LegacyBridge::draw(uint32_t*p,const unsigned char*f,LcUi&u,const LcStore&s,bool connected,bool busy,bool cursor){
 sync(u);if(u.modal)context_=-1;registerRegions(u,s);if(u.toolbarFocus){auto all=lc_targets(u,s);std::vector<LcTarget> a;for(auto&t:all)if(t.id!=LC_NAV&&t.id!=LC_CARD&&t.id!=LC_RESULT&&t.id!=ALI_FM_ROW&&t.id!=ALI_FM_CHECK&&!(t.flags&Disabled))a.push_back(t);if(!a.empty()){const auto&t=a[u.focus%a.size()];uiInput_.setFocus(t.id,t.value);}}lc_draw(p,f,u,s,connected,busy);
 if(!busy){
  if(u.modal&&u.modal!=3&&u.modal!=7&&u.modal!=9&&u.modal!=10&&u.modal!=12&&u.modal!=13&&u.modal!=14){
   rectangle(p,326,230,860,45,0xff0f1722);
   int left=339,top=233;size_t first=std::min(editor_.caret(),editor_.anchor()),last=std::max(editor_.caret(),editor_.anchor());
   if(first!=last){int a=std::min(1180,left+width(editor_.value(),first)),b=std::min(1180,left+width(editor_.value(),last));rectangle(p,a,top,std::max(0,b-a),36,0xff315a70);}
   text(p,f,left,top,editor_.value(),1,0xffedf3fb,1180);
   rectangle(p,std::min(1179,left+width(editor_.value(),editor_.caret())),top+2,2,32,0xff78edbc);
  }else if(!u.modal){
   if(uiInput_.focused(SearchField,u.tab))rectangle(p,std::min(874,216+width(search_.value(),search_.caret(),0)),39,2,25,0xff3ce1cd);
  }
  if(context_>=0){
   rectangle(p,int(contextX_)-2,int(contextY_)-2,260,196,0xff78edbc);
   const char*instanceLabels[]={"Clone instance","Rename instance","Memory settings","Recoverable delete"};const char*contentLabels[]={"Enable / disable","Update if available","Move to Trash","Mod / file details"};const char*fileLabels[]={"Copy selected","Paste here","Rename","Recoverable delete"};auto labels=context_==LC_INSTANCE_LIMIT+5000?fileLabels:context_>=LC_INSTANCE_LIMIT?contentLabels:instanceLabels;
   for(int n=0;n<4;n++){rectangle(p,int(contextX_),int(contextY_)+n*48,256,48,uiInput_.hovered(ContextChoice,n)?0xff29423f:0xff192230);text(p,f,int(contextX_)+12,int(contextY_)+n*48+7,labels[n],0,0xffedf3fb,int(contextX_)+248);}
  }
  const Region*highlight=uiInput_.pointerUsed()?uiInput_.hover():uiInput_.focusRegion();
  if(highlight){
   const auto&r=highlight->rect;
   rectangle(p,int(r.x),int(r.y),int(r.w),2,0xff78edbc);rectangle(p,int(r.x),int(r.y+r.h)-2,int(r.w),2,0xff78edbc);
   rectangle(p,int(r.x),int(r.y),2,int(r.h),0xff78edbc);rectangle(p,int(r.x+r.w)-2,int(r.y),2,int(r.h),0xff78edbc);
  }
  // Cursor is actual input position, and hit testing uses this exact logical space.
  if(cursor&&uiInput_.pointerUsed())drawCursor(p,1280,720,uiInput_.x(),uiInput_.y(),uiInput_.pressed());
 }
}
}
