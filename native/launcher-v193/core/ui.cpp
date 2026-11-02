#include "ui.h"
#include "font.h"
#include <algorithm>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <time.h>
static uint32_t*pix;static const unsigned char*font;
static const uint32_t BG=0xff10151f,PANEL=0xff192230,MUTED=0xff96a7bd,WHITE=0xffedf3fb,GREEN=0xff78edbc;
static void rect(int x,int y,int w,int h,uint32_t c){for(int b=std::max(0,y);b<std::min(720,y+h);b++)for(int a=std::max(0,x);a<std::min(1280,x+w);a++)pix[b*1280+a]=c;}
static void roundbox(int x,int y,int w,int h,int r,uint32_t c){rect(x+r,y,w-2*r,h,c);rect(x,y+r,w,h-2*r,c);for(int b=0;b<r;b++)for(int a=0;a<r;a++)if((r-a)*(r-a)+(r-b)*(r-b)<=r*r){rect(x+a,y+b,1,1,c);rect(x+w-1-a,y+b,1,1,c);rect(x+a,y+h-1-b,1,1,c);rect(x+w-1-a,y+h-1-b,1,1,c);}}
static int text(int x,int y,const std::string&t,int size=0,uint32_t c=WHITE,int limit=1250){for(unsigned char ch:t){if(ch<32||ch>126)ch='?';const auto&g=LC_GLYPHS[size][ch-32];if(x+g.advance>limit)break;for(int b=0;b<g.h;b++)for(int a=0;a<g.w;a++){int px=x+g.left+a,py=y+g.top+b;if(px<0||px>=1280||py<0||py>=720)continue;unsigned alpha=font[g.offset+b*g.w+a];if(!alpha)continue;uint32_t old=pix[py*1280+px],v=0xff000000;for(int shift=0;shift<24;shift+=8)v|=((((c>>shift)&255)*alpha+((old>>shift)&255)*(255-alpha))/255)<<shift;pix[py*1280+px]=v;}x+=g.advance;}return x;}
static void line(int x,int y,int xx,int yy,uint32_t c){int dx=abs(xx-x),sx=x<xx?1:-1,dy=-abs(yy-y),sy=y<yy?1:-1,e=dx+dy;for(;;){rect(x,y,2,2,c);if(x==xx&&y==yy)break;int q=e*2;if(q>=dy){e+=dy;x+=sx;}if(q<=dx){e+=dx;y+=sy;}}}
static void button(int x,int y,int kind,uint32_t c){if(kind==0){line(x-5,y-5,x+5,y+5,c);line(x+5,y-5,x-5,y+5,c);}if(kind==1){for(int i=0;i<40;i++){float a=i*6.2831853f/40,b=(i+1)*6.2831853f/40;line(x+int(cosf(a)*7),y+int(sinf(a)*7),x+int(cosf(b)*7),y+int(sinf(b)*7),c);}}if(kind==2){line(x-7,y-7,x+7,y-7,c);line(x+7,y-7,x+7,y+7,c);line(x+7,y+7,x-7,y+7,c);line(x-7,y+7,x-7,y-7,c);}if(kind==3){line(x,y-8,x+8,y+7,c);line(x+8,y+7,x-8,y+7,c);line(x-8,y+7,x,y-8,c);}}
static void landscape(int x,int y,int w,int h,int seed){for(int k=0;k<h;k++){int b=38+k*20/h;rect(x,y+k,w,1,0xff000000|(b<<16)|((b+18)<<8)|(b+36));}rect(x+w-55,y+24,22,22,0xffe8dca7);for(int layer=0;layer<3;layer++)for(int k=0;k<w;k++){int wave=int(15*sinf((k+seed*37)*.014f)+8*sinf(k*.047f+seed));int top=y+h/2+layer*17+wave;rect(x+k,top,1,y+h-top,layer==0?0xff285161:layer==1?0xff316d68:0xff427a63);}rect(x,y+h-8,w,8,0xff487454);}
static const char* tabs[]={"My Instances","Create Instance","Browse Mods","Browse Modpacks","Downloads","Settings","Game Versions","Account","Installed Mods","Import Modpack"};
static const char* keys="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_.";
static std::string number(long long n){return std::to_string(n);}
void lc_draw(uint32_t*p,const unsigned char*f,LcUi&u,const LcStore&s,bool connected,bool busy){
 pix=p;font=f;rect(0,0,1280,720,BG);rect(0,0,246,720,0xff141c28);roundbox(28,34,40,40,10,GREEN);text(37,35,"O",1,0xff142d2b);text(82,41,"ORBISCRAFT",0);text(30,88,"JAVA ON PS4",0,MUTED,235);
 for(int i=0;i<10;i++){int y=139+i*46;if(u.tab==i)roundbox(16,y-4,214,43,10,PANEL);if(u.tab==i)rect(16,y+3,3,25,GREEN);text(30,y,tabs[i],0,u.tab==i?WHITE:MUTED,230);}
 text(28,638,connected?"GAMEPAD READY":"USB INPUT ACTIVE",0,connected?GREEN:MUTED,235);text(28,670,"CANDIDATE 1.93",0,MUTED,235);
 text(286,34,tabs[u.tab],2);
 if(s.count){const auto&i=s.items[u.selected];text(289,102,std::string(i.minecraft)+" / "+i.loader+" / "+(u.accountRequired?"Microsoft sign-in required":"Verified account / Licensed Java"),0,MUTED);}else text(289,102,"Choose an instance. Licensed play requires verified ownership.",0,MUTED);
 if(u.tab==0){
  text(289,154,"YOUR WORLDS. YOUR OWN SPACE.",0,GREEN);int start=(u.selected/3)*3;
  for(int col=0;col<3;col++){int idx=start+col,x=288+col*316,y=201;if(idx>=s.count)break;const auto&i=s.items[idx];bool active=idx==u.selected;roundbox(x-3,y-3,298,334,15,active?GREEN:PANEL);roundbox(x,y,292,328,12,PANEL);landscape(x+10,y+10,272,112,idx+2);text(x+17,y+133,i.name,1,WHITE,x+278);text(x+17,y+177,std::string(i.minecraft)+" / "+i.loader,0,MUTED,x+278);text(x+17,y+208,number(i.heap)+" MiB / "+number(i.mods)+" mods",0,MUTED,x+278);text(x+17,y+240,i.compatibility,0,!strcmp(i.compatibility,"verified")?GREEN:0xffffbe86,x+278);roundbox(x+15,y+275,262,38,8,active?GREEN:0xff273444);text(x+104,y+276,"Play",0,active?BG:WHITE);}
  if(!s.count){text(312,252,"Make room for your next adventure.",1);text(312,308,"Choose Create Instance to get started.",0,MUTED);}
  if(s.count){char when[64]="Never played";time_t played=(time_t)s.items[u.selected].lastPlayed;if(played>0){struct tm*parts=localtime(&played);if(parts)strftime(when,sizeof(when),"%d %b %Y  %H:%M",parts);}text(290,551,std::string("Last played: ")+when,0,MUTED);}
  if(u.message.empty())text(290,594,"Separate saves and settings. Shared verified game libraries.",0,MUTED);

 }else if(u.tab==1){
  const char*names[]={"Vanilla","Fabric Optimized","Fabric Custom"};
  const char*descs[]={"Native compatibility baseline. 1536 MiB.","Genuine Fabric + upstream Controlify. PS4 validation pending.","Real Fabric with an isolated mods directory. 2048 MiB."};
  for(int i=0;i<3;i++){int y=174+i*124;roundbox(289,y,936,102,12,u.createKind==i?0xff27413e:PANEL);text(314,y+12,names[i],1,WHITE);text(314,y+57,descs[i],0,MUTED);}
 }else if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9){
  roundbox(289,163,936,64,10,PANEL);text(312,174,u.query.empty()?"Search - Enter to load catalog":u.query,1,MUTED);
  text(290,233,u.serviceBusy?"Loading over verified HTTPS...":u.serviceTitle,0,GREEN,1205);
  int start=u.row/4*4;for(int n=0;n<4&&start+n<(int)u.rows.size();n++){int idx=start+n,y=273+n*69;const auto&r=u.rows[idx];roundbox(289,y,936,62,8,u.row==idx?0xff29423f:PANEL);text(305,y+2,r.title,0,WHITE,875);text(880,y+2,r.status,0,MUTED,1060);if(u.listKind=="search"&&(u.tab==2||u.tab==3)){roundbox(1070,y+10,141,42,8,GREEN);text(1084,y+16,"Install",0,BG,1204);}text(305,y+30,r.version+"  "+r.description,0,MUTED,(u.listKind=="search"&&(u.tab==2||u.tab==3))?1055:1210);}
  if(u.rows.empty()&&!u.serviceBusy)text(310,302,"Enter a search or press Cross to load results.",0,MUTED);
  if((u.tab==2||u.tab==3)&&u.listKind=="search"){roundbox(289,548,160,29,7,PANEL);text(303,548,"L2 Previous",0,MUTED,446);roundbox(1065,548,160,29,7,PANEL);text(1080,548,"R2 Next",0,MUTED,1215);text(484,548,"Page "+std::to_string(u.offset/20+1)+" / "+std::to_string((u.totalResults+19)/20)+"  Square: Install  Triangle: Search",0,MUTED,1040);}else text(290,555,u.tab==8?"Cross enable/disable / Square uninstall / Triangle update":u.tab==6?"Square search / Triangle filters / Left sort / Cross assign":"Cross details/install / Triangle search / Left-Right categories",0,MUTED,1215);
 }else if(u.tab==4){
  roundbox(289,182,936,350,14,PANEL);text(316,212,u.serviceBusy?"Download / service active":"Latest operation",1);for(int k=0;k<3&&k*75<(int)u.serviceMessage.size();k++)text(316,264+k*30,u.serviceMessage.substr(k*75,75),0,MUTED,1205);const char*dl[]={"Pause","Cancel","Retry","Recover lock"};for(int k=0;k<4;k++){roundbox(306+k*218,365,208,56,8,0xff29423f);text(320+k*218,377,dl[k],0,WHITE,510+k*218);}text(316,457,"Verified downloads / isolated installs / rollback on failure",0,GREEN);
 }else if(u.tab==5){
  const LcInstance*i=s.count?&s.items[u.selected]:nullptr;
  text(289,169,i?std::string("Selected: ")+i->name:"No instance selected",1);
  const char* settings[]={"Memory: baseline / experimental","Safe Mode: ignore user mods","Rename instance","Delete to recoverable trash","Repair official Minecraft files","Sign out of Microsoft account","Remember account (PS4 encrypted save)"};
  for(int row=0;row<7;row++){int y=210+row*48;roundbox(289,y-4,936,44,9,u.setting==row?0xff29423f:PANEL);text(311,y+3,settings[row],0);if(row==0&&i)text(1030,y+3,number(i->heap)+" MiB",0,GREEN);if(row==1)text(1120,y+3,u.safe?"ON":"OFF",0,GREEN);if(row==6)text(1120,y+3,u.rememberAccount?"ON":"OFF",0,GREEN);}
  text(290,552,"3-4 GiB locked: native / GPU headroom is not proven.",0,0xffffbe86);
 }else if(u.tab==7){
  const std::string labels[]={std::string(u.accountRequired?"Sign in / retry Microsoft account":"Switch account / sign in again"),"OrbisCraft client ID: "+(u.accountId.empty()?"Not configured":u.accountId),"Registered application: "+u.accountName,"Private development: "+std::string(u.privateDevelopment?"Enabled":"Disabled"),"Private override ID: "+(u.overrideId.empty()?"Not configured":u.overrideId),"Override application: "+(u.overrideName.empty()?"Not configured":u.overrideName),"Selected provider: "+std::string(u.useOverride?"Private override (identified on QR page)":"OrbisCraft owned registration"),"Sign out / delete encrypted refresh token","Run public HTTPS checks (no sign-in)"};
  for(int row=0;row<9;row++){int y=165+row*43;roundbox(289,y,936,39,8,u.accountRow==row?0xff29423f:PANEL);text(306,y+4,labels[row],0,WHITE,1205);}
  text(291,555,"Microsoft's consent page must show the expected registered application.",0,0xffffbe86,1215);
 }
 rect(269,643,974,1,0xff293648);button(300,680,0,GREEN);text(319,663,"Select",0,MUTED);button(430,680,1,0xffff9aa7);text(449,663,"Back",0,MUTED);button(553,680,2,0xffd8b5ff);text(572,663,(u.tab==2||u.tab==3)&&u.listKind=="search"?"Install":u.tab==8?"Uninstall":u.tab==0?"Clone":"",0,MUTED);text(740,663,"L1 / R1  Pages",0,MUTED);text(1030,663,"OPTIONS  Exit",0,MUTED);
 if(!u.message.empty()){roundbox(287,580,936,52,10,0xff2b3d50);text(307,588,u.message,0,WHITE,1205);}
 if(u.modal){
  rect(270,136,974,503,0xff111a27);roundbox(295,153,924,467,16,PANEL);text(321,170,u.modal==3?"Delete this instance?":u.modal==2?"Clone instance":"Name your instance",1);
  if(u.modal==3){text(321,251,"Saves move to recoverable launcher trash.",0,MUTED);text(321,300,"Your original 1.83 worlds are never touched.",0,MUTED);text(321,406,"Cross: confirm     Circle: cancel",1,0xffffbe86);}
  else{
   roundbox(321,225,870,56,10,0xff0f1722);text(339,233,u.edit+"_",1);
   for(int k=0;k<40;k++){int x=321+(k%10)*87,y=304+(k/10)*57;roundbox(x,y,75,46,7,u.key==k?GREEN:0xff273444);text(x+26,y+3,std::string(1,keys[k]),1,u.key==k?BG:WHITE);}
   text(322,554,"Cross: type   Square: erase   Triangle: done   Circle: cancel",0,MUTED);
  }
 }
 if(busy){roundbox(289,200,936,350,18,PANEL);text(325,234,"Making a safe copy",2);text(325,332,number(u.copiedFiles)+" files  /  "+number(u.copiedBytes/1048576)+" MiB",1,GREEN);text(325,403,"Original files stay untouched. Please leave the app open.",0,MUTED);}
}
int lc_input(LcUi&u,LcStore&s,uint32_t b,LcInstance*out){
 u.message.clear();if(u.modal){
  if(b&LC_CIRCLE){u.modal=0;return 0;}
  if(u.modal==3){if(b&LC_CROSS){int e=s.count?lc_trash(&s,&s.items[u.selected]):0;u.message=e?s.error:"Moved to recoverable trash";u.selected=std::min(u.selected,std::max(0,s.count-1));u.modal=0;}return 0;}
  if(b&LC_LEFT)u.key=(u.key+39)%40;if(b&LC_RIGHT)u.key=(u.key+1)%40;if(b&LC_UP)u.key=(u.key+30)%40;if(b&LC_DOWN)u.key=(u.key+10)%40;
  if((b&LC_CROSS)&&u.edit.size()<48)u.edit+=keys[u.key];if((b&LC_SQUARE)&&!u.edit.empty())u.edit.pop_back();
  if(b&LC_TRIANGLE){int e=0;int modal=u.modal;if(modal==5){u.modal=0;u.query=u.edit;u.offset=0;lc_search(u,s);return 0;}if(modal==6){u.modal=0;if(u.accountRow==1)u.accountId=u.edit;if(u.accountRow==2)u.accountName=u.edit;if(u.accountRow==4)u.overrideId=u.edit;if(u.accountRow==5)u.overrideName=u.edit;e=lc_account_save(u,s);u.message=e?"Could not save public account settings":"Public settings saved; no ownership is assumed";return 0;}if(u.edit.empty()){u.message="Enter a name";return 0;}u.modal=0;if(modal==2){if(!s.count)return 0;*out=s.items[u.selected];return 3;}if(modal==4){if(s.count)e=lc_rename(&s,&s.items[u.selected],u.edit.c_str());}else e=lc_create_template(&s,u.edit.c_str(),u.createKind,out);u.message=e?s.error:"Instance ready";if(modal!=4){u.selected=0;for(int k=0;k<s.count;k++)if(!strcmp(s.items[k].id,out->id))u.selected=k;}u.tab=0;}return 0;
 }
 if(b&LC_OPTIONS)return 2;if(b&LC_L1){u.tab=(u.tab+9)%10;u.rows.clear();}if(b&LC_R1){u.tab=(u.tab+1)%10;u.rows.clear();}
 if(b&LC_CIRCLE){
  if((u.tab==2||u.tab==3)&&(u.listKind=="details"||u.listKind=="versions")){u.offset=0;lc_search(u,s);return 0;}
  u.tab=0;return 0;
 }
 if(u.tab==0){
  if((b&LC_LEFT)&&u.selected>0)u.selected--;if((b&LC_RIGHT)&&u.selected+1<s.count)u.selected++;if(b&LC_UP)u.tab=5;if(b&LC_DOWN)u.tab=1;
  if((b&LC_SQUARE)&&s.count){u.edit=std::string(s.items[u.selected].name)+" Copy";u.edit=u.edit.substr(0,48);u.modal=2;}
  if((b&LC_CROSS)&&s.count){*out=s.items[u.selected];int e=lc_select(&s,out,u.safe);if(!e)return 1;u.message=s.error;}
 }else if(u.tab==1){
  if(b&LC_UP)u.createKind=(u.createKind+2)%3;if(b&LC_DOWN)u.createKind=(u.createKind+1)%3;
  if(b&LC_CROSS){u.edit=u.createKind==1?"OrbisCraft Optimized":u.createKind==2?"Fabric Custom":"New Adventure";u.modal=1;u.key=0;}
 }else if(u.tab==5){
  if(b&LC_UP)u.setting=(u.setting+6)%7;if(b&LC_DOWN)u.setting=(u.setting+1)%7;
  if((b&LC_CROSS)&&u.setting==5){int c=lc_account_signout(s);if(!c)return 4;u.message="Sign-out could not remove encrypted credentials";}
  if((b&LC_CROSS)&&u.setting==6){bool next=!u.rememberAccount;int c=lc_account_storage(s,next);if(!c&&!next)c=lc_account_signout(s);if(!c)u.rememberAccount=next;u.message=c?"Cannot save storage preference":next?"Next sign-in uses PS4 account SaveData when its round-trip check succeeds.":"Session memory only; credentials are not saved to disk.";}
  if((b&LC_CROSS)&&s.count&&u.setting<5){auto i=s.items[u.selected];if(u.setting==0){int e=lc_memory(&s,&i,i.heap==1536?2048:1536);u.message=e?s.error:i.heap==1536?"2048 MiB is experimental. Keep native / GPU headroom.":"1536 MiB baseline selected";}if(u.setting==1)u.safe=!u.safe;if(u.setting==2){u.edit=i.name;u.modal=4;u.key=0;}if(u.setting==3)u.modal=3;if(u.setting==4&&!u.serviceBusy){u.listKind="repair";u.requestAction="minecraft.repair";u.request="{\"schema\":1,\"action\":\"minecraft.repair\"}";u.message="Verifying and repairing official content; existing saves are untouched";}}
 }else if(u.tab==4){if(b&LC_CROSS)u.serviceControl=1;if(b&LC_SQUARE)u.serviceControl=2;if(b&LC_TRIANGLE)u.serviceControl=3;if(b&LC_UP)u.serviceControl=4;
 }else if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9){
  if(b&256)lc_page(u,s,-1);if(b&512)lc_page(u,s,1);
  if(b&LC_UP)u.row=std::max(0,u.row-1);if(b&LC_DOWN)u.row=std::min(std::max(0,(int)u.rows.size()-1),u.row+1);
  if(u.tab==6&&(b&LC_TRIANGLE)){u.versionFilter=(u.versionFilter+1)%5;lc_search(u,s);}if(u.tab==6&&(b&LC_LEFT)){u.sort=1-u.sort;lc_search(u,s);}if(u.tab==6&&(b&LC_SQUARE)){u.edit=u.query;u.modal=5;u.key=0;}
  if((u.tab==2||u.tab==3)&&(b&(LC_LEFT|LC_RIGHT))){u.category=(u.category+(b&LC_RIGHT?1:4))%5;u.offset=0;lc_search(u,s);}
  if((u.tab==2||u.tab==3)&&(b&LC_TRIANGLE)){u.edit=u.query;u.modal=5;u.key=0;}
  if((b&LC_SQUARE)&&(u.tab==2||u.tab==3)&&u.listKind=="search")lc_row_action(u,s,3);if(b&LC_CROSS){if(u.rows.empty())lc_search(u,s);else lc_row_action(u,s,1);}if(u.tab==8&&(b&LC_SQUARE))lc_row_action(u,s,2);if(u.tab==8&&(b&LC_TRIANGLE))lc_row_action(u,s,3);
 }else if(u.tab==7){if(b&LC_UP)u.accountRow=(u.accountRow+8)%9;if(b&LC_DOWN)u.accountRow=(u.accountRow+1)%9;if(b&LC_CROSS){int c=0;
  if(u.accountRow==0)return 4;
  if(u.accountRow==1||u.accountRow==2||u.accountRow==4||u.accountRow==5){u.edit=u.accountRow==1?u.accountId:u.accountRow==2?u.accountName:u.accountRow==4?u.overrideId:u.overrideName;u.modal=6;u.key=0;}
  if(u.accountRow==3){u.privateDevelopment=!u.privateDevelopment;if(!u.privateDevelopment)u.useOverride=false;c=lc_account_save(u,s);u.message=c?"Cannot save account settings":"Private development choice saved";}
  if(u.accountRow==6){if(!u.privateDevelopment){u.message="Enable Private Development before selecting a third-party registration";}else{u.useOverride=!u.useOverride;c=lc_account_save(u,s);u.message=c?"Cannot save provider choice":"Sign-in will identify the real registered application on the QR page";}}
  if(u.accountRow==7){c=lc_account_signout(s);if(!c)return 4;u.message="Sign-out could not remove encrypted token";}
  if(u.accountRow==8&&!u.serviceBusy){u.listKind="network";u.requestAction="network.probe";u.request="{\"schema\":1,\"action\":\"network.probe\"}";u.message="Checking public HTTPS endpoints; no authentication is requested";}
 }}
 return 0;
}

void lc_draw_failure(uint32_t*p,const unsigned char*f,int code){
 pix=p;font=f;rect(0,0,1280,720,BG);roundbox(65,115,1150,490,18,PANEL);
 text(100,150,"ORBISCRAFT - GAME DID NOT START",1,GREEN);
 text(100,225,"Launch stopped safely. Error code: "+std::to_string(code),1,WHITE);
 text(100,300,"Account transfer, installation or Java startup failed.",0,MUTED);
 text(100,345,"The saved logs contain the specific stage. Existing worlds were not reset.",0,MUTED);
 text(100,440,"Cross / Enter / left click: return to launcher",0,GREEN);
 text(100,492,"Circle / Escape / right click: close",0,MUTED);
}
