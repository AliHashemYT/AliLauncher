// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.51: two-pane native USB and instance file management; upstream notices remain intact.
#pragma once
#include "store.h"
#include <stdint.h>
#include <string>
#include <vector>
enum { LC_UP=16,LC_RIGHT=32,LC_DOWN=64,LC_LEFT=128,LC_L1=1024,LC_R1=2048,LC_TRIANGLE=4096,LC_CIRCLE=8192,LC_CROSS=16384,LC_SQUARE=32768,LC_OPTIONS=8 };
struct LcUi {
 int tab=0,selected=0,focus=0,modal=0,key=0,setting=0,createKind=1;
 bool confirmDelete=false,shift=false,accountRequired=false;
 bool profile=false,navFocus=false,toolbarFocus=false;
 int navIndex=0,profileAction=0;
 std::string edit,message;
 uint64_t copiedBytes=0,copiedFiles=0;
 struct Row {std::string id,title,description,status,version,actionId,icon,author,filename,path;bool enabled=true,update=false,selected=false;};
 std::vector<Row> rows;
 std::string query,request,serviceTitle,serviceMessage,listKind,projectId,requestAction,clientId;
 int row=0,offset=0,totalResults=0,versionFilter=0,sort=0,category=0,serviceControl=0;
 bool serviceBusy=false;
 int nativeExperimentRequest=0; // explicit separate-process diagnostic only
 std::string accountId,accountName="OrbisCraft",overrideId,overrideName;
 bool privateDevelopment=false,useOverride=false,rememberAccount=false;
 int accountRow=0;
 bool showUntested=false,listView=false; int librarySort=0,libraryFilter=0,detailTab=0,contentCategory=0;
 std::string libraryQuery,groupFilter,worldTarget; int coverChoice=0,contentSort=0,contentFilter=0;
 int contentCounts[7]={}; int outputWidth=1280;
 // UI-only USB state. No instance paths or worlds move until explicit confirmation.
 std::string usbPath,usbPending,usbExportItem,usbReturnQuery;
 int usbCategory=0,usbMode=0; // 0 import, 1 export
 // Manual file manager never loads worlds or changes versions automatically.
 std::vector<Row> fmRows[2]; // 0 USB, 1 selected instance game directory
 std::string fmPath[2],fmClipboardPane,fmClipboardDestination,fmPendingAction;
 std::vector<std::string> fmClipboard;
 std::string fmFree[2],fmCapacity[2],fmRoot[2];
 int fmPane=0,fmIndex[2]={0,0}; bool fmOverwrite=false;

};
void lc_draw(uint32_t*,const unsigned char*,LcUi&,const LcStore&,bool connected,bool busy);
void lc_draw_loading(uint32_t*,const unsigned char*,int fabric,int phase,uint64_t elapsedUs,uint64_t phaseAgeUs);
// 1 play,2 exit,3 clone. Other edits/creates run through the store.
int lc_input(LcUi&,LcStore&,uint32_t,LcInstance*);
void lc_search(LcUi&,const LcStore&);
void lc_page(LcUi&,const LcStore&,int);
void lc_row_action(LcUi&,LcStore&,int);
void lc_account_load(LcUi&,const LcStore&);
int lc_account_save(LcUi&,const LcStore&);
int lc_account_signout(const LcStore&);
int lc_account_storage(const LcStore&,bool);
void lc_draw_failure(uint32_t*,const unsigned char*,int);
void lc_navigate(LcUi&,const LcStore&,int);
void lc_profile_action(LcUi&,const LcStore&,int);

std::vector<int> ali_library(const LcUi&,const LcStore&);
std::vector<int> ali_templates(const LcUi&);
int ali_action(int,int,LcUi&,LcStore&,LcInstance*);
void ali_request(LcUi&,const std::string&,const LcStore&,const std::string& fields="");

void ali_group_save(LcUi&,const LcStore&);

void ali_page(LcUi&,const LcStore&,int);

void ali_usb_open(LcUi&,const LcStore&,int category,int mode=0,const std::string& contentId="");
void ali_usb_list(LcUi&,const LcStore&,const std::string& path);
void ali_usb_confirm(LcUi&,const LcStore&);
void ali_usb_back(LcUi&,const LcStore&);

void ali_fm_open(LcUi&,const LcStore&);
void ali_fm_refresh(LcUi&,const LcStore&);
void ali_fm_back(LcUi&,const LcStore&);
void ali_fm_confirm(LcUi&,const LcStore&);
void ali_fm_name(LcUi&,const LcStore&);
void ali_fm_accept_rows(LcUi&);
