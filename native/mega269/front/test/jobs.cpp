// AliLauncher — created and maintained by AliHashemYT.
// 2.69: what the player sees after a background job, with the real lc_services_poll (cut out of services.cpp by test_ui.py).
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
#include "r4_bridge.h"
#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0
#endif
#define lstat stat
static std::atomic<bool> running(false),done(false),queued(false),stop(false),workerEnded(false);static std::string jobPath,lastRequest,jobList;static int outcome,jobTab;static uint64_t nextProgress;
static uint64_t sceKernelGetProcessTime(){return 1;}
#include "services_poll.inc"
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"line %d: %s [%s]\n",__LINE__,#x,u.message.c_str());exit(1);}}while(0)
static int checks=0;
int lc_init(LcStore*,const char*){return 0;} int lc_reload(LcStore*){return 0;} int lc_rename(LcStore*,const LcInstance*,const char*){return 0;} int lc_memory(LcStore*,const LcInstance*,int){return 0;}
int lc_trash(LcStore*,const LcInstance*){return 0;} int lc_select(LcStore*,const LcInstance*,int){return 0;} int lc_version(LcStore*,const LcInstance*,const char*,const char*,const char*){return 0;}
void lc_account_load(LcUi&,const LcStore&){}int lc_account_save(LcUi&,const LcStore&){return 0;}int lc_account_signout(const LcStore&){return 1;}int lc_account_storage(const LcStore&,bool){return 0;}
void ali_art(uint32_t*,const std::string&,int,int,int,int){}void ali_art_stop(){}std::string ali_asset(const char*n){return n;}
// The platform takes the request, then the service answers it.
static void submit(LcUi&u){static int n;jobPath="job/"+std::to_string(++n);std::filesystem::create_directories(jobPath);lastRequest=u.request;jobTab=u.tab;jobList=u.listKind;u.request.clear();u.serviceBusy=running=true;done=false;}
static void answer(LcUi&u,int code,const char*message,int n){std::ofstream f(jobPath+"/display.ini",std::ios::binary|std::ios::trunc);f<<"schema=1\ntitle=AliLauncher by AliHashemYT\nmessage="<<message<<"\ncount="<<n<<"\n";for(int k=0;k<n;k++)f<<"row."<<k<<".id=new-"<<k<<"\nrow."<<k<<".title=New "<<k<<"\n";f.close();outcome=code;done=true;if(!lc_services_poll(u))exit(2);}
int main(){
 jobPath="job";std::filesystem::create_directories(jobPath);LcStore s={};s.count=2;for(int n=0;n<2;n++){auto&i=s.items[n];snprintf(i.id,sizeof(i.id),"i-%d",n);strcpy(i.name,"Game");strcpy(i.minecraft,n?"26.4":"1.20.1");strcpy(i.loader,n?"vanilla":"fabric");}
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
 {LcUi u;running=true;done=false;jobPath="job/p";std::filesystem::create_directories(jobPath);auto progress=[&](const char*t){std::ofstream f(jobPath+"/progress.json");f<<t;f.close();nextProgress=0;lc_services_poll(u);return u.serviceMessage;};
  CHECK(progress("{\"phase\":\"instance-export\",\"current\":12,\"total\":-1}")=="Backing up. Files done: 12");CHECK(progress("{\"phase\":\"download\",\"current\":3145728,\"total\":12582912}")=="Downloading: 3 of 12 MB");running=false;}
 printf("{\"checks\":%d}\n",checks);
}
