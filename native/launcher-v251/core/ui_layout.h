// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.51: two-pane native USB and instance file management; upstream notices remain intact.
#pragma once
#include "ui.h"
#include "input.h"
struct LcTarget {orbiscraft::Rect rect;int id,value;unsigned flags;std::string label;};
enum {LC_NAV=1,LC_CARD=2,LC_PLAY=3,LC_TEMPLATE=4,LC_SETTING=5,LC_NAME=6,LC_KEY=7,LC_ACCEPT=8,LC_ERASE=9,LC_DELETE=10,LC_CANCEL=11,LC_SEARCH=12,LC_SCROLL=13,LC_CONTEXT=14,LC_CREATE=100,LC_PROFILE_ACTION=101,LC_BACK=102,LC_RESULT=1000,LC_ACCOUNT=1001,LC_DOWNLOAD=1002,LC_PAGE=1003,LC_INSTALL=1004,LC_SEARCH_GO=1005,LC_REMOVE=1010,LC_UPDATE=1011,ALI_SORT=1100,ALI_FILTER,ALI_VIEW,ALI_GROUP,ALI_IMPORT,ALI_UNTESTED,ALI_DETAIL,ALI_CATEGORY,ALI_COVER,ALI_CHECK_UPDATES,ALI_UPDATE_ALL,ALI_CHECK_ROW,ALI_PREVIEW,ALI_BACKUP,ALI_RESTORE,ALI_GROUP_FILTER,ALI_DISPLAY,ALI_TOP_NAV,ALI_INSTANCE_SETTINGS,ALI_USB_IMPORT,ALI_USB_EXPORT,ALI_USB_UP,ALI_USB_DRIVES,ALI_USB_SELECT,ALI_USB_CANCEL,ALI_USB_ICON,ALI_USB_PACK,ALI_MEMORY_APPLY,ALI_FM_OPEN,ALI_FM_PANE,ALI_FM_ROW,ALI_FM_CHECK,ALI_FM_UP,ALI_FM_COPY,ALI_FM_PASTE,ALI_FM_RENAME,ALI_FM_MKDIR,ALI_FM_DELETE,ALI_FM_RESCAN,ALI_FM_DIAGNOSTICS,ALI_FM_RESTORE,ALI_FM_OVERWRITE,ALI_RUNTIME_CATALOG,ALI_LOG_EXPORT};
static const int LC_NAV_TABS[]={0,2,3,4,5,7};
static const char*LC_NAV_NAMES[]={"My Instances","Browse Mods","Modpacks","Downloads","Settings","Account"};
inline orbiscraft::Rect lc_card_rect(int slot){return {204.f+(slot%3)*266,202.f+(slot/3)*226,250,224};}
inline orbiscraft::Rect lc_search_rect(){return {204,29,680,46};}
inline orbiscraft::Rect lc_result_rect(int slot){return {204,304.f+slot*59,788,55};}
inline orbiscraft::Rect lc_name_rect(){return {321,225,870,56};}
std::vector<LcTarget> lc_targets(const LcUi&,const LcStore&);

// Shared page geometry: drawing and hit-testing must use these same bounds.
inline bool ali_profile_header(const LcUi&u,const LcStore&s){if(u.listKind.rfind("fm-",0)==0||u.listKind.rfind("usb-",0)==0)return false;return s.count&&(u.tab==8||(u.profile&&u.tab!=1&&u.tab!=4&&u.tab!=7));}
inline bool ali_detail_page(const LcUi&u,const LcStore&s){return ali_profile_header(u,s)&&(u.tab==0||u.tab==8);}
inline orbiscraft::Rect ali_row_rect(const LcUi&u,const LcStore&s,int n){if(u.listKind.rfind("usb-",0)==0)return {204,260.f+n*74,788,68};if(u.tab==8&&u.listKind=="content")return {204,394.f+n*59,788,55};return ali_profile_header(u,s)?orbiscraft::Rect{204,326.f+n*62,788,56}:orbiscraft::Rect{204,204.f+n*82,788,72};}
inline int ali_settings_actions_y(const LcUi&u,const LcStore&s){return ali_profile_header(u,s)?294:156;}
inline orbiscraft::Rect ali_setting_rect(const LcUi&u,const LcStore&s,int n){return {204,float(ali_settings_actions_y(u,s)+50+n*41),788,37};}
inline int ali_page_title_y(const LcUi&u,const LcStore&s){return ali_profile_header(u,s)?249:103;}
inline int ali_page_subtitle_y(const LcUi&u,const LcStore&s){return ali_profile_header(u,s)?286:147;}

inline orbiscraft::Rect ali_fm_pane_rect(int pane){return {204.f+pane*398,226,390,391};}
inline orbiscraft::Rect ali_fm_row_rect(int pane,int slot){return {210.f+pane*398,274.f+slot*42,378,38};}
