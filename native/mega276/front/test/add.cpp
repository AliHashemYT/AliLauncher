// AliLauncher — created and maintained by AliHashemYT.
// 2.76: "+ Add more" on every page of a game, pressed with the controller; every step drawn by the real code into pictures.
#include "ui.h"
#include "ui_layout.h"
#include <algorithm>
#include <atomic>
#include <filesystem>
#include <fstream>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <time.h>
#include <pthread.h>
#include "r4_bridge.h"
#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0
#endif
#define lstat stat
static std::atomic<bool> running(false),done(false),queued(false),stop(false),workerEnded(false),started(true),quiet(false);static pthread_t worker;static std::string rootPath,jobPath,lastRequest,jobList;static int outcome,jobTab;static uint64_t nextProgress;
static uint64_t sceKernelGetProcessTime(){return 1;}
static int makeDir(const char*p,int){return std::filesystem::create_directory(p)?0:(errno=EEXIST,-1);}
#define mkdir makeDir
#undef S_ISLNK
#define S_ISLNK(m) 0
int lc_atomic(const char*p,const char*t){std::ofstream f(p,std::ios::binary|std::ios::trunc);f<<t;return f?0:EIO;}
static void* serviceThread(void*){return nullptr;}
#include "services_poll.inc"
int lc_init(LcStore*,const char*){return 0;} int lc_reload(LcStore*){return 0;} int lc_rename(LcStore*,const LcInstance*,const char*){return 0;} int lc_memory(LcStore*,const LcInstance*,int){return 0;}
int lc_trash(LcStore*,const LcInstance*){return 0;} int lc_select(LcStore*,const LcInstance*,int){return 0;} int lc_version(LcStore*,const LcInstance*,const char*,const char*,const char*){return 0;}
void lc_account_load(LcUi&,const LcStore&){}int lc_account_save(LcUi&,const LcStore&){return 0;}int lc_account_signout(const LcStore&){return 1;}int lc_account_storage(const LcStore&,bool){return 0;}
void ali_art(uint32_t*,const std::string&,int,int,int,int){}void ali_art_stop(){}std::string ali_asset(const char*n){return n;}
static int checks=0;
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"line %d: %s [%s]\n",__LINE__,#x,u.message.c_str());exit(1);}}while(0)
static std::vector<unsigned char> font;static std::string folder;
static void picture(const char*name,LcUi&u,const LcStore&s){std::vector<uint32_t>p(1280*720);lc_draw(p.data(),font.data(),u,s,true,false);FILE*f=fopen((folder+"/"+name+".ppm").c_str(),"wb");fprintf(f,"P6\n1280 720\n255\n");for(uint32_t v:p){unsigned char c[3]={(unsigned char)(v>>16),(unsigned char)(v>>8),(unsigned char)v};fwrite(c,1,3,f);}fclose(f);}

using orbiscraft::LegacyBridge;
static void submit(LcUi&u){CHECK(!u.request.empty());CHECK(!lc_services_submit(rootPath.c_str(),u.request,u.tab,u.listKind));u.serviceBusy=true;u.request.clear();}
static void answer(LcUi&u,int code,const std::string&message,const std::vector<std::pair<std::string,std::string>>&rows){std::ofstream f(jobPath+"/display.ini",std::ios::binary|std::ios::trunc);f<<"schema=1\nmessage="<<message<<"\ntotal="<<rows.size()<<"\n";int n=0;for(auto&r:rows){const std::string k="row."+std::to_string(n++)+".";f<<k<<"id="<<r.first<<"\n"<<k<<"title="<<r.second<<"\n"<<k<<"description=What it does, in one line\n"<<k<<"enabled=true\n";}f.close();outcome=code;queued=false;done=true;CHECK(lc_services_poll(u));}
static bool has(const std::string&t,const std::string&part){return t.find(part)!=std::string::npos;}
static bool go(LegacyBridge&b,LcUi&u,LcStore&s,int id,int value){ // only with the D-pad, like a player
 LcInstance o;b.pad(0,u,s,&o);for(int k=0;k<12&&u.focusId==LC_RESULT;k++)b.pad(LC_UP,u,s,&o);
 for(int up=0;up<4;up++){for(int side:{int(LC_LEFT),int(LC_RIGHT)})for(int k=0;k<9;k++){if(u.focusId==id&&u.focusValue==value)return true;if(u.focusId==LC_NAV)b.pad(LC_RIGHT,u,s,&o);else b.pad(side,u,s,&o);}b.pad(up%2?LC_DOWN:LC_UP,u,s,&o);}return false;}
int main(int,char**a){
 {std::ifstream f(a[1],std::ios::binary);font.assign(std::istreambuf_iterator<char>(f),{});}folder=a[2];rootPath=folder+"/add-root";std::filesystem::create_directories(rootPath);
 LcStore s={};LcUi u;auto game=[&](const char*id,const char*name,const char*mc,const char*loader,int route,const char*preset){auto&i=s.items[s.count++];strcpy(i.id,id);strcpy(i.name,name);strcpy(i.minecraft,mc);strcpy(i.loader,loader);strcpy(i.preset,preset);i.route=route;i.fabric=route?1:0;i.ready=1;i.lastPlayed=5;};
 game("i-0","Minecraft 26.4","26.4","vanilla",25,"vanilla");game("i-1","Minecraft 1.20.1","1.20.1","fabric",0,"modpack");game("i-2","Minecraft 1.8.9","1.8.9","forge",0,"optimized");game("i-3","Minecraft 1.19.4","1.19.4","vanilla",17,"vanilla");game("i-4","Plain","1.20.1","vanilla",0,"vanilla");
 const char*const names[]={"mods","datapacks","textures","shaders"};LcInstance o;
 for(int g=0;g<5;g++)for(int c=0;c<5;c++){
  const bool plain=g==4;if((plain&&(c==0||c==3))||(c==1&&g==2))continue; // these pages do not exist there
  const std::string id="\"instanceId\":\"i-"+std::to_string(g)+"\"",cat="\"category\":"+std::to_string(c);
  u=LcUi();u.selected=g;u.profile=true;LegacyBridge b;ali_action(ALI_CATEGORY,c,u,s,&o);submit(u);answer(u,0,"",{{"a","One that is here"},{"b","Another one"}});
  bool found=false,text=false;for(const auto&t:lc_targets(u,s))if((t.id==LC_PROFILE_ACTION&&t.value==2)||(c==4&&t.id==ALI_USB_IMPORT)){found=true;text=has(t.label,"+ Add more");}CHECK(found&&text);
  if(c==4){CHECK(go(b,u,s,ALI_USB_IMPORT,0));if(!g)picture("worlds",u,s);b.pad(LC_CROSS,u,s,&o);CHECK(u.listKind=="usb-browse"&&u.usbCategory==4&&u.selected==g);continue;}
  CHECK(go(b,u,s,LC_PROFILE_ACTION,2));if(!g)picture((std::string("page-")+names[c]).c_str(),u,s);b.pad(LC_CROSS,u,s,&o);
  if(c==1){ // first the world
   CHECK(u.listKind=="add-world"&&has(u.request,"content.importList")&&has(u.request,id)&&has(u.request,cat));LcUi none=u;submit(u);
   answer(u,0,"Select the world that will receive this data pack",{{"saves/My World","My World"},{"saves/Other","Other"}});if(!g)picture("add-world",u,s);
   LcUi back=u;LegacyBridge q;q.pad(LC_CIRCLE,back,s,&o);CHECK(back.tab==8&&back.contentCategory==1&&has(back.request,"content.list"));
   b.pad(0,u,s,&o);CHECK(u.focusId==LC_RESULT);b.pad(LC_DOWN,u,s,&o);b.pad(LC_CROSS,u,s,&o);CHECK(u.worldTarget=="saves/Other"&&has(u.request,"\"world\":\"saves/Other\""));}
  CHECK(u.tab==2&&u.profile&&u.listKind=="search"&&u.selected==g&&has(u.request,"add.search")&&has(u.request,id)&&has(u.request,cat)&&has(u.request,"\"query\":\"\""));
  submit(u);answer(u,0,"",{{"P0","First result"},{"P1","Second result"},{"P2","Third result"}});if(!g)picture((std::string("add-")+names[c]).c_str(),u,s);
  {LcUi back=u;LegacyBridge q;q.pad(0,back,s,&o);q.pad(LC_CIRCLE,back,s,&o);CHECK(back.tab==8&&back.profile&&back.contentCategory==c&&back.selected==g&&has(back.request,"content.list")&&has(back.request,cat)&&back.worldTarget.empty());}
  {LcUi find=u;LegacyBridge q;q.pad(0,find,s,&o);q.pad(LC_TRIANGLE,find,s,&o);CHECK(find.modal==5);find.edit="cats";q.pad(LC_TRIANGLE,find,s,&o);CHECK(has(find.request,"add.search")&&has(find.request,"\"cats\"")&&has(find.request,cat));}
  {LcUi info=u;LegacyBridge q;q.pad(0,info,s,&o);info.row=1;info.focusValue=1;q.pad(LC_SQUARE,info,s,&o);CHECK(info.listKind=="details"&&has(info.request,"add.details")&&has(info.request,"\"P1\""));submit(info);answer(info,0,"",{{"P1","Choose another version of it"}});q.pad(0,info,s,&o);q.pad(LC_CROSS,info,s,&o);CHECK(info.listKind=="versions"&&has(info.request,"add.versions"));submit(info);answer(info,0,"",{{"V9","Nine"},{"V8","Eight"}});
   q.pad(0,info,s,&o);q.pad(LC_DOWN,info,s,&o);q.pad(LC_CROSS,info,s,&o);CHECK(has(info.request,"add.install")&&has(info.request,"\"versionId\":\"V8\"")&&has(info.request,id)&&has(info.request,cat)&&(c!=1||has(info.request,"saves/Other")));}
  b.pad(0,u,s,&o);CHECK(u.focusId==LC_RESULT);b.pad(LC_DOWN,u,s,&o);b.pad(LC_CROSS,u,s,&o);CHECK(has(u.request,"add.install")&&has(u.request,"\"projectId\":\"P1\"")&&has(u.request,id)&&has(u.request,cat)&&(c!=1||has(u.request,"saves/Other")));
  {submit(u);answer(u,1,"UnknownHostException",{});CHECK(u.tab==2&&u.listKind=="search"&&u.rows.size()==3&&u.canRetry);b.pad(LC_CROSS,u,s,&o);}
  submit(u);answer(u,0,"Added. It is there.",{});CHECK(u.tab==8&&u.profile&&u.listKind=="content"&&u.contentCategory==c&&u.selected==g&&u.reloadList&&u.worldTarget.empty());
  u.reloadList=false;lc_search(u,s);CHECK(has(u.request,"content.list")&&has(u.request,cat));submit(u);answer(u,0,"",{{"a","One"},{"new","New"}});CHECK(u.message=="Added. It is there.");if(!g&&c==2)picture("added",u,s);
 }
 // No world yet, a busy launcher, and the page of a game.
 u=LcUi();u.profile=true;u.tab=8;u.listKind="content";u.contentCategory=1;lc_profile_action(u,s,2);submit(u);answer(u,0,"",{});picture("no-world",u,s);CHECK(u.rows.empty()&&u.listKind=="add-world");
 u=LcUi();u.profile=true;u.tab=8;u.listKind="content";u.contentCategory=2;u.serviceBusy=true;lc_profile_action(u,s,2);CHECK(u.tab==8&&u.request.empty()&&!u.message.empty());
 for(int g=0;g<4;g++){u=LcUi();u.selected=g;u.profile=true;u.contentCategory=3;LegacyBridge b;bool tile=false;for(const auto&t:lc_targets(u,s))tile|=t.id==LC_PROFILE_ACTION&&t.value==2;CHECK(tile);lc_profile_action(u,s,2);CHECK(u.tab==2&&u.contentCategory==0&&has(u.request,"add.search"));}
 // The menu: a game without mods never gets them.
 u=LcUi();u.selected=4;lc_navigate(u,s,2);CHECK(u.selected!=4&&has(u.request,"add.search"));
 printf("ADD276_SCREENS_PASSED %d\n",checks);
}
