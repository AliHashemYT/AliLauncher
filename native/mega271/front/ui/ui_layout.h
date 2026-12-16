// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.71: plain-language launcher with a single focus; upstream notices remain intact.
#pragma once
#include "ui.h"
#include "input.h"
// hint is a short explanation drawn next to (or under) the label.
struct LcTarget {orbiscraft::Rect rect;int id,value;unsigned flags;std::string label,hint;};
enum {LC_NAV=1,LC_CARD=2,LC_PLAY=3,LC_TEMPLATE=4,LC_SETTING=5,LC_NAME=6,LC_KEY=7,LC_ACCEPT=8,LC_ERASE=9,LC_DELETE=10,LC_CANCEL=11,LC_SEARCH=12,LC_SCROLL=13,LC_CONTEXT=14,LC_CREATE=100,LC_PROFILE_ACTION=101,LC_BACK=102,LC_RESULT=1000,LC_ACCOUNT=1001,LC_DOWNLOAD=1002,LC_PAGE=1003,LC_INSTALL=1004,LC_SEARCH_GO=1005,LC_REMOVE=1010,LC_UPDATE=1011,ALI_SORT=1100,ALI_FILTER,ALI_VIEW,ALI_GROUP,ALI_IMPORT,ALI_UNTESTED,ALI_DETAIL,ALI_CATEGORY,ALI_COVER,ALI_CHECK_UPDATES,ALI_UPDATE_ALL,ALI_CHECK_ROW,ALI_PREVIEW,ALI_BACKUP,ALI_RESTORE,ALI_GROUP_FILTER,ALI_DISPLAY,ALI_TOP_NAV,ALI_INSTANCE_SETTINGS,ALI_USB_IMPORT,ALI_USB_EXPORT,ALI_USB_UP,ALI_USB_DRIVES,ALI_USB_SELECT,ALI_USB_CANCEL,ALI_USB_ICON,ALI_USB_PACK,ALI_MEMORY_APPLY,ALI_FM_OPEN,ALI_FM_PANE,ALI_FM_ROW,ALI_FM_CHECK,ALI_FM_UP,ALI_FM_COPY,ALI_FM_PASTE,ALI_FM_RENAME,ALI_FM_MKDIR,ALI_FM_DELETE,ALI_FM_RESCAN,ALI_FM_DIAGNOSTICS,ALI_FM_RESTORE,ALI_FM_OVERWRITE,ALI_RUNTIME_CATALOG,ALI_LOG_EXPORT,ALI_ACCOUNT_MORE,ALI_OPTIONS,ALI_EVERY,ALI_VERSION_FILTER,ALI_VERSION_SEARCH,ALI_AUTO_MODS,ALI_FIX,ALI_BACKUPS=1190};
// LC_PROFILE_ACTION values: 0 play, 1 mods, 2 get mods, 3 settings, 5 copy, 6 worlds, 7 texture packs.
static const int LC_NAV_COUNT=7;
static const int LC_NAV_TABS[LC_NAV_COUNT]={0,1,2,3,4,5,7};
static const char*const LC_NAV_NAMES[LC_NAV_COUNT]={"My Games","New Game","Get Mods","Modpacks","Downloads","Settings","Account"};
static const int ALI_X=244,ALI_W=1012,ALI_CARDS=6,ALI_ROWS=5,ALI_FM_ROWS=8;
inline orbiscraft::Rect lc_card_rect(int slot){return {ALI_X+(slot%3)*342.f,112.f+(slot/3)*246,328,232};}
inline orbiscraft::Rect lc_search_rect(){return {ALI_X,112,836,50};}
inline orbiscraft::Rect lc_name_rect(){return {321,225,870,56};}
std::vector<LcTarget> lc_targets(const LcUi&,const LcStore&);

// Shared page geometry: drawing and hit-testing must use these same bounds.
inline bool ali_typing(const LcUi&u){return u.modal==1||u.modal==2||u.modal==4||u.modal==5||u.modal==6||u.modal==8||u.modal==11;}
inline bool ali_search_page(const LcUi&u){return (u.tab==2||u.tab==3)&&(u.listKind.empty()||u.listKind=="search");}
inline bool ali_game_page(const LcUi&u,const LcStore&s){return u.tab==0&&u.profile&&s.count>0;}
inline bool ali_list_page(const LcUi&u){return u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9||u.tab==10;}
inline orbiscraft::Rect ali_row_rect(const LcUi&u,int n){
 if((u.tab==8&&u.listKind=="content")||u.tab==6)return {ALI_X,206.f+n*77,ALI_W,71};
 if(ali_search_page(u)||u.listKind.rfind("usb-",0)==0)return {ALI_X,180.f+n*82,ALI_W,76};
 return {ALI_X,112.f+n*86,ALI_W,80};
}
inline orbiscraft::Rect ali_menu_rect(int n,bool tight=false){return {ALI_X,112.f+n*(tight?57:62),ALI_W,tight?50.f:54.f};}
inline orbiscraft::Rect ali_game_rect(int n){return {620,112.f+n*80,636,70};}
inline orbiscraft::Rect ali_fm_pane_rect(int pane){return {ALI_X+pane*510.f,198,502,400};}
inline orbiscraft::Rect ali_fm_row_rect(int pane,int slot){return {ALI_X+6+pane*510.f,240.f+slot*43,490,38};}
