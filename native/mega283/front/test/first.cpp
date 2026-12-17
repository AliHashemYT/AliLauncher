// AliLauncher - created and maintained by AliHashemYT.
// 2.83: somebody who never used AliLauncher. A new game without its Minecraft gets it first, and every sign-in problem fits on the screen.
#include "ui.h"
#include "ui_layout.h"
#include "font.h"
#include "r4_bridge.h"
#include <algorithm>
#include <atomic>
#include <filesystem>
#include <fstream>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#include <vector>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <time.h>
#include <pthread.h>
#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0
#endif
#define lstat stat
static std::atomic<bool> running(false),done(false),queued(false),stop(false),workerEnded(false),started(true),quiet(false);static pthread_t worker;static std::string rootPath,jobPath,lastRequest,jobList;static int outcome,jobTab;static uint64_t nextProgress;
static uint64_t sceKernelGetProcessTime(){static uint64_t t;return t+=1000000;}
static int makeDir(const char*p,int){return std::filesystem::create_directory(p)?0:(errno=EEXIST,-1);}
#define mkdir makeDir
#undef S_ISLNK
#define S_ISLNK(m) 0
int lc_atomic(const char*p,const char*t){std::ofstream f(p,std::ios::binary|std::ios::trunc);f<<t;return f?0:EIO;}
static void* serviceThread(void*){return nullptr;}
#include "services_poll.inc"
static int selectedGames=0;
int lc_init(LcStore*,const char*){return 0;} int lc_reload(LcStore*){return 0;} int lc_rename(LcStore*,const LcInstance*,const char*){return 0;} int lc_memory(LcStore*,const LcInstance*,int){return 0;}
int lc_trash(LcStore*,const LcInstance*){return 0;} int lc_select(LcStore*,const LcInstance*,int){selectedGames++;return 0;} int lc_version(LcStore*,const LcInstance*,const char*,const char*,const char*){return 0;}
void lc_account_load(LcUi&,const LcStore&){}int lc_account_save(LcUi&,const LcStore&){return 0;}int lc_account_signout(const LcStore&){return 1;}int lc_account_storage(const LcStore&,bool){return 0;}
void ali_art(uint32_t*,const std::string&,int,int,int,int){}void ali_art_stop(){}std::string ali_asset(const char*n){return n;}
extern int files_here;static int checks=0;
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"line %d: %s [%s]\n",__LINE__,#x,u.message.c_str());exit(1);}}while(0)
static std::vector<unsigned char> font;static std::string folder;
static void picture(const char*name,LcUi&u,const LcStore&s){std::vector<uint32_t>p(1280*720);lc_draw(p.data(),font.data(),u,s,true,false);FILE*f=fopen((folder+"/"+name+".ppm").c_str(),"wb");fprintf(f,"P6\n1280 720\n255\n");for(uint32_t v:p){unsigned char c[3]={(unsigned char)(v>>16),(unsigned char)(v>>8),(unsigned char)v};fwrite(c,1,3,f);}fclose(f);}
#include "problems.inc"
static int width(const std::string&s,int size){int w=0;for(unsigned char c:s)w+=LC_GLYPHS[size][(c<32||c>126?'?':c)-32].advance;return w;}
static void answer(int code,const char*message){std::ofstream(jobPath+"/display.ini",std::ios::binary)<<"schema=1\nmessage="<<message<<"\n";outcome=code;queued=false;done=true;}
static bool has(const std::string&t,const char*part){return t.find(part)!=std::string::npos;}
int main(int,char**a){
 {std::ifstream f(a[1],std::ios::binary);font.assign(std::istreambuf_iterator<char>(f),{});}folder=a[2];rootPath=folder+"/first-root";std::filesystem::create_directories(rootPath);
 LcStore s={};LcUi u;LcInstance o;
 // The first page of a new player: New Game, the best choice first.
 lc_navigate(u,s,1);u.message="You are signed in. Pick a Minecraft to play. The first one is the best choice.";auto targets=lc_targets(u,s);bool first=false;for(const auto&t:targets)if(t.id==LC_TEMPLATE){first=t.value==8;break;}CHECK(u.tab==1&&first);picture("first-page",u,s);
 const char*const games[][3]={{"i-a","26.4","vanilla"},{"i-b","1.20.1","fabric"},{"i-c","26.3","vanilla"}};for(auto&g:games){auto&i=s.items[s.count++];strcpy(i.id,g[0]);snprintf(i.name,sizeof(i.name),"Minecraft %s",g[1]);strcpy(i.minecraft,g[1]);strcpy(i.loader,g[2]);}
 for(int n=0;n<3;n++){
  u=LcUi();u.selected=n;u.profile=true;files_here=1;int was=selectedGames;CHECK(lc_input(u,s,LC_TRIANGLE,&o)==1&&selectedGames==was+1); // it is here: PLAY plays
  files_here=0;CHECK(lc_input(u,s,LC_TRIANGLE,&o)==0&&selectedGames==was+1); // not here: PLAY gets it
  CHECK(u.tab==4&&has(u.request,"\"action\":\"game.install\"")&&has(u.request,(std::string("\"version\":\"")+games[n][1]+"\"").c_str())&&has(u.request,(std::string("\"instanceId\":\"")+games[n][0]+"\"").c_str())&&has(u.serviceTitle,games[n][1]));
  CHECK(!lc_services_submit(rootPath.c_str(),u.request,u.tab,u.listKind));u.serviceBusy=true;u.request.clear();
  std::ofstream(jobPath+"/progress.json")<<"{\"phase\":\"download\",\"current\":104857600,\"total\":629145600}";CHECK(!lc_services_poll(u)&&u.serviceMessage=="Downloading: 100 of 600 MB");if(!n)picture("first-download",u,s);
  if(n==1){answer(1,"No internet");CHECK(lc_services_poll(u)&&u.openGame.empty()&&u.canRetry&&!u.message.empty()&&!u.serviceBusy);picture("first-stopped",u,s);u.message.clear();CHECK(lc_input(u,s,LC_TRIANGLE,&o)==0);u.tab=0;CHECK(lc_input(u,s,LC_TRIANGLE,&o)==0&&has(u.request,"game.install"));CHECK(!lc_services_submit(rootPath.c_str(),u.request,u.tab,u.listKind));u.serviceBusy=true;u.request.clear();}
  if(n==2)u.tab=0; // the player looks at something else meanwhile
  answer(0,"Ready");files_here=1;CHECK(lc_services_poll(u)&&!u.serviceBusy&&u.serviceTitle.empty());
  CHECK(n==2?u.openGame.empty()&&has(u.message,"PLAY"):u.openGame==games[n][0]);
 }
 // Fix game files works as before and opens nothing.
 u=LcUi();u.profile=true;u.tab=5;ali_request(u,"game.install",s,"\"version\":\"26.3\"");CHECK(!lc_services_submit(rootPath.c_str(),u.request,u.tab,u.listKind));u.serviceBusy=true;u.request.clear();answer(0,"Ready");CHECK(lc_services_poll(u)&&u.openGame.empty()&&has(u.message,"complete"));
 // While something runs nothing is started twice.
 u=LcUi();u.profile=true;files_here=0;u.serviceBusy=true;CHECK(lc_input(u,s,LC_TRIANGLE,&o)==0&&u.request.empty());
 const char*const told[]={"Secure account connection failed. Certificate validation remains enabled.","Minecraft Services did not confirm a Java Edition entitlement.","The account has no valid Minecraft Java profile.","The Microsoft account needs an eligible Xbox profile.","Xbox authorization failed. Check account, age and family permissions.","The sign-in code expired. Start sign-in again.","Microsoft sign-in was declined.","Sign-in cancelled. No licensed game was started.","The account session expired before game launch. Sign in again.","The encrypted account vault could not be unlocked or verified. No stored session was used.","The Microsoft application registration or Minecraft API access was rejected. No ownership has been verified.","Configure a Microsoft public-client registration in Account. Licensed play also requires Minecraft API access.","Xbox account identity did not match its authorization response.","The account service returned an invalid or unsuccessful response.","Secure account storage or handoff is unavailable. No game was launched.","Encrypted account storage is unavailable. Select memory-only sign-in explicitly.","Minecraft installation is incomplete. Account verified; cached downloads and saves are kept."};
 for(const char*t:told)for(const char*more:{""," Host: login.microsoftonline.com; HTTP: 503; reason: java.net.UnknownHostException login.microsoftonline.com name lookup"}){
  const std::string plain=AuthWords::plainProblem(std::string(t)+more);CHECK(!has(plain,t)&&!has(plain,"entitlement")&&!has(plain,"registration"));CHECK(has(plain,"(Details: Host")==(*more!=0));
  const auto lines=AuthWords::lines(plain,104);CHECK(!lines.empty()&&lines.size()<=5);std::string back;for(const auto&l:lines){CHECK(width(l,0)<=1150);back+=(back.empty()?"":" ")+l;}CHECK(back==plain);if(!*more)printf("  %s\n",plain.c_str());}
 CHECK(AuthWords::plainProblem("Something new")=="Something new");CHECK(AuthWords::lines(std::string(300,'x'),104).size()==3);CHECK(AuthWords::plainChoice("Retry sign-in")=="Try again"&&AuthWords::plainChoice("Quit launcher")=="Close AliLauncher"&&AuthWords::plainChoice("x")=="x");
 CHECK(AuthWords::stage("Installing official Minecraft: download 104857600 / 629145600")=="Getting Minecraft 1.20.1: 100 of 600 MB");CHECK(AuthWords::stage("Experimental26.3: prepare 0")=="Getting Minecraft 26.3...");CHECK(AuthWords::stage("x")=="x");
 printf("FIRST283_PASSED %d\n",checks);return 0;
}
