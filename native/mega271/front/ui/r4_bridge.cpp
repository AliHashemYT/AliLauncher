// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.71: the DualShock, keyboard and pointer all act on the same visible controls.
// The D-pad moves one focus to the nearest control, Cross uses it, Circle goes back.
#include "r4_bridge.h"
#include "font.h"
#include "ui_layout.h"
#include <algorithm>
#include <cmath>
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

static const LcTarget*lookup(const std::vector<LcTarget>&all,int id,int value){for(const auto&t:all)if(t.id==id&&t.value==value&&(t.flags&Focusable)&&!(t.flags&Disabled))return &t;return nullptr;}
static bool row_control(int id){return id==LC_RESULT||id==LC_INSTALL||id==LC_UPDATE||id==LC_REMOVE||id==ALI_USB_EXPORT;}
static std::string signature(const LcUi&u){return std::to_string(u.tab)+"/"+(u.profile?"g":"-")+"/"+std::to_string(u.modal)+"/"+u.listKind;}

// Where the focus starts on a page: always the thing the player most likely came for.
static std::pair<int,int> first(const LcUi&u,const LcStore&s,const std::vector<LcTarget>&all){
 std::vector<std::pair<int,int>> wish;
 if(u.modal){
  if(u.modal==3||u.modal==15||(u.modal==12&&u.fmPendingAction=="delete"))wish.push_back({LC_CANCEL,0});
  if(u.modal==10)wish.push_back({ALI_MEMORY_APPLY,u.key?2048:1536});
  if(ali_typing(u)&&u.edit.empty())wish.push_back({LC_KEY,u.key});
  wish.push_back({LC_ACCEPT,0});
 }else if(u.listKind=="fm-browser"){wish.push_back({ALI_FM_ROW,u.fmPane*2048+u.fmIndex[u.fmPane]});wish.push_back({ALI_FM_ROW,(1-u.fmPane)*2048+u.fmIndex[1-u.fmPane]});wish.push_back({ALI_FM_RESCAN,0});}
 else if(u.tab==0&&!u.profile){wish.push_back({LC_CARD,u.selected});wish.push_back({LC_CREATE,0});}
 else if(ali_game_page(u,s))wish.push_back({LC_PROFILE_ACTION,u.profileAction});
 else if(u.tab==1)wish.push_back({LC_TEMPLATE,u.createKind});
 else if(u.tab==6){wish.push_back({LC_RESULT,u.row});wish.push_back({ALI_VERSION_FILTER,u.versionFilter});}
 else{wish.push_back({LC_RESULT,u.row});if(u.listKind=="usb-browse")wish.push_back({ALI_USB_DRIVES,0});if(u.tab==2||u.tab==3)wish.push_back({LC_SEARCH,u.tab});if(u.tab==8)wish.push_back(u.contentCategory<5?std::make_pair(int(ALI_CATEGORY),u.contentCategory):std::make_pair(int(ALI_DETAIL),u.contentCategory==5?1:2));}
 for(auto&w:wish)if(lookup(all,w.first,w.second))return w;
 for(const auto&t:all)if(t.id!=LC_NAV&&t.id!=LC_CANCEL&&lookup(all,t.id,t.value))return {t.id,t.value};
 if(lookup(all,LC_NAV,ali_menu_tab(u)))return {LC_NAV,ali_menu_tab(u)};
 for(const auto&t:all)if(lookup(all,t.id,t.value))return {t.id,t.value};
 return {0,0};
}

void LegacyBridge::sync(LcUi&ui){
 if(!ui.modal&&search_.value()!=ui.query)search_.set(ui.query);
 if(ui.modal!=editingModal_||(ali_typing(ui)&&ui.edit!=synchronized_)){editor_.set(ui.edit);editingModal_=ui.modal;synchronized_=ui.edit;}
 if(!ali_typing(ui)&&ui.modal)draggingText_=false;
}
void LegacyBridge::focus(LcUi&u,const LcStore&s,int id,int value,bool byUser){
 u.focusId=id;u.focusValue=value;if(byUser)u.focusAuto=false;
 // Keep the page state on the focused item, so paging and shortcuts act on what is highlighted.
 switch(id){
 case LC_CARD:if(value>=0&&value<s.count)u.selected=value;break;
 case LC_RESULT:case LC_INSTALL:case LC_UPDATE:case LC_REMOVE:case ALI_USB_EXPORT:u.row=value;break;
 case ALI_FM_ROW:u.fmPane=value/2048?1:0;u.fmIndex[u.fmPane]=value%2048;break;
 case LC_SETTING:u.setting=value;break;
 case LC_ACCOUNT:u.accountRow=value;break;
 case LC_TEMPLATE:u.createKind=value;break;
 case LC_PROFILE_ACTION:if(u.tab==0)u.profileAction=value;break;
 case LC_KEY:u.key=value;break;
 case ALI_MEMORY_APPLY:u.key=value==2048?1:0;break;
 }
 uiInput_.setFocus(id,value);
}
void LegacyBridge::settle(LcUi&u,const LcStore&s){
 u.selected=s.count?std::max(0,std::min(u.selected,s.count-1)):0;u.row=std::max(0,std::min(u.row,std::max(0,(int)u.rows.size()-1)));
 const auto now=signature(u);if(now!=u.focusPage){
  if(u.modal&&!u.focusAuto&&u.focusId!=LC_NAV){u.backPage=u.focusPage;u.backId=u.focusId;u.backValue=u.focusValue;}
  const bool back=!u.modal&&now==u.backPage;if(!u.modal&&!back)u.backPage.clear();
  u.focusPage=now;u.focusAuto=!back;u.focusId=back?u.backId:0;u.focusValue=back?u.backValue:0;if(back)u.backPage.clear();}
 // Text typed on a keyboard goes to the name field, so leave the focus there.
 if(u.modal&&u.focusId==LC_NAME&&ali_typing(u)){uiInput_.setFocus(LC_NAME,0);return;}
 auto all=lc_targets(u,s);
 if(u.focusAuto||!lookup(all,u.focusId,u.focusValue)){
  if(!u.focusAuto&&row_control(u.focusId)&&lookup(all,LC_RESULT,u.row)){focus(u,s,LC_RESULT,u.row);return;}
  auto f=first(u,s,all);focus(u,s,f.first,f.second,false);
 }else uiInput_.setFocus(u.focusId,u.focusValue);
}
void LegacyBridge::registerRegions(const LcUi&u,const LcStore&s){uiInput_.begin();for(const auto&t:lc_targets(u,s))uiInput_.add(Region{t.rect,t.id,t.value,t.flags});}
void LegacyBridge::regions(const LcUi&u,const LcStore&s){registerRegions(u,s);}

void LegacyBridge::move(uint32_t direction,LcUi&u,LcStore&s){
 settle(u,s);auto all=lc_targets(u,s);const LcTarget*at=lookup(all,u.focusId,u.focusValue);if(!at)return;
 const bool vertical=direction==LC_UP||direction==LC_DOWN,forward=direction==LC_DOWN||direction==LC_RIGHT;const int step=forward?1:-1;
 // Lists: one item at a time, also across pages.
 if(vertical&&row_control(at->id)){
  const int next=u.row+step,keep=at->id;
  if(next>=0&&next<(int)u.rows.size()){u.row=next;auto moved=lc_targets(u,s);focus(u,s,lookup(moved,keep,next)?keep:int(LC_RESULT),next);return;}
  if(u.listKind=="search"&&!u.serviceBusy&&((forward&&u.offset+20<u.totalResults)||(!forward&&u.offset>0&&at->id==LC_RESULT))){u.focusAuto=true;lc_page(u,s,step);return;}
 }
 if(vertical&&at->id==ALI_FM_ROW){const int pane=at->value/2048,next=at->value%2048+step;if(next>=0&&next<(int)u.fmRows[pane].size()){focus(u,s,ALI_FM_ROW,pane*2048+next);return;}}
 if(!vertical&&row_control(at->id)){ // row, then its buttons from left to right
  std::vector<const LcTarget*> group;for(const auto&t:all)if(row_control(t.id)&&t.value==at->value&&(t.flags&Focusable)&&!(t.flags&Disabled))group.push_back(&t);
  std::sort(group.begin(),group.end(),[](const LcTarget*a,const LcTarget*b){return a->rect.x<b->rect.x;});
  for(size_t n=0;n<group.size();n++)if(group[n]->id==at->id){const int to=int(n)+step;if(to>=0&&to<(int)group.size()){focus(u,s,group[to]->id,at->value);return;}break;}
  if(forward)return;
 }
 if(u.tab==0&&!u.profile&&!u.modal&&(at->id==LC_CARD||at->id==LC_CREATE)){ // three columns of games, then New Game
  auto items=ali_library(u,s);const int total=items.size()+1;int n=items.size();for(int k=0;k<(int)items.size();k++)if(at->id==LC_CARD&&items[k]==at->value)n=k;
  if(!(direction==LC_LEFT&&n%3==0)){
   int to=n+(vertical?3*step:step);if(direction==LC_DOWN&&to>=total&&n/3<(total-1)/3)to=total-1;
   if(to>=0&&to<total&&!(direction==LC_RIGHT&&n%3==2)){if(to==(int)items.size())focus(u,s,LC_CREATE,0);else focus(u,s,LC_CARD,items[to]);}return;}
 }
 const Rect&a=at->rect;const bool nav=at->id==LC_NAV;const LcTarget*best=nullptr;float score=0;
 for(const auto&t:all){
  if(&t==at||!(t.flags&Focusable)||(t.flags&Disabled))continue;if(vertical&&nav!=(t.id==LC_NAV))continue;if(!vertical&&nav)continue;
  const Rect&b=t.rect;float gap,off;
  if(vertical){gap=forward?b.y-(a.y+a.h):a.y-(b.y+b.h);off=std::max(0.f,std::max(b.x-(a.x+a.w),a.x-(b.x+b.w)));}
  else{gap=forward?b.x-(a.x+a.w):a.x-(b.x+b.w);off=std::max(0.f,std::max(b.y-(a.y+a.h),a.y-(b.y+b.h)));}
  if(gap<-6)continue;
  const float centre=vertical?std::abs(b.x+b.w/2-a.x-a.w/2):std::abs(b.y+b.h/2-a.y-a.h/2);const float value=std::max(0.f,gap)+off*3+centre*.05f+(!vertical&&off>0?2000:0);
  if(!best||value<score){best=&t;score=value;}
 }
 if(nav&&direction==LC_RIGHT){auto f=first(u,s,all);focus(u,s,f.first,f.second);return;}
 if(!best)return;
 if(best->id==LC_NAV&&!nav){const int here=ali_menu_tab(u);if(lookup(all,LC_NAV,here)){focus(u,s,LC_NAV,here);return;}}
 if(best->id==LC_RESULT&&vertical&&forward){focus(u,s,LC_RESULT,best->value);return;}
 if(best->id==LC_RESULT&&vertical&&!forward&&!row_control(at->id)){focus(u,s,LC_RESULT,best->value);return;}
 focus(u,s,best->id,best->value);
}

int LegacyBridge::pad(uint32_t b,LcUi&u,LcStore&s,LcInstance*out){
 sync(u);settle(u,s);u.focusVisible=true;
 for(uint32_t d:{uint32_t(LC_UP),uint32_t(LC_DOWN),uint32_t(LC_LEFT),uint32_t(LC_RIGHT)})if(b&d)move(d,u,s);
 if(b&LC_CIRCLE)return lc_input(u,s,LC_CIRCLE,out);
 if(b&LC_CROSS){Action a;a.type=Activate;a.id=u.focusId;a.value=u.focusValue;a.event.type=KeyDown;a.event.device=Controller;return a.id?dispatch(a,u,s,out):0;}
 if(u.modal){
  if(!ali_typing(u))return 0;
  if(b&LC_SQUARE){editor_.backspace();u.edit=editor_.value();synchronized_=u.edit;}
  return b&LC_TRIANGLE?lc_input(u,s,LC_TRIANGLE,out):0;
 }
 if(b&(LC_L1|LC_R1)){ // previous / next section of the menu
  int n=0;const int here=ali_menu_tab(u);for(int k=0;k<LC_NAV_COUNT;k++)if(LC_NAV_TABS[k]==here)n=k;
  lc_navigate(u,s,LC_NAV_TABS[(n+(b&LC_R1?1:LC_NAV_COUNT-1))%LC_NAV_COUNT]);return 0;}
 // Square works on the highlighted row. On a button there is none, so it does nothing there.
 if((b&LC_SQUARE)&&((u.listKind=="fm-browser"&&u.focusId!=ALI_FM_ROW)||(u.listKind=="usb-browse"&&!u.usbMode&&!row_control(u.focusId))))b&=~uint32_t(LC_SQUARE);
 if(u.listKind=="fm-browser"||u.listKind=="usb-browse")return b&(LC_SQUARE|LC_TRIANGLE|LC_OPTIONS)?lc_input(u,s,b&(LC_SQUARE|LC_TRIANGLE|LC_OPTIONS),out):0;
 if(b&LC_OPTIONS){lc_navigate(u,s,5);return 0;}
 if(u.tab==0&&!u.profile){
  if((b&LC_TRIANGLE)&&u.focusId==LC_CARD)return ali_action(ALI_OPTIONS,u.selected,u,s,out);
  if(b&LC_SQUARE)lc_navigate(u,s,1);
  return 0;
 }
 if((b&(256|512))&&ali_list_page(u)&&!u.rows.empty()){ali_page(u,s,b&512?1:-1);u.focusAuto=true;u.focusId=0;return 0;} // L2 / R2: a whole page
 if(u.tab==6&&(b&LC_TRIANGLE))return ali_action(ALI_VERSION_SEARCH,0,u,s,out);
 if(u.listKind=="search"){
  if(b&LC_TRIANGLE){u.edit=u.query;u.key=0;u.modal=5;}
  if((b&LC_SQUARE)&&row_control(u.focusId))lc_row_action(u,s,1);
 }
 return 0;
}

int LegacyBridge::dispatch(const Action&a,LcUi&u,LcStore&s,LcInstance*out){
 const bool pointer=a.event.type==PointerUp;
 if(a.type==Back)return lc_input(u,s,LC_CIRCLE,out);
 if(a.type==Wheel){
  if(u.modal)return 0;const int by=a.delta>0?-std::min(8,a.delta):std::min(8,-a.delta);
  if(u.listKind=="fm-browser"){const int pane=a.x<ALI_X+506?0:1;auto&index=u.fmIndex[pane];index=std::max(0,std::min(std::max(0,(int)u.fmRows[pane].size()-1),index+by));u.fmPane=pane;focus(u,s,ALI_FM_ROW,pane*2048+index);return 0;}
  if(u.tab==0&&!u.profile){ali_page(u,s,by>0?1:-1);u.focusAuto=true;u.focusId=0;return 0;}
  if(ali_list_page(u)&&!u.rows.empty()){u.row=std::max(0,std::min((int)u.rows.size()-1,u.row+by));focus(u,s,LC_RESULT,u.row);}
  return 0;
 }
 if(a.type==KeyboardEvent){
  TextEdit&edit=a.id==NameField?editor_:search_;auto result=edit.apply(a.event,a.id==NameField?48:128);
  if(a.id==NameField){u.edit=edit.value();synchronized_=u.edit;if(result==TextEdit::Accepted)return lc_input(u,s,LC_TRIANGLE,out);if(result==TextEdit::Cancelled)return lc_input(u,s,LC_CIRCLE,out);}
  else{u.query=edit.value();if(result==TextEdit::Accepted){u.offset=0;lc_search(u,s);}if(result==TextEdit::Cancelled){search_.set("");u.query.clear();u.offset=0;return lc_input(u,s,LC_CIRCLE,out);}
   if(a.event.type==KeyDown&&(a.event.key==Down||a.event.key==Up))move(a.event.key==Down?LC_DOWN:LC_UP,u,s);}
  return 0;
 }
 if(a.type==Navigation){
  if(u.modal&&a.delta!=Left&&a.delta!=Right&&a.delta!=Up&&a.delta!=Down)return 0;
  const bool ctrl=a.event.modifiers&0x11;
  if(u.listKind=="fm-browser"){
   if(ctrl&&a.event.key==6)return ali_action(ALI_FM_COPY,0,u,s,out);if(ctrl&&a.event.key==25)return ali_action(ALI_FM_PASTE,0,u,s,out);
   if(a.event.key==Delete)return ali_action(ALI_FM_DELETE,0,u,s,out);if(a.event.key==59)return ali_action(ALI_FM_RENAME,0,u,s,out);
  }else{
   if(ctrl&&a.event.key==17){lc_navigate(u,s,1);return 0;}                                                     // Ctrl+N: new game
   if(ctrl&&a.event.key==7&&u.tab==0)return lc_input(u,s,LC_SQUARE,out);                                        // Ctrl+D: copy
   if(a.event.key==59&&s.count&&u.tab==0){u.profile=true;u.tab=5;u.setting=1;return lc_input(u,s,LC_CROSS,out);} // F2: rename
  }
  if(a.delta==Left)move(LC_LEFT,u,s);else if(a.delta==Right)move(LC_RIGHT,u,s);else if(a.delta==Up)move(LC_UP,u,s);else if(a.delta==Down)move(LC_DOWN,u,s);
  else if(a.delta==PageUp||a.delta==PageDown){ali_page(u,s,a.delta==PageDown?1:-1);u.focusAuto=true;u.focusId=0;}
  return 0;
 }
 if(a.type==Focus&&!pointer){for(const auto&t:lc_targets(u,s))if(t.id==a.id&&t.value==a.value&&(t.flags&Focusable))focus(u,s,a.id,a.value);return 0;}
 if(a.type!=Activate)return 0;
 for(const auto&t:lc_targets(u,s))if(t.id==a.id&&t.value==a.value&&(t.flags&Disabled))return 0;
 switch(a.id){
 case LC_NAV:lc_navigate(u,s,a.value);return 0;
 case LC_BACK:return lc_input(u,s,LC_CIRCLE,out);
 case LC_CARD:if(a.value<0||a.value>=s.count)return 0;u.selected=a.value;if(pointer)return ali_action(ALI_OPTIONS,a.value,u,s,out);return lc_input(u,s,LC_TRIANGLE,out);
 case LC_PLAY:if(a.value<0||a.value>=s.count)return 0;u.selected=a.value;return lc_input(u,s,LC_TRIANGLE,out);
 case LC_CREATE:lc_navigate(u,s,1);return 0;
 case LC_TEMPLATE:u.createKind=a.value;return lc_input(u,s,LC_CROSS,out);
 case LC_SETTING:u.setting=a.value;return lc_input(u,s,LC_CROSS,out);
 case LC_ACCOUNT:u.accountRow=a.value;return lc_input(u,s,LC_CROSS,out);
 case LC_DOWNLOAD:u.serviceControl=a.value+1;return 0;
 case LC_PAGE:ali_page(u,s,a.value);u.focusAuto=true;u.focusId=0;return 0;
 case LC_PROFILE_ACTION:
  if(a.value==0){u.tab=0;return lc_input(u,s,LC_TRIANGLE,out);}
  if(a.value==5){u.tab=0;return lc_input(u,s,LC_SQUARE,out);}
  lc_profile_action(u,s,a.value);return 0;
 // A click opens the description of a search result; Cross installs it, as the button guide says.
 case LC_RESULT:u.row=a.value;lc_row_action(u,s,u.listKind=="search"&&!pointer?3:1);return 0;
 case LC_INSTALL:u.row=a.value;lc_row_action(u,s,u.tab==8?1:3);return 0;
 case LC_REMOVE:u.row=a.value;lc_row_action(u,s,2);return 0;
 case LC_UPDATE:u.row=a.value;lc_row_action(u,s,3);return 0;
 case LC_SEARCH:if(pointer&&a.event.device!=Controller)return 0;u.edit=u.query;u.key=0;u.modal=5;return 0;
 case LC_SEARCH_GO:u.offset=0;lc_search(u,s);return 0;
 case LC_KEY:u.focusAuto=false;if(a.value>=0&&a.value<40){editor_.insert(keys[a.value],48);u.edit=editor_.value();synchronized_=u.edit;}return 0;
 case LC_ERASE:u.focusAuto=false;editor_.backspace();u.edit=editor_.value();synchronized_=u.edit;return 0;
 case LC_ACCEPT:return lc_input(u,s,ali_typing(u)?LC_TRIANGLE:LC_CROSS,out);
 case LC_DELETE:return lc_input(u,s,LC_CROSS,out);
 case LC_CANCEL:return lc_input(u,s,LC_CIRCLE,out);
 default:if(a.id>=ALI_SORT){const int code=ali_action(a.id,a.value,u,s,out);return code<0?0:code;}return 0;
 }
}
int LegacyBridge::input(const Events&events,LcUi&u,LcStore&s,LcInstance*out,bool busy){
 sync(u);settle(u,s);bool keyboard=false;
 for(unsigned n=0;n<events.count;n++){const Event&e=events.items[n];if(e.type==Text||e.type==KeyDown)keyboard=true;}
 if(keyboard){u.focusVisible=true;
  if(ali_typing(u)&&u.focusId!=LC_NAME){ // a real keyboard types straight into the name field
   u.focusId=LC_NAME;u.focusValue=0;uiInput_.setFocus(LC_NAME,0);}}
 registerRegions(u,s);
 for(unsigned i=0;i<events.count;i++){ // pointer text placement uses the same font advances as drawing
  const Event&e=events.items[i];const bool name=ali_typing(u),search=!u.modal&&ali_search_page(u);const Rect field=name?lc_name_rect():lc_search_rect();const float left=field.x+(name?18:14);
  if(!busy&&(name||search)&&e.type==PointerDown&&e.button==0&&field.contains(e.x,e.y)){auto&editor=name?editor_:search_;editor.caret(position(editor.value(),e.x-left));draggingText_=true;}
  else if(!busy&&draggingText_&&e.type==PointerMove){auto&editor=name?editor_:search_;editor.caret(position(editor.value(),e.x-left),true);}
  else if(e.type==PointerUp||(e.type==DeviceChange&&!e.connected&&e.device==Mouse))draggingText_=false;
 }
 Actions&actions=actions_;actions.clear();uiInput_.consume(events,actions,busy);
 for(unsigned i=0;i<actions.count;i++){const int code=dispatch(actions.items[i],u,s,out);if(code)return code;}
 return 0;
}
void LegacyBridge::gamepadUsed(LcUi&u){uiInput_.gamepadUsed();u.focusVisible=true;}
void LegacyBridge::draw(uint32_t*p,const unsigned char*f,LcUi&u,const LcStore&s,bool connected,bool busy,bool cursor){
 sync(u);settle(u,s);registerRegions(u,s);lc_draw(p,f,u,s,connected,busy);if(busy)return;
 if(ali_typing(u)){
  const int left=339,top=236;const size_t from=std::min(editor_.caret(),editor_.anchor()),to=std::max(editor_.caret(),editor_.anchor());
  if(from!=to){const int a=std::min(1180,left+width(editor_.value(),from)),b=std::min(1180,left+width(editor_.value(),to));rectangle(p,a,top,std::max(0,b-a),36,0xff315a70);}
  text(p,f,left,top,editor_.value(),1,0xffedf3fb,1180);rectangle(p,std::min(1179,left+width(editor_.value(),editor_.caret())),top+2,2,32,0xff78edbc);
 }else if(!u.modal&&ali_search_page(u)&&uiInput_.focused(LC_SEARCH,u.tab)&&!search_.value().empty())rectangle(p,std::min(1070,ALI_X+14+width(search_.value(),search_.caret())),122,2,30,0xff3ce1cd);
 if(cursor&&uiInput_.pointerUsed()){
  if(const Region*h=uiInput_.hover()){const auto&r=h->rect;rectangle(p,int(r.x),int(r.y),int(r.w),2,0xff78edbc);rectangle(p,int(r.x),int(r.y+r.h)-2,int(r.w),2,0xff78edbc);rectangle(p,int(r.x),int(r.y),2,int(r.h),0xff78edbc);rectangle(p,int(r.x+r.w)-2,int(r.y),2,int(r.h),0xff78edbc);}
  drawCursor(p,1280,720,uiInput_.x(),uiInput_.y(),uiInput_.pressed()); // hit testing uses this exact logical space
 }
}
}
