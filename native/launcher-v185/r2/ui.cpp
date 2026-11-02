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
static const char* tabs[]={"My Instances","Create Instance","Browse Mods","Browse Modpacks","Downloads","Settings"};
static const char* keys="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_.";
static std::string number(long long n){return std::to_string(n);}
void lc_draw(uint32_t*p,const unsigned char*f,LcUi&u,const LcStore&s,bool connected,bool busy){
 pix=p;font=f;rect(0,0,1280,720,BG);rect(0,0,246,720,0xff141c28);roundbox(28,34,40,40,10,GREEN);text(37,35,"O",1,0xff142d2b);text(82,41,"ORBISCRAFT",0);text(30,88,"JAVA ON PLAYSTATION 4",0,MUTED,235);
 for(int i=0;i<6;i++){int y=161+i*66;if(u.tab==i)roundbox(16,y-6,214,54,10,PANEL);if(u.tab==i)rect(16,y+5,3,28,GREEN);text(37,y,tabs[i],0,u.tab==i?WHITE:MUTED,230);}
 text(28,638,connected?"CONTROLLER READY":"CONNECT GAMEPAD",0,connected?GREEN:0xffffbe86,235);text(28,670,"NATIVE PREVIEW 1.85",0,MUTED,235);
 text(286,34,tabs[u.tab],2);text(289,102,"Official Demo 1.20.1  /  Orbis C1 + AMD graphics",0,MUTED);
 if(u.tab==0){
  text(289,154,"YOUR WORLDS. YOUR OWN SPACE.",0,GREEN);int start=(u.selected/3)*3;
  for(int col=0;col<3;col++){int idx=start+col,x=288+col*316,y=201;if(idx>=s.count)break;const auto&i=s.items[idx];bool active=idx==u.selected;roundbox(x-3,y-3,298,334,15,active?GREEN:PANEL);roundbox(x,y,292,328,12,PANEL);landscape(x+10,y+10,272,126,idx+2);text(x+17,y+153,i.name,1,WHITE,x+278);text(x+17,y+199,std::string("1.20.1  /  ")+(strcmp(i.loader,"vanilla")==0?"Vanilla":"Fabric (locked)"),0,MUTED,x+278);text(x+17,y+235,number(i.heap)+" MiB  /  "+number(i.mods)+" mods",0,MUTED,x+278);roundbox(x+15,y+275,262,38,8,active?GREEN:0xff273444);text(x+104,y+276,"Play",0,active?BG:WHITE);}
  if(!s.count){text(312,252,"Make room for your next adventure.",1);text(312,308,"Choose Create Instance to get started.",0,MUTED);}
  if(s.count){char when[64]="Never played";time_t played=(time_t)s.items[u.selected].lastPlayed;if(played>0){struct tm*parts=localtime(&played);if(parts)strftime(when,sizeof(when),"%d %b %Y  %H:%M",parts);}text(290,551,std::string("Last played: ")+when,0,MUTED);}
  if(u.message.empty())text(290,594,"Separate saves and settings. Shared verified game libraries.",0,MUTED);

 }else if(u.tab==1){
  const char*names[]={"Vanilla","Fabric Optimized","Fabric Custom"};
  const char*descs[]={"The proven native engine. No user mods.","Controller and performance preset. Validation pending.","An isolated workspace for future Fabric experiments."};
  for(int i=0;i<3;i++){int y=174+i*124;roundbox(289,y,936,102,12,u.createKind==i?0xff27413e:PANEL);text(314,y+12,names[i],1,i?MUTED:WHITE);text(314,y+57,descs[i],0,MUTED);text(1104,y+25,i?"LOCKED":"READY",0,i?0xffffbe86:GREEN);}
 }else if(u.tab==2||u.tab==3){
  roundbox(289,182,936,64,10,PANEL);text(312,194,"Search",1,MUTED);text(289,280,"Your console stays in control.",1);
  text(289,336,"The native catalog is the next integration stage.",0,MUTED);
  text(289,374,"Downloads stay locked until verified TLS, dependencies and",0,MUTED);
  text(289,410,"the genuine Fabric boot path are integrated on Orbis.",0,MUTED);
  text(289,480,"No untested mods are marked PS4 compatible.",0,GREEN);
 }else if(u.tab==4){
  roundbox(289,182,936,242,14,PANEL);text(316,212,"All clear",1);text(316,264,"No downloads are running.",0,MUTED);text(316,312,"Installing this preview does not redownload shared game assets.",0,MUTED);
 }else if(u.tab==5){
  const LcInstance*i=s.count?&s.items[u.selected]:nullptr;
  text(289,169,i?std::string("Selected: ")+i->name:"No instance selected",1);
  const char* settings[]={"Memory: baseline / experimental","Safe Mode: ignore user mods","Rename instance","Delete to recoverable trash"};
  for(int row=0;row<4;row++){int y=242+row*70;roundbox(289,y-4,936,55,9,u.setting==row?0xff29423f:PANEL);text(311,y+3,settings[row],0);if(row==0&&i)text(1030,y+3,number(i->heap)+" MiB",0,GREEN);if(row==1)text(1120,y+3,u.safe?"ON":"OFF",0,GREEN);}
  text(290,552,"3-4 GiB locked: native / GPU headroom is not proven.",0,0xffffbe86);
 }
 rect(269,643,974,1,0xff293648);button(300,680,0,GREEN);text(319,663,"Select",0,MUTED);button(430,680,1,0xffff9aa7);text(449,663,"Back",0,MUTED);button(553,680,2,0xffd8b5ff);text(572,663,"Clone",0,MUTED);text(740,663,"L1 / R1  Pages",0,MUTED);text(1030,663,"OPTIONS  Exit",0,MUTED);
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
  if(b&LC_TRIANGLE){int e=0;if(u.edit.empty()){u.message="Enter a name";return 0;}int modal=u.modal;u.modal=0;if(modal==2){if(!s.count)return 0;*out=s.items[u.selected];return 3;}if(modal==4){if(s.count)e=lc_rename(&s,&s.items[u.selected],u.edit.c_str());}else e=lc_create(&s,u.edit.c_str(),"vanilla",1536,out);u.message=e?s.error:"Instance ready";if(modal!=4)u.selected=std::max(0,s.count-1);u.tab=0;}return 0;
 }
 if(b&LC_OPTIONS)return 2;if(b&LC_L1)u.tab=(u.tab+5)%6;if(b&LC_R1)u.tab=(u.tab+1)%6;
 if(b&LC_CIRCLE){u.tab=0;return 0;}
 if(u.tab==0){
  if((b&LC_LEFT)&&u.selected>0)u.selected--;if((b&LC_RIGHT)&&u.selected+1<s.count)u.selected++;if(b&LC_UP)u.tab=5;if(b&LC_DOWN)u.tab=1;
  if((b&LC_SQUARE)&&s.count){u.edit=std::string(s.items[u.selected].name)+" Copy";u.edit=u.edit.substr(0,48);u.modal=2;}
  if((b&LC_CROSS)&&s.count){*out=s.items[u.selected];int e=lc_select(&s,out,u.safe);if(!e)return 1;u.message=s.error;}
 }else if(u.tab==1){
  if(b&LC_UP)u.createKind=(u.createKind+2)%3;if(b&LC_DOWN)u.createKind=(u.createKind+1)%3;
  if(b&LC_CROSS){if(u.createKind)u.message="Fabric is not PS4 verified yet. Vanilla remains available.";else{u.edit="New Adventure";u.modal=1;u.key=0;}}
 }else if(u.tab==5){
  if(b&LC_UP)u.setting=(u.setting+3)%4;if(b&LC_DOWN)u.setting=(u.setting+1)%4;
  if((b&LC_CROSS)&&s.count){auto i=s.items[u.selected];if(u.setting==0){int e=lc_memory(&s,&i,i.heap==1536?2048:1536);u.message=e?s.error:i.heap==1536?"2048 MiB is experimental. Keep native / GPU headroom.":"1536 MiB baseline selected";}if(u.setting==1)u.safe=!u.safe;if(u.setting==2){u.edit=i.name;u.modal=4;u.key=0;}if(u.setting==3)u.modal=3;}
 }return 0;
}
