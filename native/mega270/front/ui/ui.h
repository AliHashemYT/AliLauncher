// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.70: plain-language launcher with a single focus; upstream notices remain intact.
#pragma once
#include "store.h"
#include <stdint.h>
#include <string>
#include <vector>
enum { LC_UP=16,LC_RIGHT=32,LC_DOWN=64,LC_LEFT=128,LC_L1=1024,LC_R1=2048,LC_TRIANGLE=4096,LC_CIRCLE=8192,LC_CROSS=16384,LC_SQUARE=32768,LC_OPTIONS=8 };
struct LcUi {
 int tab=0,selected=0,focus=0,modal=0,key=0,setting=0,createKind=8;
 bool confirmDelete=false,shift=false,accountRequired=false;
 bool profile=false,navFocus=false,toolbarFocus=false;
 int navIndex=0,profileAction=0;
 std::string edit,message;
 uint64_t copiedBytes=0,copiedFiles=0;
 struct Row {std::string id,title,description,status,version,actionId,icon,author,filename,path;bool enabled=true,update=false,selected=false;};
 std::vector<Row> rows;
 std::string query,request,serviceTitle,serviceMessage,listKind,projectId,requestAction,clientId;
 int row=0,offset=0,totalResults=0,versionFilter=1,sort=0,category=0,serviceControl=0;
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
 // 2.69: one focus for every page. D-pad moves it, Cross uses it, and it is always drawn.
 int focusId=0,focusValue=0; bool focusAuto=true,focusVisible=true; std::string focusPage;
 std::string backPage; int backId=0,backValue=0; // a closed dialog returns to the control that opened it
 bool accountMore=false; // the rarely needed sign-in options are folded away
 bool listFailed=false;  // the last list could not be loaded, so an empty page does not mean "nothing there"
 bool reloadList=false;  // a finished job changed the mods: load the list again
 bool canRetry=false;    // a download or copy failed or was paused, and can be started again
 std::vector<std::string> fmPicked; // the files the open dialog is about, fixed when it opens
 std::string shownQuery; int shownOffset=0; // the search results on the screen right now
 std::string jobNote;    // what that job said, shown once the list is back
 std::string projectTitle; // the modpack whose versions are shown
 std::string openGame;   // a new game made by a job: open its page
 // 2.70: every Minecraft version, and mods that are looked after in the background.
 std::string createVersion;          // the version of createKind 10
 std::string makeVersion,makeName;   // its files are installed: the platform makes the game now
 std::string newestVersion;          // the newer release on the New Game page ("" = none)
 std::string infoTitle,infoText;     // dialog 16
 std::string listRow;                // the version the list stays on when it is loaded again
 std::string quietRequest;           // looks for new versions without disturbing the player
 std::string quietNewest,askedNewest; // a new release that was not checked yet, and the one that is being checked
 std::string tryVersion;             // the newest release, when the check says it can be tried
 int versionNews=0;                  // 0 the saved list, 1 looking for new versions, 2 up to date, 3 no internet
 bool quietBusy=false,deleteWhenFree=false;
};
void lc_draw(uint32_t*,const unsigned char*,LcUi&,const LcStore&,bool connected,bool busy);
void lc_draw_loading(uint32_t*,const unsigned char*,int fabric,int phase,uint64_t elapsedUs,uint64_t phaseAgeUs);
void lc_loading_title(const char*minecraft); // which version the loading picture names
// 1 play, 2 exit, 3 copy a game, 4 sign in, 5 Java test, 6 make a new game (u.edit, u.createKind, u.createVersion).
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

// 2.69 plain-language helpers shared by drawing, hit-testing and actions.
bool ali_new_java(const LcInstance&);            // 26.x: its own Java and fixed memory
bool ali_takes_mods(const LcInstance&);          // Fabric or Forge can run in it
bool ali_auto_mods(const LcInstance&);           // the launcher keeps Sodium and the controller mod up to date
std::string ali_mods_note(const LcInstance&);    // what is not out yet for this version
bool ali_can_download_mods(const LcInstance&);   // the online mod service installs into 1.20.1 Fabric only
std::string ali_kind(const LcInstance&);         // "Smooth mods + controller"
struct AliTemplate {const char*name,*title,*hint;};
AliTemplate ali_template(int kind);
std::string ali_plain(const std::string&);       // service messages in everyday words
bool ali_pick_downloadable(LcUi&,const LcStore&);
bool ali_games_full(LcUi&,const LcStore&);        // true, with a message, when no more games fit
int ali_menu_tab(const LcUi&);                   // the menu entry the current page belongs to
std::string ali_game_name(const std::string&);   // any title as a name the launcher accepts
// 2.70: the list of every version.
std::string ali_versions_request(const LcUi&,bool online);
std::string ali_json(const std::string&);
void ali_make_version(LcUi&,const LcStore&,const std::string&version);
// Background jobs, one at a time and each once per launcher start: which is next? Never one the player waits for.
struct AliQuiet {std::vector<std::string> done,wanted;std::string newest;};
bool ali_quiet_next(const LcStore&,int64_t now,AliQuiet&,std::string&request);
