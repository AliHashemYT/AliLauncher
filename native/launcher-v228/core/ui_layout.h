#pragma once
#include "ui.h"
#include "input.h"
struct LcTarget {orbiscraft::Rect rect;int id,value;unsigned flags;std::string label;};
enum {LC_NAV=1,LC_CARD=2,LC_PLAY=3,LC_TEMPLATE=4,LC_SETTING=5,LC_NAME=6,LC_KEY=7,LC_ACCEPT=8,LC_ERASE=9,LC_DELETE=10,LC_CANCEL=11,LC_SEARCH=12,LC_SCROLL=13,LC_CONTEXT=14,LC_CREATE=100,LC_PROFILE_ACTION=101,LC_BACK=102,LC_RESULT=1000,LC_ACCOUNT=1001,LC_DOWNLOAD=1002,LC_PAGE=1003,LC_INSTALL=1004,LC_SEARCH_GO=1005,LC_REMOVE=1010,LC_UPDATE=1011,ALI_SORT=1100,ALI_FILTER,ALI_VIEW,ALI_GROUP,ALI_IMPORT,ALI_UNTESTED,ALI_DETAIL,ALI_CATEGORY,ALI_COVER,ALI_CHECK_UPDATES,ALI_UPDATE_ALL,ALI_CHECK_ROW,ALI_PREVIEW,ALI_BACKUP,ALI_RESTORE,ALI_GROUP_FILTER,ALI_DISPLAY};
static const int LC_NAV_TABS[]={0,2,3,4,5,7};
static const char*LC_NAV_NAMES[]={"My Instances","Browse Mods","Modpacks","Downloads","Settings","Account"};
inline orbiscraft::Rect lc_card_rect(int slot){return {204.f+(slot%3)*266,202.f+(slot/3)*226,250,224};}
inline orbiscraft::Rect lc_search_rect(){return {204,29,680,46};}
inline orbiscraft::Rect lc_result_rect(int slot){return {204,304.f+slot*59,788,55};}
inline orbiscraft::Rect lc_name_rect(){return {321,225,870,56};}
std::vector<LcTarget> lc_targets(const LcUi&,const LcStore&);
