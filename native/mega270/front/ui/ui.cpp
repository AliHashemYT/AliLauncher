// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.70: plain-language launcher with a single focus; upstream notices remain intact.
#include "ui.h"
#include "artwork.h"
#include "font.h"
#include "ui_layout.h"
#include <algorithm>
#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
static std::string lc_json(const std::string&s){std::string r="\"";for(unsigned char c:s){if(c=='"'||c=='\\')r+='\\';if(c>=32)r+=c;}return r+'"';}
static uint32_t*pix;static const unsigned char*font;
static int textClipLeft=0,textClipTop=0,textClipRight=1280,textClipBottom=720;
static const uint32_t BG=0xff0e1317,SIDE=0xff131b22,PANEL=0xff202a32,RAISED=0xff2b3844,FOCUS=0xff0c5f55,MUTED=0xffb4c2c6,WHITE=0xfff2f8f7,GREEN=0xff3ce1cd,RED=0xffff8d8d;
static void rect(int x,int y,int w,int h,uint32_t c){for(int b=std::max(0,y);b<std::min(720,y+h);b++)for(int a=std::max(0,x);a<std::min(1280,x+w);a++)pix[b*1280+a]=c;}
static void roundbox(int x,int y,int w,int h,int r,uint32_t c){rect(x+r,y,w-2*r,h,c);rect(x,y+r,w,h-2*r,c);for(int b=0;b<r;b++)for(int a=0;a<r;a++)if((r-a)*(r-a)+(r-b)*(r-b)<=r*r){rect(x+a,y+b,1,1,c);rect(x+w-1-a,y+b,1,1,c);rect(x+a,y+h-1-b,1,1,c);rect(x+w-1-a,y+h-1-b,1,1,c);}}
static void frame(int x,int y,int w,int h,int t,uint32_t c){rect(x,y,w,t,c);rect(x,y+h-t,w,t,c);rect(x,y,t,h,c);rect(x+w-t,y,t,h,c);}
static int text(int x,int y,const std::string&t,int size=0,uint32_t c=WHITE,int limit=1250){
 for(unsigned char ch:t){if((ch&0xc0)==0x80)continue;if(ch<32||ch>126)ch='?';const auto&g=LC_GLYPHS[size][ch-32];if(x+g.advance>limit)break;
  for(int b=0;b<g.h;b++)for(int a=0;a<g.w;a++){int px=x+g.left+a,py=y+g.top+b;if(px<textClipLeft||px>=textClipRight||py<textClipTop||py>=textClipBottom)continue;unsigned alpha=font[g.offset+b*g.w+a];if(!alpha)continue;uint32_t old=pix[py*1280+px],v=0xff000000;for(int shift=0;shift<24;shift+=8)v|=((((c>>shift)&255)*alpha+((old>>shift)&255)*(255-alpha))/255)<<shift;pix[py*1280+px]=v;}
  x+=g.advance;}
 return x;
}
static void line(int x,int y,int xx,int yy,uint32_t c){int dx=abs(xx-x),sx=x<xx?1:-1,dy=-abs(yy-y),sy=y<yy?1:-1,e=dx+dy;for(;;){rect(x,y,2,2,c);if(x==xx&&y==yy)break;int q=e*2;if(q>=dy){e+=dy;x+=sx;}if(q<=dx){e+=dx;y+=sy;}}}
// DualShock buttons: 0 Cross, 1 Circle, 2 Square, 3 Triangle.
static void button(int x,int y,int kind){
 for(int b=-14;b<=14;b++)for(int a=-14;a<=14;a++)if(a*a+b*b<=196)rect(x+a,y+b,1,1,0xff26313a);
 if(kind==0){line(x-6,y-6,x+5,y+5,0xff8fb4ff);line(x+5,y-6,x-6,y+5,0xff8fb4ff);}
 if(kind==1)for(int i=0;i<40;i++){float a=i*6.2831853f/40,b=(i+1)*6.2831853f/40;line(x-1+int(cosf(a)*7),y-1+int(sinf(a)*7),x-1+int(cosf(b)*7),y-1+int(sinf(b)*7),0xffff8d8d);}
 if(kind==2)frame(x-7,y-7,14,14,2,0xffff9fe0);
 if(kind==3){line(x,y-8,x+7,y+4,GREEN);line(x+7,y+4,x-8,y+4,GREEN);line(x-8,y+4,x-1,y-8,GREEN);}
}
static const char*keys="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_.";
static std::string number(long long n){return std::to_string(n);}
#include "ali_draw.inc"

bool ali_pick_downloadable(LcUi&u,const LcStore&s){
 if(s.count&&ali_can_download_mods(s.items[u.selected]))return true;
 for(int n=0;n<s.count;n++)if(ali_can_download_mods(s.items[n])){u.selected=n;return true;}
 return false;
}
void lc_navigate(LcUi&u,const LcStore&s,int tab){
 u.tab=tab;u.rows.clear();u.listKind.clear();u.query.clear();u.offset=0;u.row=0;u.navFocus=u.toolbarFocus=false;u.profile=false;u.listFailed=u.reloadList=false;u.jobNote.clear();u.focusAuto=true;u.focusPage.clear();
 u.listRow.clear();if(tab!=6)u.versionNews=0;
 if(tab==2)ali_pick_downloadable(u,s); // mods can only go into a 1.20.1 Fabric game
 if(tab==2||tab==3||tab==6||tab==8||tab==9)lc_search(u,s);
}
void lc_profile_action(LcUi&u,const LcStore&s,int action){
 if(action==2&&u.contentCategory>0&&u.contentCategory<4&&u.tab==8){u.tab=10;u.listKind="content-import";u.rows.clear();ali_request(u,"content.importList",s);return;}
 u.profile=true;u.profileAction=action;
 if(action==1||action==6||action==7){LcInstance none;ali_action(ALI_CATEGORY,action==1?0:action==6?4:2,u,const_cast<LcStore&>(s),&none);return;}
 const int tabs[]={0,8,2,5,0,0};u.tab=tabs[std::max(0,std::min(5,action))];u.rows.clear();u.listKind.clear();u.row=0;u.offset=0;u.query.clear();if(u.tab==2)lc_search(u,s);
}
int lc_input(LcUi&u,LcStore&s,uint32_t b,LcInstance*out){
 if(u.modal){
  if(b&LC_CIRCLE){u.modal=0;u.deleteWhenFree=false;return 0;}
  if(u.modal==16){if(b&LC_CROSS)u.modal=0;return 0;}
  if(u.modal==14){if(b&LC_CROSS){u.nativeExperimentRequest=1;u.modal=0;}return 0;}
  if(u.modal==13){if(b&LC_CROSS){u.modal=0;ali_request(u,"logs.sanitizedExport",s,"\"contentId\":"+lc_json(u.usbPending)+",\"reviewSha256\":"+lc_json(u.projectId)+",\"confirmSanitizedExport\":true");}return 0;}
  if(u.modal==12){if(b&LC_SQUARE)u.fmOverwrite=!u.fmOverwrite;if(b&LC_CROSS)ali_fm_confirm(u,s);return 0;}
  if(u.modal==10){if(b&LC_LEFT)u.key=(u.key+2)%3;else if(b&LC_RIGHT)u.key=(u.key+1)%3;if(b&LC_CROSS){if(u.key==2)u.modal=0;else ali_action(ALI_MEMORY_APPLY,u.key?2048:1536,u,s,out);}return 0;}
  if(u.modal==9){if(b&LC_CROSS)ali_usb_confirm(u,s);return 0;}
  if(u.modal==15){if(b&LC_CROSS){u.modal=0;ali_request(u,"content.remove",s,"\"contentId\":"+lc_json(u.usbPending));}return 0;}
  if(u.modal==7){if(b&(LC_CROSS|LC_TRIANGLE))return 2;return 0;}
  if(u.modal==3){if((b&LC_CROSS)&&u.quietBusy){u.deleteWhenFree=true;return 0;} // the background job of this game stops first
   if(b&LC_CROSS){std::string name=s.count?s.items[u.selected].name:"";s.error[0]=0;int e=s.count?lc_trash(&s,&s.items[u.selected]):0;
    u.message=e?(*s.error?ali_plain(s.error):"This game could not be deleted. Try again."):"Deleted "+name+". To bring it back: Settings, Deleted games.";u.selected=std::min(u.selected,std::max(0,s.count-1));u.profile=false;u.tab=0;u.modal=0;}return 0;}
  if(b&LC_LEFT)u.key=(u.key+39)%40;if(b&LC_RIGHT)u.key=(u.key+1)%40;if(b&LC_UP)u.key=(u.key+30)%40;if(b&LC_DOWN)u.key=(u.key+10)%40;
  if((b&LC_CROSS)&&u.edit.size()<48)u.edit+=keys[u.key];if((b&LC_SQUARE)&&!u.edit.empty())u.edit.pop_back();
  if(b&LC_TRIANGLE){int e=0,modal=u.modal;if(modal==5){u.modal=0;u.query=u.edit;u.offset=0;if(u.tab==6){u.rows.clear();u.listRow.clear();}lc_search(u,s);return 0;}
   if(modal==6){u.modal=0;if(u.accountRow==1)u.accountId=u.edit;if(u.accountRow==2)u.accountName=u.edit;if(u.accountRow==4)u.overrideId=u.edit;if(u.accountRow==5)u.overrideName=u.edit;e=lc_account_save(u,s);u.message=e?"That could not be saved":"Saved";return 0;}
   if(modal==11){ali_fm_name(u,s);return 0;}
   if(modal==8){ali_group_save(u,s);u.modal=0;return 0;}
   if(u.edit.empty()){u.message="Type a name first";return 0;}u.modal=0;
   if(modal==2){if(!s.count)return 0;*out=s.items[u.selected];return 3;}
   if(modal==1&&u.createKind==10){ // first the files, then the game: a stopped download leaves no half-made game
    if(ali_games_full(u,s))return 0;if(u.serviceBusy){u.message="Something is still running. Wait for it, or stop it in Downloads.";return 0;}
    const std::string name=u.edit;lc_navigate(u,s,4);u.requestAction="game.install";u.request="{\"schema\":1,\"action\":\"game.install\",\"version\":"+lc_json(u.createVersion)+",\"name\":"+lc_json(name)+"}";
    u.serviceTitle="Getting Minecraft "+u.createVersion;u.serviceMessage="Looking what is needed...";u.message="You can stop any time. The next try goes on from there.";return 0;}
   if(modal==1)return 6; // the platform makes it in the background and then opens its page
   s.error[0]=0;e=s.count?lc_rename(&s,&s.items[u.selected],u.edit.c_str()):EINVAL;
   u.message=e?(*s.error?ali_plain(s.error):"That did not work. Try again."):"Renamed";
  }return 0;
 }
 if((u.listKind=="fm-diagnostics"||u.listKind=="fm-trash")&&(b&LC_CIRCLE)){u.listKind="fm-browser";ali_fm_refresh(u,s);return 0;}
 if(u.listKind=="fm-browser"){
  if(b&LC_CIRCLE){ // up one folder, or out of the page from the top one
   const auto&path=u.fmPath[u.fmPane];if(!u.serviceBusy&&(path.empty()||(u.fmPane&&path==u.fmRoot[1]))){u.listKind.clear();u.rows.clear();u.tab=0;u.profile=s.count>0;return 0;}
   ali_fm_back(u,s);return 0;}
  if(b&LC_LEFT)u.fmPane=0;if(b&LC_RIGHT)u.fmPane=1;
  auto&at=u.fmIndex[u.fmPane];const int last=std::max(0,(int)u.fmRows[u.fmPane].size()-1);if(b&LC_UP)at=std::max(0,at-1);if(b&LC_DOWN)at=std::min(last,at+1);
  if(b&256)at=std::max(0,at-ALI_FM_ROWS);if(b&512)at=std::min(last,at+ALI_FM_ROWS);
  if(b&LC_SQUARE)ali_action(ALI_FM_CHECK,u.fmPane*2048+at,u,s,out);
  if(b&LC_CROSS)ali_action(ALI_FM_ROW,u.fmPane*2048+at,u,s,out);
  if(b&LC_TRIANGLE)ali_action(ALI_FM_COPY,0,u,s,out);
  if(b&LC_OPTIONS)ali_action(ALI_FM_PASTE,0,u,s,out);
  return 0;
 }
 if(u.listKind=="usb-browse"||u.listKind=="usb-world-target"||u.listKind=="usb-result"){
  if(b&LC_CIRCLE){ali_usb_back(u,s);return 0;}
  if((b&LC_TRIANGLE)&&u.listKind=="usb-browse"){ali_usb_list(u,s,"");return 0;}
  if((b&LC_SQUARE)&&u.listKind=="usb-browse"){ali_action(ALI_USB_SELECT,0,u,s,out);return 0;}
 }
 if(b&LC_OPTIONS){lc_navigate(u,s,5);return 0;}
 if(b&LC_CIRCLE){
  if(u.tab==6){if(!u.query.empty()&&!u.serviceBusy){u.query.clear();u.rows.clear();lc_search(u,s);return 0;}lc_navigate(u,s,1);u.backPage="1/-/0/";u.backId=ALI_EVERY;u.backValue=0;return 0;}
  if((u.tab==2||u.tab==3)&&(u.listKind=="details"||u.listKind=="versions")){u.offset=0;u.rows.clear();lc_search(u,s);return 0;}
  if(u.tab==7&&u.accountRequired){u.modal=7;return 0;} // nothing else is open yet
  if((u.tab==9||u.tab==10)&&!u.profile){lc_navigate(u,s,5);return 0;}
  if(u.tab==10&&s.count&&(u.listKind=="content-trash"||u.listKind=="content-import"||u.listKind=="preview"||u.listKind=="sanitized-preview")){if(u.serviceBusy){u.message="Wait a moment, this is still loading";return 0;}u.tab=8;u.rows.clear();u.listKind="content";ali_request(u,"content.list",s);return 0;}
  if(u.profile){if(u.tab!=0){u.tab=0;u.rows.clear();u.listKind.clear();return 0;}u.profile=false;return 0;}
  if(u.tab!=0){lc_navigate(u,s,0);return 0;}u.modal=7;return 0;}
 if((b&LC_TRIANGLE)&&u.tab==0&&s.count){if(u.serviceBusy){u.message="Wait for the download to finish, then press Play. See Downloads.";return 0;}
  *out=s.items[u.selected];s.error[0]=0;int e=lc_select(&s,out,0);if(!e)return 1;u.message=*s.error?ali_plain(s.error):"This game could not be started. Try again.";return 0;}
 if((b&LC_SQUARE)&&u.tab==0&&s.count){u.edit=(std::string(s.items[u.selected].name)+" Copy").substr(0,48);u.modal=2;return 0;}
 if(!(b&LC_CROSS))return 0;
 if(u.tab==0){if(s.count&&!u.profile){u.profile=true;u.profileAction=0;}return 0;}
 if(u.tab==1){if(ali_games_full(u,s))return 0;if(u.createKind==10){if(!u.newestVersion.empty())ali_make_version(u,s,u.newestVersion);return 0;}u.edit=ali_template(u.createKind).name;u.modal=1;u.key=0;return 0;}
 if(u.tab==5){
  if(u.setting==6){u.modal=7;return 0;}
  if(u.setting==4){int c=lc_account_signout(s);if(!c)return 4;u.message="Could not sign out. Try again.";return 0;}
  if(u.setting==5){bool next=!u.rememberAccount;int c=lc_account_storage(s,next);if(!c&&!next)c=lc_account_signout(s);if(!c)u.rememberAccount=next;u.message=c?"That could not be saved":next?"Your login will be remembered":"You will have to sign in every time";return 0;}
  if(s.count){auto i=s.items[u.selected];if(u.setting==0){u.modal=10;u.key=i.heap==2048?1:0;}if(u.setting==1){u.edit=i.name;u.modal=4;u.key=0;}if(u.setting==2)u.modal=3;
   if(u.setting==3){if(u.serviceBusy)u.message="Wait for the current job to finish first";else{u.listKind="repair";u.requestAction="minecraft.repair";u.request="{\"schema\":1,\"action\":\"minecraft.repair\",\"version\":\""+std::string(i.minecraft)+"\"}";u.message="Checking the game files. Your worlds are not touched.";}}}
  return 0;
 }
 if(ali_list_page(u)){if(u.rows.empty())lc_search(u,s);else lc_row_action(u,s,1);return 0;}
 if(u.tab==7){int c=0;if(u.accountRow==0)return 4;
  if(u.accountRow==1||u.accountRow==2||u.accountRow==4||u.accountRow==5){u.edit=u.accountRow==1?u.accountId:u.accountRow==2?u.accountName:u.accountRow==4?u.overrideId:u.overrideName;u.modal=6;u.key=0;}
  if(u.accountRow==3){u.privateDevelopment=!u.privateDevelopment;if(!u.privateDevelopment)u.useOverride=false;c=lc_account_save(u,s);u.message=c?"That could not be saved":"Saved";}
  if(u.accountRow==6){if(!u.privateDevelopment)u.message="Turn on the private development app first";else{u.useOverride=!u.useOverride;c=lc_account_save(u,s);u.message=c?"That could not be saved":"Saved. The app name is shown on the sign-in screen.";}}
  if(u.accountRow==7){c=lc_account_signout(s);if(!c)return 4;u.message="Could not sign out. Try again.";}
  if(u.accountRow==8&&!u.serviceBusy){u.listKind="network";u.requestAction="network.probe";u.request="{\"schema\":1,\"action\":\"network.probe\"}";u.message="Testing your internet...";}
 }return 0;
}
void lc_draw_failure(uint32_t*p,const unsigned char*f,int code){
 pix=p;font=f;rect(0,0,1280,720,BG);roundbox(190,170,900,360,14,PANEL);text(230,200,"The game could not start",2,WHITE);
 text(230,274,"Your worlds and mods are safe. Try again.",1,MUTED,1070);text(230,316,"Minecraft 1.20.1: Options for this game, then Fix game files.",1,MUTED,1070);text(230,372,"Error number "+number(code),0,MUTED);
 button(246,462,0);text(272,449,"Back to the launcher",1);button(596,462,1);text(622,449,"Close",1);
}
static char loadingTitle[64]="Minecraft";
void lc_loading_title(const char*v){if(v&&*v)snprintf(loadingTitle,sizeof(loadingTitle),"Minecraft %s",v);else snprintf(loadingTitle,sizeof(loadingTitle),"Minecraft");}
// The same picture as splash/ali_splash.c, so every version starts alike. fabric 2: the launcher itself is starting.
void lc_draw_loading(uint32_t*p,const unsigned char*f,int fabric,int phase,uint64_t elapsed,uint64_t age){
 (void)age;pix=p;font=f;const uint32_t green=0xff78edbc,white=0xffedf3fb;rect(0,0,1280,720,0xff10151f);rect(0,0,1280,7,green);text(82,60,"AliLauncher",2,green);
 text(82,142,fabric==2?"Starting AliLauncher...":std::string("Starting ")+loadingTitle,2,white);
 static const char*const stages[]={"Checking the game files","Checking the game files","Starting Java","Checking Minecraft","Checking Minecraft","Loading Minecraft"};static const int steps[]={1,1,2,3,3,4};const int at=std::max(0,std::min(5,phase));
 text(82,262,fabric==2?"Getting ready and signing you in":"Step "+number(steps[at])+" of 5: "+stages[at]+(at==5&&fabric?" and mods":""),1,green);
 rect(82,330,1116,22,0xff192230);rect(82+int(elapsed/4000%1056),356,60,4,green); // always moving: the PS4 is alive
 char times[96];snprintf(times,sizeof(times),"%llu:%02llu so far",(unsigned long long)(elapsed/60000000),(unsigned long long)(elapsed/1000000%60));text(82,384,times,1,white);
 text(82,620,fabric==2?"After an update this can take a little longer.":"The first start of a version, or a start with new mods, takes longer.",1,0xff96a7bd);
}
