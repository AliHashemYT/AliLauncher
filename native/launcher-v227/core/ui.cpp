#include "ui.h"
#include "font.h"
#include <algorithm>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <time.h>
static uint32_t*pix;static const unsigned char*font;
static const uint32_t BG=0xff202023,PANEL=0xff2a2a2f,MUTED=0xffaaaab5,WHITE=0xfff2f2f5,GREEN=0xffff8856;
static void rect(int x,int y,int w,int h,uint32_t c){for(int b=std::max(0,y);b<std::min(720,y+h);b++)for(int a=std::max(0,x);a<std::min(1280,x+w);a++)pix[b*1280+a]=c;}
static void roundbox(int x,int y,int w,int h,int r,uint32_t c){rect(x+r,y,w-2*r,h,c);rect(x,y+r,w,h-2*r,c);for(int b=0;b<r;b++)for(int a=0;a<r;a++)if((r-a)*(r-a)+(r-b)*(r-b)<=r*r){rect(x+a,y+b,1,1,c);rect(x+w-1-a,y+b,1,1,c);rect(x+a,y+h-1-b,1,1,c);rect(x+w-1-a,y+h-1-b,1,1,c);}}
static int text(int x,int y,const std::string&t,int size=0,uint32_t c=WHITE,int limit=1250){for(unsigned char ch:t){if(ch<32||ch>126)ch='?';const auto&g=LC_GLYPHS[size][ch-32];if(x+g.advance>limit)break;for(int b=0;b<g.h;b++)for(int a=0;a<g.w;a++){int px=x+g.left+a,py=y+g.top+b;if(px<0||px>=1280||py<0||py>=720)continue;unsigned alpha=font[g.offset+b*g.w+a];if(!alpha)continue;uint32_t old=pix[py*1280+px],v=0xff000000;for(int shift=0;shift<24;shift+=8)v|=((((c>>shift)&255)*alpha+((old>>shift)&255)*(255-alpha))/255)<<shift;pix[py*1280+px]=v;}x+=g.advance;}return x;}
static void line(int x,int y,int xx,int yy,uint32_t c){int dx=abs(xx-x),sx=x<xx?1:-1,dy=-abs(yy-y),sy=y<yy?1:-1,e=dx+dy;for(;;){rect(x,y,2,2,c);if(x==xx&&y==yy)break;int q=e*2;if(q>=dy){e+=dy;x+=sx;}if(q<=dx){e+=dx;y+=sy;}}}
static void button(int x,int y,int kind,uint32_t c){if(kind==0){line(x-5,y-5,x+5,y+5,c);line(x+5,y-5,x-5,y+5,c);}if(kind==1){for(int i=0;i<40;i++){float a=i*6.2831853f/40,b=(i+1)*6.2831853f/40;line(x+int(cosf(a)*7),y+int(sinf(a)*7),x+int(cosf(b)*7),y+int(sinf(b)*7),c);}}if(kind==2){line(x-7,y-7,x+7,y-7,c);line(x+7,y-7,x+7,y+7,c);line(x+7,y+7,x-7,y+7,c);line(x-7,y+7,x-7,y-7,c);}if(kind==3){line(x,y-8,x+8,y+7,c);line(x+8,y+7,x-8,y+7,c);line(x-8,y+7,x,y-8,c);}}
static void landscape(int x,int y,int w,int h,int seed){for(int k=0;k<h;k++){int b=38+k*20/h;rect(x,y+k,w,1,0xff000000|(b<<16)|((b+18)<<8)|(b+36));}rect(x+w-55,y+24,22,22,0xffe8dca7);for(int layer=0;layer<3;layer++)for(int k=0;k<w;k++){int wave=int(15*sinf((k+seed*37)*.014f)+8*sinf(k*.047f+seed));int top=y+h/2+layer*17+wave;rect(x+k,top,1,y+h-top,layer==0?0xff285161:layer==1?0xff316d68:0xff427a63);}rect(x,y+h-8,w,8,0xff487454);}

#include "ui_layout.h"
static const char*keys="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_.";
static std::string number(long long n){return std::to_string(n);}
static const char* title(int t){const char*names[]={"My Modpacks","Create Profile","Browse Mods","Browse Modpacks","Downloads","Settings","Minecraft Versions","Account","Installed Content","Import Modpack"};return names[std::max(0,std::min(9,t))];}
static bool selectedTarget(const LcTarget&t,const LcUi&u){
 if(t.id==LC_NAV)return u.navFocus?LC_NAV_TABS[u.navIndex]==t.value:(!u.profile&&u.tab==t.value);
 if(t.id==LC_CARD)return u.selected==t.value;
 if(t.id==LC_PROFILE_ACTION)return !u.navFocus&&(u.tab==0||u.toolbarFocus)&&u.profileAction==t.value;
 if(t.id==LC_TEMPLATE)return u.createKind==t.value;
 if(t.id==LC_SETTING)return u.setting==t.value;
 if(t.id==LC_RESULT)return u.row==t.value;
 if(t.id==LC_ACCOUNT)return u.accountRow==t.value;
 if(t.id==LC_KEY)return u.key==t.value;
 return false;
}
void lc_draw(uint32_t*p,const unsigned char*f,LcUi&u,const LcStore&s,bool connected,bool busy){
 pix=p;font=f;rect(0,0,1280,720,BG);rect(0,0,248,720,0xff17181b);rect(247,0,1,720,0xff343438);
 text(28,35,"ORBISCRAFT",1);text(29,85,"JAVA / BASE PS4",0,MUTED,238);
 auto targets=lc_targets(u,s);
 for(const auto&t:targets){auto r=t.rect;bool active=selectedTarget(t,u);uint32_t color=active?0xff4a3a32:PANEL;
  if(t.id==LC_PLAY||(t.id==LC_PROFILE_ACTION&&t.value==0)||t.id==LC_INSTALL||t.id==LC_CREATE||t.id==LC_ACCEPT)color=GREEN;
  if(t.flags&orbiscraft::Disabled)color=0xff34343a;
  roundbox(int(r.x),int(r.y),int(r.w),int(r.h),8,color);
  if(active){rect(r.x,r.y, r.w,2,GREEN);rect(r.x,r.y+r.h-2,r.w,2,GREEN);}
  if(!t.label.empty())text(int(r.x)+14,int(r.y)+8,t.label,0,(color==GREEN)?BG:WHITE,int(r.x+r.w)-8);
 }
 text(27,583,connected?"DS4 CONNECTED":"KEYBOARD / MOUSE",0,MUTED,238);text(29,623,"L1 Nav / R1 Actions",0,MUTED,238);text(29,665,"NATIVE PS4  /  2.27",0,MUTED,238);
 const LcInstance*i=s.count?&s.items[std::min(u.selected,s.count-1)]:nullptr;
 text(268,29,u.profile&&i?std::string(i->name):title(u.tab),2,WHITE,1220);
 if(!u.profile)text(270,100,i?std::string("Selected: ")+i->name+"  /  "+i->minecraft+"  /  "+i->loader:"Create or install a profile to begin",0,MUTED,u.tab==0?975:1210);
 else if(i)text(394,101,std::string(i->minecraft)+"  /  "+i->loader+" "+(!strcmp(i->loader,"forge")?i->forgeLoader:i->fabricLoader)+"  /  "+number(i->heap)+" MiB  /  "+number(i->mods)+" mods",0,MUTED,1210);
 if(u.tab==0&&!u.profile){
  int start=u.selected/6*6;for(int slot=0;slot<6&&start+slot<s.count;slot++){int idx=start+slot;const auto&item=s.items[idx];auto r=lc_card_rect(slot);int x=r.x,y=r.y;
   landscape(x+8,y+8,286,63,idx+2);text(x+12,y+76,item.name,0,WHITE,x+290);
   text(x+12,y+105,std::string(item.minecraft)+" / "+item.loader+" / "+number(item.mods)+" mods",0,MUTED,x+290);
   text(x+12,y+145,item.compatibility,0,!strcmp(item.compatibility,"verified")?0xff8bc6a8:0xfff0b77f,x+187);
  }
  if(!s.count){text(298,244,"Your modpacks belong here.",1);text(298,304,"Create a profile or browse modpacks to install one.",0,MUTED);}
  text(442,606,"Page "+number(u.selected/6+1)+" / "+number(std::max(1,(s.count+5)/6))+"   Select a card to manage its content",0,MUTED,1058);
 }else if(u.tab==0&&u.profile&&i){
  landscape(268,221,410,203,u.selected+2);text(711,231,"PROFILE OVERVIEW",0,GREEN);text(711,275,std::string("Minecraft ")+i->minecraft,1);
  text(711,326,std::string("Loader: ")+i->loader+" "+(!strcmp(i->loader,"forge")?i->forgeLoader:i->fabricLoader),0,MUTED);text(711,366,number(i->mods)+" installed mods / "+number(i->heap)+" MiB heap",0,MUTED);
  text(711,407,std::string("PS4 compatibility: ")+i->compatibility,0,0xfff0b77f,1215);
  text(282,465,"Content: enable, disable, update or remove individual mods.",0,MUTED);text(282,506,"Add Content: search compatible mods and press Install.",0,MUTED);
  text(282,547,"Each profile has its own worlds, settings and screenshots.",0,MUTED);
  if(!strcmp(i->minecraft,"1.8.9"))text(282,584,!strcmp(i->preset,"optimized")?"Genuine OptiFine M5 / official download on Play / PS4 compatibility experimental.":"1.8.9 Vanilla tested on PS4 / starts at 1080p / F8 recovers 720p.",0,0xfff0b77f,1210);
 }else if(u.tab==1){
  const char*names[]={"Vanilla 1.20.1","Fabulously Optimized 5.2.8 / 1.20.1","Fabric Custom 1.20.1","Minecraft 1.8.9 Vanilla","Minecraft 1.8.9 Forge","Minecraft 1.8.9 Optimized","Minecraft 1.8.9 Forge Custom Mods","Minecraft 1.8.9 OptiFine + Controller"};
  const char*description[]={"Compatibility baseline / 1536 MiB","Proven Fabric configuration / 49 genuine mods / 2048 MiB","Empty Fabric profile / 2048 MiB","Experimental native LWJGL2 bridge / separate clean worlds","Experimental Forge 11.15.1.2318 / separate clean mods folder","Genuine OptiFine M5 / separate instance / PS4 experimental","Experimental / user-compatible Forge mods only","Genuine Joypad + OptiFine M5 / Forge / isolated test worlds"};
  for(int n=0;n<8;n++){text(287,190+n*59,names[n],0,WHITE,1200);text(287,215+n*59,description[n],0,MUTED,1200);}
 }else if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9){
  text(282,218,u.query.empty()?"Search...":u.query,1,MUTED,1041);text(270,271,u.serviceBusy?"Loading...":u.serviceTitle,0,GREEN,1210);
  int start=u.row/4*4;for(int n=0;n<4&&start+n<(int)u.rows.size();n++){const auto&r=u.rows[start+n];auto box=lc_result_rect(n);int bound=(u.tab==8?898:((u.tab==2||u.tab==3)&&u.listKind=="search"?1070:1202));
   text(282,box.y+2,r.title,0,WHITE,bound);text(282,box.y+31,r.version+"  "+r.status+"  "+r.description,0,MUTED,bound);
  }
  if(u.rows.empty()&&!u.serviceBusy){text(288,335,"Use Search to find content for this profile.",0,MUTED);}
  text(437,594,"Results "+number(u.offset+1)+" / "+number(u.totalResults)+"   PS4 compatibility is shown separately",0,MUTED,1055);
 }else if(u.tab==5){
  const char*settings[]={"Java memory","Rename selected profile","Delete profile to recoverable Trash","Repair official Minecraft files","Sign out of Microsoft account","Remember account in PS4 encrypted SaveData","Exit OrbisCraft"};
  for(int n=0;n<7;n++){int y=209+n*47;text(281,y+5,settings[n],0,WHITE,1040);if(n==0&&i)text(1050,y+5,number(i->heap)+" MiB",0,GREEN,1200);if(n==5)text(1125,y+5,u.rememberAccount?"ON":"OFF",0,GREEN);}
 }else if(u.tab==7){
  std::string labels[]={u.accountRequired?"Sign in / retry Microsoft account":"Switch account", "Public client ID: "+(u.accountId.empty()?std::string("Not configured"):u.accountId),"Registered application: "+u.accountName,"Private development: "+std::string(u.privateDevelopment?"Enabled":"Disabled"),"Private override ID: "+(u.overrideId.empty()?std::string("Not configured"):u.overrideId),"Override application: "+(u.overrideName.empty()?std::string("Not configured"):u.overrideName),"Selected provider: "+std::string(u.useOverride?"Private override":"OrbisCraft registration"),"Sign out / remove saved credentials","Run public HTTPS checks"};
  for(int n=0;n<9;n++)text(281,181+n*45,labels[n],0,WHITE,1202);
 }else if(u.tab==4){
  text(285,215,u.serviceBusy?"Download in progress":"Latest download / operation",1);for(int n=0;n<4&&n*72<(int)u.serviceMessage.size();n++)text(285,269+n*25,u.serviceMessage.substr(n*72,72),0,MUTED,1203);
  text(285,477,"Downloads verify file hashes and install transactionally.",0,MUTED);text(285,521,"Cancel leaves the existing instance and saves intact.",0,MUTED);
 }
 if(!u.message.empty()){roundbox(268,638,946,39,8,0xff38383e);text(282,644,u.message,0,WHITE,1205);}
 rect(265,684,950,1,0xff393940);button(282,704,0,GREEN);text(302,687,"Select",0,MUTED);button(416,704,1,0xffff9aa7);text(436,687,"Back",0,MUTED);text(565,687,"Triangle: Play / Search   Options: Settings",0,MUTED,1210);
 if(u.modal){
  rect(265,136,960,497,0xff17181b);roundbox(295,153,924,467,14,PANEL);
  text(321,169,u.modal==7?"Exit OrbisCraft?":u.modal==3?"Delete this profile?":u.modal==5?"Search":u.modal==4?"Rename profile":"Name your profile",1);
  // Modal targets are redrawn above the modal scrim using the same layout.
  for(const auto&t:targets){auto r=t.rect;roundbox(r.x,r.y,r.w,r.h,8,t.id==LC_ACCEPT||t.id==LC_DELETE?GREEN:0xff35353c);if(!t.label.empty())text(r.x+14,r.y+9,t.label,t.id==LC_KEY?1:0,t.id==LC_ACCEPT||t.id==LC_DELETE?BG:WHITE,r.x+r.w-8);}
  if(u.modal==3||u.modal==7){text(321,269,u.modal==3?"The profile moves to recoverable Trash. No world is erased.":"Your worlds and account settings remain saved.",0,MUTED,1178);text(321,321,"Cross: confirm     Circle: cancel",0,MUTED);}
  else{text(336,235,u.edit+"_",1,WHITE,1180);for(const auto&t:targets)if(t.id==LC_KEY&&t.value==u.key){auto r=t.rect;rect(r.x,r.y,r.w,3,GREEN);}}
 }
 if(busy){roundbox(280,210,936,310,16,PANEL);text(312,239,u.serviceTitle.empty()?"Preparing profile safely":u.serviceTitle,1);text(312,322,number(u.copiedFiles)+" files / "+number(u.copiedBytes/1048576)+" MiB",1,GREEN);text(312,405,"Existing profiles and worlds stay untouched.",0,MUTED);}
}
void lc_navigate(LcUi&u,const LcStore&s,int tab){u.tab=tab;u.rows.clear();u.listKind.clear();u.query.clear();u.offset=0;u.row=0;u.navFocus=false;if(tab==0)u.profile=false;if(tab==2||tab==3||tab==6||tab==8||tab==9)lc_search(u,s);}
void lc_profile_action(LcUi&u,const LcStore&s,int action){u.profile=true;u.profileAction=action;int tabs[]={0,8,2,5,6,0};u.tab=tabs[std::max(0,std::min(5,action))];u.rows.clear();u.listKind.clear();u.row=0;u.offset=0;u.query.clear();if(u.tab==2||u.tab==8||u.tab==6)lc_search(u,s);}
int lc_input(LcUi&u,LcStore&s,uint32_t b,LcInstance*out){
 if(u.modal){
  if(b&LC_CIRCLE){u.modal=0;return 0;}
  if(u.modal==7){if(b&(LC_CROSS|LC_TRIANGLE))return 2;return 0;}
  if(u.modal==3){if(b&LC_CROSS){int e=s.count?lc_trash(&s,&s.items[u.selected]):0;u.message=e?s.error:"Moved to recoverable Trash";u.selected=std::min(u.selected,std::max(0,s.count-1));u.profile=false;u.tab=0;u.modal=0;}return 0;}
  if(b&LC_LEFT)u.key=(u.key+39)%40;if(b&LC_RIGHT)u.key=(u.key+1)%40;if(b&LC_UP)u.key=(u.key+30)%40;if(b&LC_DOWN)u.key=(u.key+10)%40;
  if((b&LC_CROSS)&&u.edit.size()<48)u.edit+=keys[u.key];if((b&LC_SQUARE)&&!u.edit.empty())u.edit.pop_back();
  if(b&LC_TRIANGLE){int e=0,modal=u.modal;if(modal==5){u.modal=0;u.query=u.edit;u.offset=0;lc_search(u,s);return 0;}
   if(modal==6){u.modal=0;if(u.accountRow==1)u.accountId=u.edit;if(u.accountRow==2)u.accountName=u.edit;if(u.accountRow==4)u.overrideId=u.edit;if(u.accountRow==5)u.overrideName=u.edit;e=lc_account_save(u,s);u.message=e?"Could not save public account settings":"Public settings saved";return 0;}
   if(u.edit.empty()){u.message="Enter a profile name";return 0;}u.modal=0;
   if(modal==2){if(!s.count)return 0;*out=s.items[u.selected];return 3;}
   if(modal==4)e=s.count?lc_rename(&s,&s.items[u.selected],u.edit.c_str()):EINVAL;
   else e=lc_create_template(&s,u.edit.c_str(),u.createKind,out);
   u.message=e?s.error:"Profile ready";if(!e&&modal!=4)for(int n=0;n<s.count;n++)if(!strcmp(s.items[n].id,out->id))u.selected=n;u.profile=true;u.tab=0;
  }return 0;
 }
 if(b&LC_OPTIONS){u.tab=5;u.profile=s.count>0;u.navFocus=false;return 0;}
 if(b&LC_L1){u.navFocus=!u.navFocus;for(int n=0;n<6;n++)if(LC_NAV_TABS[n]==u.tab)u.navIndex=n;return 0;}
 if(b&LC_R1){u.navFocus=false;if(u.tab==0&&!u.profile){u.tab=1;u.createKind=1;}else if(u.profile)u.toolbarFocus=!u.toolbarFocus;return 0;}
 if(u.navFocus){if(b&LC_UP)u.navIndex=(u.navIndex+5)%6;if(b&LC_DOWN)u.navIndex=(u.navIndex+1)%6;if(b&LC_CROSS){u.profile=false;lc_navigate(u,s,LC_NAV_TABS[u.navIndex]);}if(b&LC_CIRCLE)u.navFocus=false;return 0;}
 if(u.profile&&u.toolbarFocus){if(b&LC_LEFT)u.profileAction=(u.profileAction+5)%6;if(b&LC_RIGHT)u.profileAction=(u.profileAction+1)%6;if(b&LC_CIRCLE)u.toolbarFocus=false;if(b&LC_DOWN)u.toolbarFocus=false;if(b&LC_CROSS){if(u.profileAction==0){u.toolbarFocus=false;u.tab=0;return lc_input(u,s,LC_TRIANGLE,out);}if(u.profileAction==5){u.toolbarFocus=false;u.tab=0;return lc_input(u,s,LC_SQUARE,out);}lc_profile_action(u,s,u.profileAction);u.toolbarFocus=false;}return 0;}
 if(b&LC_CIRCLE){if((u.tab==2||u.tab==3)&&(u.listKind=="details"||u.listKind=="versions")){u.offset=0;lc_search(u,s);return 0;}if(u.profile){if(u.tab!=0){u.tab=0;return 0;}u.profile=false;return 0;}if(u.tab!=0){lc_navigate(u,s,0);return 0;}u.modal=7;return 0;}
 if((b&LC_TRIANGLE)&&u.tab==0&&s.count){if(u.serviceBusy){u.message="Wait for the current download before playing";return 0;}*out=s.items[u.selected];int e=lc_select(&s,out,0);if(!e)return 1;u.message=s.error;return 0;}
 if(u.tab==0){
  if((b&LC_SQUARE)&&s.count){u.edit=(std::string(s.items[u.selected].name)+" Copy").substr(0,48);u.modal=2;return 0;}
  if(u.profile){if(b&LC_LEFT)u.profileAction=(u.profileAction+5)%6;if(b&LC_RIGHT)u.profileAction=(u.profileAction+1)%6;if(b&LC_CROSS){if(u.profileAction==0)return lc_input(u,s,LC_TRIANGLE,out);if(u.profileAction==5)return lc_input(u,s,LC_SQUARE,out);lc_profile_action(u,s,u.profileAction);}if(b&LC_DOWN)lc_profile_action(u,s,1);}
  else{if((b&LC_LEFT)&&u.selected>0)u.selected--;if((b&LC_RIGHT)&&u.selected+1<s.count)u.selected++;if(b&LC_UP){if(u.selected>=3)u.selected-=3;else u.navFocus=true;}if((b&LC_DOWN)&&u.selected+3<s.count)u.selected+=3;if((b&LC_CROSS)&&s.count){u.profile=true;u.profileAction=0;}}
 }else if(u.tab==1){if(b&LC_UP)u.createKind=(u.createKind+7)%8;if(b&LC_DOWN)u.createKind=(u.createKind+1)%8;if(b&LC_CROSS){const char*names[]={"New Adventure","Fabulously Optimized","Fabric Custom","Minecraft 1.8.9 Vanilla","Minecraft 1.8.9 Forge","Minecraft 1.8.9 Optimized","Minecraft 1.8.9 Forge Custom","Minecraft 1.8.9 Controller"};u.edit=names[u.createKind];u.modal=1;u.key=0;}}
 else if(u.tab==5){
  if(b&LC_UP)u.setting=(u.setting+6)%7;if(b&LC_DOWN)u.setting=(u.setting+1)%7;
  if(b&LC_CROSS){if(u.setting==6){u.modal=7;return 0;}if(u.setting==4){int c=lc_account_signout(s);if(!c)return 4;u.message="Could not remove saved credentials";}
   if(u.setting==5){bool next=!u.rememberAccount;int c=lc_account_storage(s,next);if(!c&&!next)c=lc_account_signout(s);if(!c)u.rememberAccount=next;u.message=c?"Could not save account storage preference":next?"Remember account enabled":"Memory-only session selected";}
   if(s.count&&u.setting<4){auto i=s.items[u.selected];if(u.setting==0){int e=lc_memory(&s,&i,i.heap==1536?2048:1536);u.message=e?s.error:"Memory saved. Keep native/GPU headroom.";}if(u.setting==1){u.edit=i.name;u.modal=4;u.key=0;}if(u.setting==2)u.modal=3;if(u.setting==3&&!u.serviceBusy){u.listKind="repair";u.requestAction="minecraft.repair";u.request="{\"schema\":1,\"action\":\"minecraft.repair\",\"version\":\""+std::string(i.minecraft)+"\"}";u.message="Verifying official files; saves are untouched";}}
  }
 }else if(u.tab==4){if(b&LC_CROSS)u.serviceControl=1;if(b&LC_SQUARE)u.serviceControl=2;if(b&LC_TRIANGLE)u.serviceControl=3;}
 else if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9){
  if(b&256)lc_page(u,s,-1);if(b&512)lc_page(u,s,1);if(b&LC_UP)u.row=std::max(0,u.row-1);if(b&LC_DOWN)u.row=std::min(std::max(0,(int)u.rows.size()-1),u.row+1);
  if(b&LC_TRIANGLE){if(u.tab==8){lc_row_action(u,s,3);return 0;}u.edit=u.query;u.modal=5;u.key=0;}
  if(b&LC_SQUARE)lc_row_action(u,s,u.tab==8?2:3);
  if(b&LC_CROSS){if(u.rows.empty())lc_search(u,s);else lc_row_action(u,s,1);}
 }else if(u.tab==7){if(b&LC_UP)u.accountRow=(u.accountRow+8)%9;if(b&LC_DOWN)u.accountRow=(u.accountRow+1)%9;if(b&LC_CROSS){int c=0;if(u.accountRow==0)return 4;
  if(u.accountRow==1||u.accountRow==2||u.accountRow==4||u.accountRow==5){u.edit=u.accountRow==1?u.accountId:u.accountRow==2?u.accountName:u.accountRow==4?u.overrideId:u.overrideName;u.modal=6;u.key=0;}
  if(u.accountRow==3){u.privateDevelopment=!u.privateDevelopment;if(!u.privateDevelopment)u.useOverride=false;c=lc_account_save(u,s);u.message=c?"Could not save settings":"Private development choice saved";}
  if(u.accountRow==6){if(!u.privateDevelopment)u.message="Enable Private Development to select a third-party registration";else{u.useOverride=!u.useOverride;c=lc_account_save(u,s);u.message=c?"Could not save provider":"Provider is identified on the QR screen";}}
  if(u.accountRow==7){c=lc_account_signout(s);if(!c)return 4;u.message="Could not remove saved credentials";}
  if(u.accountRow==8&&!u.serviceBusy){u.listKind="network";u.requestAction="network.probe";u.request="{\"schema\":1,\"action\":\"network.probe\"}";u.message="Checking public HTTPS endpoints";}
 }}return 0;
}
void lc_draw_failure(uint32_t*p,const unsigned char*f,int code){pix=p;font=f;rect(0,0,1280,720,BG);roundbox(70,130,1140,440,16,PANEL);text(106,165,"OrbisCraft could not start this game",1,GREEN);text(106,243,"Error code: "+number(code)+". The specific failure is preserved in the run logs.",0,WHITE,1170);text(106,311,"Your profile, worlds and installed mods were not reset.",0,MUTED);text(106,407,"Cross / Enter / left click: return to launcher",0,GREEN);text(106,458,"Circle / Escape / right click: close",0,MUTED);}

void lc_draw_loading(uint32_t*p,const unsigned char*f,int fabric,int phase,uint64_t elapsed,uint64_t age){
 pix=p;font=f;rect(0,0,1280,720,BG);rect(0,0,1280,7,GREEN);
 text(82,68,"ORBISCRAFT",2);text(85,144,"Starting selected Minecraft instance",1,WHITE);
 const char*stages[]={"Preparing native runtime","Checking runtime files","Starting Java 17 C1","Preparing game libraries","Checking Minecraft installation","Starting Fabric and mods"};
 const char*label=stages[std::max(0,std::min(5,phase))];if(phase==5&&!fabric)label="Starting Minecraft";
 roundbox(80,238,1120,220,14,PANEL);text(108,267,label,1,GREEN);
 char times[160];snprintf(times,sizeof(times),"Elapsed: %llu:%02llu     Current stage: %llu seconds",(unsigned long long)(elapsed/60000000),(unsigned long long)(elapsed/1000000%60),(unsigned long long)(age/1000000));text(108,330,times,0,WHITE);
 // Indeterminate activity animation. Its position is not a completion percentage.
 int active=(elapsed/250000)%8;for(int n=0;n<8;n++)roundbox(109+n*39,395,26,12,5,n==active?GREEN:0xff55555c);
 text(85,512,"Waiting for Minecraft's first video frame.",0,MUTED);
 text(85,555,"Startup stages update when the runtime reports them.",0,MUTED);
 text(85,642,"First launch with a modpack can take longer.",0,MUTED);
}
