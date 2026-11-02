#include "ui_layout.h"
#include <algorithm>
std::vector<LcTarget> lc_targets(const LcUi&u,const LcStore&s){
 using namespace orbiscraft;std::vector<LcTarget> v;
 auto add=[&](int id,int value,Rect r,std::string label="",unsigned flags=Focusable|Clickable){v.push_back({r,id,value,flags,label});};
 if(u.modal){
  if(u.modal==3||u.modal==7){add(u.modal==3?LC_DELETE:LC_ACCEPT,0,{321,386,420,65},u.modal==3?"Move to Trash":"Exit OrbisCraft");add(LC_CANCEL,0,{755,386,420,65},"Cancel");}
  else{add(LC_NAME,0,lc_name_rect(),"",Focusable|Clickable|TextField|Draggable);const char*keys="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_.";
   for(int k=0;k<40;k++)add(LC_KEY,k,{321.f+(k%10)*87,304.f+(k/10)*57,75,46},std::string(1,keys[k]));
   add(LC_ACCEPT,0,{321,542,280,55},"Done");add(LC_ERASE,0,{616,542,280,55},"Backspace");add(LC_CANCEL,0,{911,542,280,55},"Cancel");}
  return v;
 }
 for(int n=0;n<6;n++)add(LC_NAV,LC_NAV_TABS[n],{16,144.f+n*61,216,48},LC_NAV_NAMES[n]);
 if(u.tab==0&&!u.profile){
  add(LC_CREATE,0,{984,94,230,50},"Create Profile");
  int start=u.selected/6*6;for(int slot=0;slot<6&&start+slot<s.count;slot++){auto r=lc_card_rect(slot);add(LC_CARD,start+slot,r);add(LC_PLAY,start+slot,{r.x+192,r.y+144,96,36},"Play");}
  add(LC_PAGE,-1,{268,603,140,36},"Previous");add(LC_PAGE,1,{1074,603,140,36},"Next");return v;
 }
 if(u.profile&&s.count){
  add(LC_BACK,0,{268,95,112,40},"Library");
  const char*labels[]={"Play","Content","Add Content","Settings","Versions","Clone"};
  for(int n=0;n<6;n++)add(LC_PROFILE_ACTION,n,{268.f+n*158,147,148,43},labels[n],Focusable|Clickable|((n==0&&u.serviceBusy)?Disabled:0));
 }
 if(u.tab==0&&u.profile)return v;
 if(u.tab==1){for(int n=0;n<3;n++)add(LC_TEMPLATE,n,{268,188.f+n*116,946,96});return v;}
 if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9){
  add(LC_SEARCH,u.tab,lc_search_rect(),"",Focusable|Clickable|TextField|Draggable);add(LC_SEARCH_GO,0,{1068,208,146,50},"Search");
  int start=u.row/4*4;for(int n=0;n<4&&start+n<(int)u.rows.size();n++){
   int index=start+n;auto r=lc_result_rect(n);add(LC_RESULT,index,r);
   if(u.listKind=="search"&&(u.tab==2||u.tab==3))add(LC_INSTALL,index,{1084,r.y+10,118,40},"Install",Focusable|Clickable|(u.serviceBusy?Disabled:0));
   if(u.tab==8&&u.listKind=="installed"){add(LC_INSTALL,index,{908,r.y+10,94,40},u.rows[index].enabled?"Disable":"Enable");add(LC_REMOVE,index,{1010,r.y+10,90,40},"Remove");add(LC_UPDATE,index,{1108,r.y+10,94,40},"Update",Focusable|Clickable|(u.rows[index].id.find("local-")==0?Disabled:0));}
  }
  add(LC_PAGE,-1,{268,591,144,36},"Previous");add(LC_PAGE,1,{1070,591,144,36},"Next");
 }else if(u.tab==5){for(int n=0;n<7;n++)add(LC_SETTING,n,{268,209.f+n*47,946,41});}
 else if(u.tab==7){for(int n=0;n<9;n++)add(LC_ACCOUNT,n,{268,177.f+n*45,946,40});}
 else if(u.tab==4){const char*labels[]={"Pause","Cancel","Retry","Recover lock"};for(int n=0;n<4;n++)add(LC_DOWNLOAD,n,{288.f+n*230,380,214,52},labels[n]);}
 return v;
}
