#pragma once
#include "ui.h"
#include "input.h"
// Rendering and input consume the same geometry, including every visible button.
struct LcTarget {orbiscraft::Rect rect;int id,value;unsigned flags;std::string label;};
enum {LC_NAV=1,LC_CARD=2,LC_PLAY=3,LC_TEMPLATE=4,LC_SETTING=5,LC_NAME=6,
 LC_KEY=7,LC_ACCEPT=8,LC_ERASE=9,LC_DELETE=10,LC_CANCEL=11,LC_SEARCH=12,
 LC_SCROLL=13,LC_CONTEXT=14,LC_CREATE=100,LC_PROFILE_ACTION=101,LC_BACK=102,
 LC_RESULT=1000,LC_ACCOUNT=1001,LC_DOWNLOAD=1002,LC_PAGE=1003,LC_INSTALL=1004,
 LC_SEARCH_GO=1005,LC_REMOVE=1010,LC_UPDATE=1011};
static const int LC_NAV_TABS[]={0,2,3,4,5,7};
static const char*const LC_NAV_NAMES[]={"My Modpacks","Browse Mods","Browse Modpacks","Downloads","Settings","Account"};
inline orbiscraft::Rect lc_card_rect(int slot){return {268.f+(slot%3)*322.f,178.f+(slot/3)*208.f,302,192};}
inline orbiscraft::Rect lc_search_rect(){return {268,208,786,50};}
inline orbiscraft::Rect lc_result_rect(int slot){return {268,307.f+slot*66,946,60};}
inline orbiscraft::Rect lc_name_rect(){return {321,225,870,56};}
std::vector<LcTarget> lc_targets(const LcUi&,const LcStore&);
