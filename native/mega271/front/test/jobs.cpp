// AliLauncher — created and maintained by AliHashemYT.
// 2.71: what the player sees after a background job, and that quiet jobs never disturb anybody. The real code: begin() to
// lc_services_control() of services.cpp, and the parts of the platform loop that make games and start quiet jobs (patches.py),
// both cut out by test_ui.py.
#include "ui.h"
#include "ui_layout.h"
#include <algorithm>
#include <atomic>
#include <filesystem>
#include <functional>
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
static uint64_t clockNow=1;static uint64_t sceKernelGetProcessTime(){return clockNow;}
static int makeDir(const char*p,int){return std::filesystem::create_directory(p)?0:(errno=EEXIST,-1);}
#define mkdir makeDir
#undef S_ISLNK
#define S_ISLNK(m) 0
int lc_atomic(const char*p,const char*t){std::ofstream f(p,std::ios::binary|std::ios::trunc);f<<t;return f?0:EIO;}
static void* serviceThread(void*){return nullptr;}
#include "services_poll.inc"
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"line %d: %s [%s]\n",__LINE__,#x,u.message.c_str());exit(1);}}while(0)
static int checks=0;
int lc_init(LcStore*,const char*){return 0;} int lc_reload(LcStore*){return 0;} int lc_rename(LcStore*,const LcInstance*,const char*){return 0;} int lc_memory(LcStore*,const LcInstance*,int){return 0;}
int lc_trash(LcStore*,const LcInstance*){return 0;} int lc_select(LcStore*,const LcInstance*,int){return 0;} int lc_version(LcStore*,const LcInstance*,const char*,const char*,const char*){return 0;}
void lc_account_load(LcUi&,const LcStore&){}int lc_account_save(LcUi&,const LcStore&){return 0;}int lc_account_signout(const LcStore&){return 1;}int lc_account_storage(const LcStore&,bool){return 0;}
void ali_art(uint32_t*,const std::string&,int,int,int,int){}void ali_art_stop(){}std::string ali_asset(const char*n){return n;}
// The platform takes the request, then the service answers it.
static const char*ROOT="root";
static void submit(LcUi&u){const int c=lc_services_submit(ROOT,u.request,u.tab,u.listKind);if(c){fprintf(stderr,"submit %d %s\n",c,u.request.c_str());exit(3);}u.serviceBusy=true;u.request.clear();}
static void answer(LcUi&u,int code,const char*message,int n){std::ofstream f(jobPath+"/display.ini",std::ios::binary|std::ios::trunc);f<<"schema=1\ntitle=AliLauncher by AliHashemYT\nmessage="<<message<<"\ncount="<<n<<"\n";for(int k=0;k<n;k++)f<<"row."<<k<<".id=new-"<<k<<"\nrow."<<k<<".title=New "<<k<<"\n";f.close();outcome=code;queued=false;done=true;if(!lc_services_poll(u))exit(2);}
static bool flagged(const char*name){return std::filesystem::exists(jobPath+"/"+name);}
// The quiet or player job ends with this display.ini; returns what lc_services_poll says.
static bool finish(LcUi&u,int code,const std::string&display){std::ofstream f(jobPath+"/display.ini",std::ios::binary|std::ios::trunc);f<<display;f.close();outcome=code;queued=false;done=true;return lc_services_poll(u);}
static std::string rows(std::initializer_list<std::pair<const char*,const char*>>list,const char*message=""){std::string s=std::string("schema=1\ntitle=x\nmessage=")+message+"\ntotal="+std::to_string(list.size())+"\n";int n=0;for(auto&r:list){const std::string k="row."+std::to_string(n++)+".";s+=k+"id="+r.first+"\n"+k+"title="+r.first+"\n"+k+"status="+r.second+"\n";}return s;}
// One turn of the platform loop, without the display and the controller.
static bool accountReadyNow=true;static bool lc_services_account_ready(){return accountReadyNow;}
static LcInstance selected;static bool copying=false;
static int turn(LcUi&ui,LcStore&store,AliQuiet&background,uint64_t now,uint64_t quietAfter){int action=0;
#include "platform_quiet.inc"
 return action;}
int main(){
 std::filesystem::create_directories(ROOT);rootPath=ROOT;LcStore s={};s.count=2;for(int n=0;n<2;n++){auto&i=s.items[n];snprintf(i.id,sizeof(i.id),"i-%d",n);strcpy(i.name,"Game");strcpy(i.minecraft,n?"26.4":"1.20.1");strcpy(i.loader,n?"vanilla":"fabric");}
 auto search=[&]{LcUi u;lc_navigate(u,s,2);submit(u);answer(u,0,"Repository results - PS4 compatibility is separate",6);return u;};
 {LcUi u=search();CHECK(u.rows.size()==6&&u.listKind=="search"&&ali_plain(u.message).empty());
  u.row=2;u.query="sodium";u.contentCategory=4;lc_row_action(u,s,3);submit(u);answer(u,0,"Done. The mod is installed. Also updated: fabric-api.",3);
  CHECK(u.tab==8&&u.profile&&u.contentCategory==0&&u.query.empty()&&u.reloadList);u.reloadList=false;lc_search(u,s);submit(u);answer(u,0,"49 mods in this instance",49);CHECK(u.message=="Done. The mod is installed. Also updated: fabric-api."&&u.rows.size()==49);}
 {LcUi u=search();u.row=3;lc_row_action(u,s,3);submit(u);answer(u,1,"Host x; HTTP 503; y",0);CHECK(u.tab==2&&u.rows.size()==6&&u.listKind=="search"&&ali_plain(u.message).find("internet")!=std::string::npos);}
 {LcUi u=search();lc_row_action(u,s,1);CHECK(u.listKind=="details");submit(u);answer(u,1,"UnknownHostException",0);CHECK(u.listKind=="search"&&u.rows.size()==6);
  lc_row_action(u,s,1);submit(u);answer(u,0,"",1);CHECK(u.listKind=="details"&&u.rows.size()==1);lc_row_action(u,s,1);submit(u);answer(u,0,"",4);CHECK(u.listKind=="versions"&&u.rows.size()==4);
  lc_row_action(u,s,1);submit(u);answer(u,0,"Done. The mod is installed.",2);CHECK(u.tab==8&&u.listKind=="content"&&u.reloadList);}
 {LcUi u;lc_navigate(u,s,2);submit(u);answer(u,1,"UnknownHostException",0);CHECK(u.rows.empty()&&u.listFailed);}
 {LcUi u=search();lc_row_action(u,s,3);submit(u);lc_navigate(u,s,4);answer(u,1,"Download hash mismatch; rejected",0);CHECK(u.tab==4&&u.serviceMessage=="Download hash mismatch; rejected"&&ali_plain(u.message)=="The download was damaged. Try again.");}
 {LcUi u;lc_navigate(u,s,2);submit(u);lc_navigate(u,s,3);CHECK(u.listKind.empty()&&u.request.empty());answer(u,0,"",5);CHECK(u.rows.empty()&&u.listKind.empty());lc_search(u,s);CHECK(u.request.find("modpack")!=std::string::npos);}
 {LcUi u;lc_navigate(u,s,3);submit(u);answer(u,0,"",2);u.rows[0].title="  Best [Fabric] & Friends' Pack!";lc_row_action(u,s,3);CHECK(u.request.find("\"name\":\"Best Fabric Friends Pack\"")!=std::string::npos);submit(u);answer(u,0,"Modpack installed into separate instance x",0);CHECK(u.openGame.rfind("i-pack-",0)==0);}
 {LcUi u;u.selected=1;lc_navigate(u,s,3);submit(u);answer(u,0,"",2);lc_row_action(u,s,1);submit(u);answer(u,0,"",1);lc_row_action(u,s,1);CHECK(u.request.find("\"version\":\"1.20.1\"")!=std::string::npos);}
 {LcUi u;LcInstance o;ali_action(ALI_CATEGORY,4,u,s,&o);submit(u);answer(u,0,"",8);u.row=6;lc_row_action(u,s,2);CHECK(u.request.empty()&&u.modal==15);lc_input(u,s,LC_CIRCLE,&o);CHECK(!u.modal&&u.request.empty());
  lc_row_action(u,s,2);lc_input(u,s,LC_CROSS,&o);CHECK(!u.modal&&u.request.find("content.remove")!=std::string::npos&&u.request.find("\"new-6\"")!=std::string::npos);submit(u);answer(u,0,"7 saves in this instance",7);CHECK(u.row==6&&u.rows.size()==7);}
 {LcUi u;LcInstance o;u.tab=5;ali_action(ALI_BACKUPS,0,u,s,&o);CHECK(u.tab==9&&u.request.find("imports.list")!=std::string::npos);submit(u);answer(u,0,"1 found",1);lc_row_action(u,s,1);submit(u);CHECK(lastRequest.find("\"name\":\"New 0\"")!=std::string::npos);answer(u,1,"Invalid instance name",0);CHECK(u.rows.size()==1&&u.tab==9);lc_input(u,s,LC_CIRCLE,&o);CHECK(u.tab==5);}
 {LcUi u;CHECK(ali_plain("Cannot create instance (code 7)").find("32")!=std::string::npos);CHECK(ali_plain("Cannot create instance (code 28)").find("full")!=std::string::npos);CHECK(ali_plain("Clone stopped (code 22)").find("name")!=std::string::npos);CHECK(ali_game_name("!!")=="Modpack"&&ali_game_name(std::string(90,'a')).size()==48);}
 // The controller, through the real bridge: rows first, then the buttons above them.
 auto pad=[&](orbiscraft::LegacyBridge&b,LcUi&u,uint32_t k){LcInstance o;b.pad(k,u,s,&o);};
 // Up with the D-pad until a button above the list has the focus, then along the buttons (navigation.cpp proves each is reachable).
 auto climb=[&](orbiscraft::LegacyBridge&b,LcUi&u,int id){for(int n=0;n<40&&u.focusId==ALI_FM_ROW;n++)pad(b,u,LC_UP);if(u.focusId<ALI_FM_OPEN||u.focusId>ALI_FM_OVERWRITE)return false;u.focusId=id;u.focusValue=0;b.pad(0,u,s,nullptr);return u.focusId==id&&u.fmIndex[1]==0;};
 auto files=[&]{LcUi u;u.profile=true;u.tab=11;u.listKind="fm-browser";u.fmPane=1;for(const char*n:{"config","mods","old-stuff","saves"}){LcUi::Row r;r.title=n;r.path=std::string("/g/")+n;r.status="FM instance directory";u.fmRows[1].push_back(r);}u.fmIndex[1]=2;return u;};
 {orbiscraft::LegacyBridge b;LcUi u=files();b.pad(0,u,s,nullptr);CHECK(climb(b,u,ALI_FM_DELETE));pad(b,u,LC_CROSS);CHECK(!u.modal&&u.message.find("Tick")!=std::string::npos);}
 {orbiscraft::LegacyBridge b;LcUi u=files();b.pad(0,u,s,nullptr);pad(b,u,LC_SQUARE);CHECK(u.fmRows[1][2].selected);CHECK(climb(b,u,ALI_FM_DELETE));pad(b,u,LC_SQUARE);CHECK(!u.fmRows[1][0].selected);pad(b,u,LC_CROSS);CHECK(u.modal==12&&u.fmPicked.size()==1);
  while(u.focusId!=LC_ACCEPT)pad(b,u,LC_LEFT);pad(b,u,LC_CROSS);CHECK(u.request.find("\"paths\":[\"/g/old-stuff\"]")!=std::string::npos);}
 {orbiscraft::LegacyBridge b;LcUi u=files();b.pad(0,u,s,nullptr);pad(b,u,LC_SQUARE);CHECK(climb(b,u,ALI_FM_RENAME));pad(b,u,LC_CROSS);CHECK(u.modal==11&&u.edit=="old-stuff");}
 {orbiscraft::LegacyBridge b;LcUi u=files();b.pad(0,u,s,nullptr);pad(b,u,LC_TRIANGLE);CHECK(u.fmClipboard.size()==1&&u.fmClipboard[0]=="/g/old-stuff");}
 {orbiscraft::LegacyBridge b;LcUi u;LcInstance o;ali_action(ALI_CATEGORY,4,u,s,&o);submit(u);answer(u,0,"",5);b.pad(0,u,s,nullptr);while(u.focusId!=LC_RESULT)pad(b,u,LC_DOWN);for(int k=0;k<3;k++)pad(b,u,LC_DOWN);CHECK(u.row==3);
  while(u.focusId!=ALI_USB_EXPORT)pad(b,u,LC_RIGHT);pad(b,u,LC_CROSS);CHECK(u.usbMode==1&&u.usbExportItem=="new-3");}
 {orbiscraft::LegacyBridge b;LcUi u;ali_usb_open(u,s,4);submit(u);answer(u,0,"",4);for(auto&r:u.rows){r.status="USB world";r.path="/mnt/usb0/"+r.id;}b.pad(0,u,s,nullptr);while(u.focusId!=LC_RESULT)pad(b,u,LC_DOWN);pad(b,u,LC_DOWN);pad(b,u,LC_DOWN);pad(b,u,LC_RIGHT);CHECK(u.focusId==LC_INSTALL);pad(b,u,LC_CROSS);CHECK(u.modal==9&&u.usbPending=="/mnt/usb0/new-2");}
 // Typing A first stays on the keyboard, and a job that ends meanwhile leaves the keyboard alone.
 {orbiscraft::LegacyBridge b;LcUi u=search();lc_row_action(u,s,3);submit(u);b.pad(0,u,s,nullptr);pad(b,u,LC_TRIANGLE);CHECK(u.modal==5);pad(b,u,LC_CROSS);pad(b,u,LC_CROSS);CHECK(u.modal==5&&u.edit=="AA"&&u.focusId==LC_KEY);
  answer(u,0,"Done. The mod is installed.",3);CHECK(u.modal==5&&u.tab==2&&u.listKind=="search"&&u.rows.size()==6);pad(b,u,LC_CROSS);CHECK(u.edit=="AAA");pad(b,u,LC_TRIANGLE);CHECK(u.request.find("modrinth.search")!=std::string::npos&&u.request.find("\"AAA\"")!=std::string::npos);}
 // A stopped download can be started again although lists were loaded in between.
 {LcUi u;LcInstance o;retryPath.clear();CHECK(!lc_services_control(3));ali_action(ALI_CATEGORY,0,u,s,&o);submit(u);answer(u,0,"",3);u.rows[1].update=true;u.row=1;lc_row_action(u,s,3);submit(u);const std::string job=jobPath;answer(u,1,"Incomplete download retained",0);CHECK(u.canRetry&&u.reloadList);u.reloadList=false;lc_search(u,s);submit(u);answer(u,0,"",3);CHECK(u.canRetry);
  lc_navigate(u,s,4);CHECK(lc_services_control(3));CHECK(jobPath==job&&lastRequest.find("mods.update")!=std::string::npos&&running&&queued);queued=false;CHECK(!lc_services_control(3));answer(u,0,"Done. The mod is installed.",3);CHECK(!u.canRetry&&u.tab==4&&u.message=="Done. The mod is installed.");CHECK(!lc_services_control(3));}
 // Pages of results: a failed next page is asked for again.
 {LcUi u;lc_navigate(u,s,3);submit(u);answer(u,0,"",20);u.totalResults=100;lc_page(u,s,1);CHECK(u.offset==20);submit(u);answer(u,1,"HTTP 503",0);CHECK(u.offset==0&&u.rows.size()==20);lc_page(u,s,1);CHECK(u.request.find("\"offset\":20")!=std::string::npos);}
 // 32 games: say so instead of adding one that cannot be shown.
 {LcUi u;lc_navigate(u,s,3);submit(u);answer(u,0,"",2);s.count=32;lc_row_action(u,s,3);CHECK(u.request.empty()&&u.message.find("32")!=std::string::npos);s.count=2;}
 {LcUi u;LcInstance o;ali_action(ALI_RESTORE,0,u,s,&o);submit(u);answer(u,0,"Select an item to restore",1);lc_row_action(u,s,1);submit(u);answer(u,0,"Select an item to restore",0);CHECK(ali_plain(u.message)=="It is back.");}
 {LcUi u;running=true;done=false;quiet=false;jobPath="root/jobs/p";std::filesystem::create_directories(jobPath);auto progress=[&](const char*t){std::ofstream f(jobPath+"/progress.json");f<<t;f.close();nextProgress=0;lc_services_poll(u);return u.serviceMessage;};
  CHECK(progress("{\"phase\":\"instance-export\",\"current\":12,\"total\":-1}")=="Backing up. Files done: 12");CHECK(progress("{\"phase\":\"download\",\"current\":3145728,\"total\":12582912}")=="Downloading: 3 of 12 MB");running=false;}

 // ---- 2.71: a game of any version ----
 running=false;queued=false;auto install=[&]{LcUi u;LcInstance o;LcUi::Row r;r.id="1.19.4";r.status="ready";u.tab=6;u.listKind="catalog";u.rows={r};lc_row_action(u,s,1);lc_input(u,s,LC_TRIANGLE,&o);submit(u);return u;};AliQuiet none;none.done={"versions"};
 {LcUi u=install();CHECK(u.tab==4&&u.serviceBusy);answer(u,0,"Ready",0);CHECK(u.makeVersion=="1.19.4"&&u.makeName=="Minecraft 1.19.4"&&!u.serviceBusy);
  u.modal=5;CHECK(turn(u,s,none,9,1)==0&&!u.makeVersion.empty());u.modal=0;copying=true;CHECK(turn(u,s,none,9,1)==0);copying=false;                       // an open question and a running copy come first
  CHECK(turn(u,s,none,9,1)==6&&u.createKind==10&&u.createVersion=="1.19.4"&&u.edit=="Minecraft 1.19.4"&&u.makeVersion.empty());CHECK(turn(u,s,none,9,1)==0);}
 {LcUi u=install();lc_services_control(2);CHECK(flagged("cancel.flag"));answer(u,1,"Stopped",0);CHECK(u.makeVersion.empty()&&u.canRetry&&turn(u,s,none,9,1)==0); // stopped: nothing is made
  CHECK(lc_services_control(3)&&!flagged("cancel.flag"));u.serviceBusy=true;answer(u,1,"java.net.UnknownHostException: x",0);CHECK(u.makeVersion.empty()&&u.canRetry&&ali_plain(u.message).find("internet")!=std::string::npos&&turn(u,s,none,9,1)==0); // offline: nothing is made
  CHECK(lc_services_control(3));answer(u,0,"Ready",0);CHECK(!u.canRetry&&turn(u,s,none,9,1)==6&&u.edit=="Minecraft 1.19.4");}                              // the second try still knows the name
 {LcUi u;LcInstance o;ali_action(ALI_FIX,0,u,s,&o);submit(u);answer(u,0,"Ready",0);CHECK(u.makeVersion.empty()&&turn(u,s,none,9,1)==0&&u.message=="The game files are complete.");} // Fix game files makes no second game
 {LcUi u;u.request="{\"schema\":1,\"action\":\"mods.auto\",\"instanceId\":\"i-1\",\"quiet\":false}";u.profile=true;submit(u);answer(u,1,"HTTP 503",0);CHECK(u.profile&&u.tab==0&&!u.canRetry&&u.message.find("is ready")!=std::string::npos);}
 // ---- checking a new version ----
 {LcUi u;u.tab=6;u.listKind="catalog";submit((u.request=ali_versions_request(u,false),u));CHECK(finish(u,0,rows({{"26.6","check"},{"26.5","check"},{"26.4","ready"}},"934 versions")));CHECK(u.rows.size()==3&&u.message.empty()&&u.versionNews==1&&!u.quietRequest.empty());u.quietRequest.clear();
  u.row=1;lc_row_action(u,s,1);submit(u);CHECK(finish(u,0,"schema=1\nmessage=This version works here.\ncount=0\n"));CHECK(u.modal==16&&u.infoTitle=="Minecraft 26.5"&&u.reloadList&&u.rows.size()==3&&u.makeVersion.empty());u.reloadList=false;lc_search(u,s);submit(u);finish(u,0,rows({{"26.7","check"},{"26.6","check"},{"26.5","ready"},{"26.4","ready"}}));CHECK(u.rows[u.row].id=="26.5"&&u.modal==16);
  u.modal=0;u.row=0;lc_row_action(u,s,1);submit(u);finish(u,1,"schema=1\nmessage=UnknownHostException\ncount=0\n");CHECK(!u.modal&&u.rows.size()==4&&ali_plain(u.message).find("internet")!=std::string::npos);}
 // ---- quiet jobs ----
 const std::string quietMods="{\"schema\":1,\"action\":\"mods.auto\",\"instanceId\":\"i-1\",\"quiet\":true}";
 auto calm=[](const LcUi&a,const LcUi&b){return a.tab==b.tab&&a.modal==b.modal&&a.message==b.message&&a.serviceTitle==b.serviceTitle&&a.serviceMessage==b.serviceMessage&&a.serviceBusy==b.serviceBusy&&a.rows.size()==b.rows.size()&&a.focusId==b.focusId&&a.focusValue==b.focusValue&&a.canRetry==b.canRetry&&a.profile==b.profile&&a.request==b.request;};
 for(int code:{0,1}){LcUi u;u.message="Hello";const LcUi before=u;CHECK(!lc_services_quiet(ROOT,quietMods)&&lc_services_quiet_running());{std::ofstream f(jobPath+"/progress.json");f<<"{\"phase\":\"download\",\"current\":3145728,\"total\":12582912}";}nextProgress=0;CHECK(!lc_services_poll(u)&&calm(u,before));
  const std::string job=jobPath;CHECK(finish(u,code,"schema=1\nmessage=HTTP 503\ncount=0\n")==!code&&calm(u,before)&&!lc_services_quiet_running()&&!std::filesystem::exists(job));}
 {LcUi u=search();CHECK(!lc_services_quiet(ROOT,quietMods));CHECK(lc_services_quiet(ROOT,quietMods)==EBUSY);const std::string job=jobPath;lc_row_action(u,s,3);const std::string wanted=u.request;submit(u);CHECK(jobPath==job&&flagged("cancel.flag")&&!queued==false); // the player first: the quiet job is told to stop
  CHECK(lc_services_submit(ROOT,"x",0,"")==EBUSY);finish(u,1,"schema=1\nmessage=Stopped\ncount=0\n");CHECK(running&&queued&&!quiet&&jobPath!=job&&lastRequest==wanted&&u.serviceBusy&&!std::filesystem::exists(job));answer(u,0,"Done. The mod is installed.",3);CHECK(u.tab==8&&u.profile);}
 {LcUi u=search();CHECK(!lc_services_quiet(ROOT,quietMods));lc_row_action(u,s,3);submit(u);lc_services_control(2);finish(u,1,"");CHECK(!running&&!u.serviceBusy&&u.message=="Stopped. Nothing was changed.");}          // stopped before it began
 {LcUi u=install();answer(u,1,"HTTP 503",0);CHECK(u.canRetry);CHECK(!lc_services_quiet(ROOT,quietMods));CHECK(lc_services_control(3)&&quiet);u.serviceBusy=true;finish(u,0,"");CHECK(running&&!quiet&&lastRequest.find("game.install")!=std::string::npos);answer(u,0,"Ready",0);CHECK(u.makeVersion=="1.19.4");}
 {LcUi u=install();answer(u,1,"HTTP 503",0);CHECK(!lc_services_quiet(ROOT,quietMods));finish(u,1,"");CHECK(lc_services_control(3));answer(u,0,"Ready",0);CHECK(!u.makeVersion.empty());}                                  // a quiet job does not take the place of "Try again"
 // The list of versions is made fresh under the player's hands: same highlighted version, also with a question open.
 for(int modal:{0,16}){LcUi u;AliQuiet q;u.tab=6;submit((u.listKind="catalog",u.request=ali_versions_request(u,false),u));finish(u,0,rows({{"26.4","ready"},{"26.3","ready"}}));u.row=1;u.focusId=modal?LC_ACCEPT:LC_RESULT;u.focusValue=modal?0:1;u.modal=modal;u.backId=LC_RESULT;u.backValue=1;
  turn(u,s,q,0,5);CHECK(lc_services_quiet_running()&&!u.serviceBusy&&u.quietRequest.empty()&&lastRequest.find("\"cacheOnly\":false")!=std::string::npos);finish(u,0,rows({{"26.5","check"},{"26.4","ready"},{"26.3","ready"}}));CHECK(u.versionNews==2&&u.rows.size()==3&&u.row==2&&u.modal==modal&&u.message.empty()&&(modal?u.backValue:u.focusValue)==2);}
 for(int how:{0,1}){LcUi u;AliQuiet q;u.tab=6;submit((u.listKind="catalog",u.request=ali_versions_request(u,false),u));finish(u,0,rows({{"26.4","ready"}}));turn(u,s,q,0,5);finish(u,how,how?"schema=1\nmessage=UnknownHostException\ncount=0\n":rows({{"26.4","ready"}},"Network refresh failed. Showing the saved list."));CHECK(u.versionNews==3&&u.rows.size()==1&&u.message.empty());} // offline
 {LcUi u;AliQuiet q;LcInstance o;u.tab=6;submit((u.listKind="catalog",u.request=ali_versions_request(u,false),u));finish(u,0,rows({{"26.4","ready"}}));turn(u,s,q,0,5);ali_action(ALI_VERSION_FILTER,2,u,s,&o);submit(u);finish(u,0,rows({{"26.5","check"}}));CHECK(u.rows.empty()&&running&&!quiet);finish(u,0,rows({{"26w50a","no"}}));CHECK(u.rows.size()==1&&u.rows[0].id=="26w50a");} // an answer for another filter is dropped
 {LcUi u;AliQuiet q;u.tab=6;submit((u.listKind="catalog",u.request=ali_versions_request(u,false),u));finish(u,1,"");CHECK(u.rows.empty()&&u.listFailed);turn(u,s,q,0,5);CHECK(quiet);finish(u,0,rows({{"26.4","ready"}}));CHECK(u.rows.size()==1&&!u.listFailed);} // no saved list at all
 // ---- when quiet jobs start ----
 {const int64_t t0=1800000000;auto mode=[&](int route,int fabric,int m,int64_t check,const char*missing,const char*mc){LcInstance i={};strcpy(i.id,"i-x");strcpy(i.minecraft,mc);strcpy(i.loader,"vanilla");i.route=route;i.fabric=fabric;i.ready=1;i.modsMode=m;i.modsCheck=check;strcpy(i.modsMissing,missing);return i;};LcUi u;
  auto due=[&](LcInstance i){LcStore t={};t.count=1;t.items[0]=i;AliQuiet q;q.done={"versions"};std::string r;const bool yes=ali_quiet_next(t,t0,q,r);if(yes){CHECK(r=="{\"schema\":1,\"action\":\"mods.auto\",\"instanceId\":\"i-x\",\"quiet\":true}");CHECK(!ali_quiet_next(t,t0,q,r));}return yes;};
  CHECK(due(mode(17,1,LC_MODS_AUTO,t0-86400,"","1.19.4"))&&!due(mode(17,1,LC_MODS_AUTO,t0-86399,"","1.19.4"))&&due(mode(17,1,LC_MODS_AUTO,t0-5,"sodium","1.19.4"))&&due(mode(25,1,LC_MODS_AUTO,t0+99999,"","26.5"))&&due(mode(25,1,LC_MODS_NONE,0,"","26.5")));
  CHECK(!due(mode(25,1,LC_MODS_NONE,0,"","26.4"))&&due(mode(25,1,LC_MODS_AUTO,0,"","26.4"))&&!due(mode(17,1,LC_MODS_KEEP,0,"","1.19.4"))&&!due(mode(17,1,LC_MODS_OFF,0,"","1.19.4"))&&!due(mode(17,0,LC_MODS_NONE,0,"","1.16.5"))&&!due(mode(0,1,LC_MODS_NONE,0,"","1.20.1"))&&!due(mode(263,0,LC_MODS_NONE,0,"","26.3")));
  LcInstance plain=mode(17,1,LC_MODS_AUTO,0,"","1.19.4");plain.plainGame=1;CHECK(!due(plain));
  LcStore t={};t.count=1;t.items[0]=mode(25,1,LC_MODS_AUTO,0,"","26.5");t.items[0].ready=0;AliQuiet q;std::string r;CHECK(ali_quiet_next(t,t0,q,r)&&r=="{\"schema\":1,\"action\":\"game.check\",\"version\":\"26.5\"}");CHECK(ali_quiet_next(t,t0,q,r)&&r.find("\"limit\":1,")!=std::string::npos);CHECK(!ali_quiet_next(t,t0,q,r));q.newest="26.6";CHECK(ali_quiet_next(t,t0,q,r)&&r.find("\"26.6\"")!=std::string::npos);q.newest="26.6";CHECK(!ali_quiet_next(t,t0,q,r));q.wanted={"gone","i-x"};CHECK(ali_quiet_next(t,t0,q,r)&&r.find("\"i-x\"")!=std::string::npos&&!ali_quiet_next(t,t0,q,r));
  // Only an idle launcher starts one.
  LcStore e={};auto starts=[&](std::function<void(LcUi&,AliQuiet&)> set,uint64_t now=9,uint64_t after=5){LcUi v;AliQuiet b;set(v,b);turn(v,e,b,now,after);const bool yes=lc_services_quiet_running();if(yes){CHECK(v.message.empty()&&!v.serviceBusy);finish(v,1,"");}return yes;};
  CHECK(starts([](LcUi&,AliQuiet&){})&&!starts([](LcUi&,AliQuiet&){},4,5)&&!starts([](LcUi&v,AliQuiet&){v.modal=1;})&&!starts([](LcUi&v,AliQuiet&){v.serviceBusy=true;})&&!starts([](LcUi&v,AliQuiet&){v.request="x";})&&!starts([](LcUi&v,AliQuiet&){v.accountRequired=true;}));
  for(int tab:{2,3,6,7,8,9,10,11})CHECK(!starts([=](LcUi&v,AliQuiet&){v.tab=tab;}));accountReadyNow=false;CHECK(!starts([](LcUi&,AliQuiet&){}));accountReadyNow=true;copying=true;CHECK(!starts([](LcUi&,AliQuiet&){}));copying=false;CHECK(!starts([](LcUi&,AliQuiet&b){b.done={"versions"};}));
  // The newest release is looked up, and checked when nobody has yet.
  LcUi w;AliQuiet b;turn(w,e,b,9,5);finish(w,0,rows({{"26.7","check"}}));CHECK(w.rows.empty()&&w.totalResults==0);turn(w,e,b,9,5);CHECK(quiet&&lastRequest.find("\"game.check\",\"version\":\"26.7\"")!=std::string::npos);CHECK(finish(w,0,"schema=1\nmessage=Yes. New. Not tested on PS4 yet.\n")&&!w.modal&&w.message.empty()&&w.tryVersion=="26.7");turn(w,e,b,9,5);CHECK(!running);
  for(const char*said:{"No. New. It needs an AliLauncher update.","UnknownHostException"}){LcUi n;AliQuiet k;turn(n,e,k,9,5);finish(n,0,rows({{"26.7","check"}}));turn(n,e,k,9,5);CHECK(quiet);finish(n,*said=='U',std::string("schema=1\nmessage=")+said+"\n");CHECK(n.tryVersion.empty()&&!n.modal&&n.message.empty());}
  for(const char*status:{"try","ready","no"}){LcUi n;AliQuiet k;turn(n,e,k,9,5);CHECK(finish(n,0,rows({{"26.7",status}}))==(status[0]=='t')&&n.tryVersion==(status[0]=='t'?"26.7":"")&&n.quietNewest.empty());}
  // Deleting a game: its quiet job ends first, then it is deleted without another press.
  LcUi d;d.profile=true;d.modal=3;d.quietBusy=true;LcStore g=s;CHECK(!lc_services_quiet(ROOT,quietMods));LcInstance o;lc_input(d,g,LC_CROSS,&o);CHECK(d.modal==3&&d.deleteWhenFree);turn(d,g,b,9,50);CHECK(flagged("cancel.flag")&&d.modal==3);finish(d,1,"");turn(d,g,b,9,50);CHECK(!d.modal&&!d.deleteWhenFree&&d.message.find("Deleted")==0);}
 // Sentences that are plain already stay as they are, in the list, in dialogs and in the message bar.
 {LcUi u;for(std::string x:{"Works on this PS4.","You can try it. It may have problems on the PS4.","New. Same parts as 26.4. Not tested on PS4 yet.","New. Press Check to see if it can start here.","It needs the old graphics library. Only 1.8.9 is built for PS4.","It needs a window system that is not built for PS4. 26.4 works.","Very old. It starts in another way that is not built for PS4.",
   "It uses a newer graphics and window library. AliLauncher needs an update.","It needs Java 26. This AliLauncher has Java 25.","It uses a system part this AliLauncher does not have.","Its file list is too big or damaged.","On. New versions come by themselves.","Off. The mods stay as they are now.","Start this game once first. Then you can change this.","Close the game first.","Sign in with an account that owns Minecraft first.",
   "Minecraft 26.5 must be checked again. Connect to the internet and wait a minute.","Minecraft 1.19.4 is not in this AliLauncher version. Your worlds are safe.","Files of Minecraft 1.19.4 are missing. Open Options for this game and choose Fix game files.","This game was made for Minecraft 1.19.4. Its worlds stay with that version.","This game's version file is damaged. Its worlds are safe.","A part of AliLauncher is missing. Install it again. Your worlds are safe."}){u.message=ali_plain(x);CHECK(u.message==x);}}
 printf("{\"checks\":%d}\n",checks);
}
