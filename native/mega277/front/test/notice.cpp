// AliLauncher — created and maintained by AliHashemYT.
// 2.74: the dialog with the code (crash, new version) and the Settings page, drawn by the real code into pictures.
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
static void finish(LcUi&u,const std::string&link,const char*title,const char*text,const char*message){std::ofstream f(jobPath+"/display.ini",std::ios::binary|std::ios::trunc);f<<"schema=1\nmessage="<<message<<"\n";for(size_t at=0,n=0;at<link.size();at+=380,n++)f<<"row."<<n<<".id="<<link.substr(at,380)<<"\nrow."<<n<<".title="<<title<<"\nrow."<<n<<".description="<<text<<"\n";f.close();outcome=0;queued=false;done=true;lc_services_poll(u);}
int main(int,char**a){
 {std::ifstream f(a[1],std::ios::binary);font.assign(std::istreambuf_iterator<char>(f),{});}folder=a[2];rootPath=folder+"/root";std::filesystem::create_directories(rootPath);
 LcStore s={};s.count=1;auto&i=s.items[0];strcpy(i.id,"i-1");strcpy(i.name,"My World");strcpy(i.minecraft,"26.4");strcpy(i.loader,"fabric");i.route=25;i.fabric=1;i.ready=1;
 std::string link="https://github.com/AliHashemYT/AliLauncher/issues/new?title=Crash&body=";while(link.size()<840)link+="java.lang%3A+";link.resize(840);
 const char*text="Your worlds are still there. To help fix this, scan the code with your phone and press the green button on GitHub. Nothing is sent by itself.";
 AliQuiet b;std::string r;LcUi u;b.notices=true;CHECK(ali_quiet_next(s,1,b,r)&&r=="{\"schema\":1,\"action\":\"crash.check\",\"quiet\":true}");
 CHECK(!lc_services_quiet(rootPath.c_str(),r));finish(u,link,"Minecraft 26.4 crashed",text,"Crash report ready");CHECK(u.modal==17&&u.infoQr==link&&u.rows.empty()&&u.infoTitle=="Minecraft 26.4 crashed");picture("crash",u,s);
 LcInstance out;CHECK(lc_input(u,s,LC_CROSS,&out)==0&&!u.modal);
 CHECK(ali_quiet_next(s,1,b,r)&&r=="{\"schema\":1,\"action\":\"app.update\",\"quiet\":true}");CHECK(!lc_services_quiet(rootPath.c_str(),r));
 u.modal=2;finish(u,"https://github.com/x","AliLauncher 2.77 is out","t","m");CHECK(u.modal==2&&u.message=="AliLauncher 2.77 is out. See Settings.");u=LcUi();
 CHECK(!lc_services_quiet(rootPath.c_str(),r));finish(u,"","","","You have the newest version");CHECK(!u.modal&&u.message.empty());
 // The same two from Settings.
 lc_navigate(u,s,5);picture("settings",u,s);
 for(int id:{ALI_CRASH,ALI_UPDATE}){ali_action(id,0,u,s,&out);CHECK(u.request.find(id==ALI_CRASH?"crash.check":"app.update")!=std::string::npos);CHECK(!lc_services_submit(rootPath.c_str(),u.request,u.tab,u.listKind));u.request.clear();u.serviceBusy=true;
  if(id==ALI_CRASH){finish(u,"","","","No crash was found. Nice!");CHECK(!u.modal&&u.message=="No crash was found. Nice!"&&!u.serviceBusy);}
  else{finish(u,"https://github.com/AliHashemYT/AliLauncher/releases/tag/v2.78","AliLauncher 2.78 is out","You have version 2.77. Scan the code.","x");CHECK(u.modal==17&&u.message.empty()&&!u.serviceBusy);picture("update",u,s);}}
 printf("NOTICE274_PASSED %d\n",checks);
}
