#include "ui_layout.h"
#include <algorithm>
#include <string.h>
#include <ctype.h>
static std::string low(std::string s){for(auto&c:s)c=tolower((unsigned char)c);return s;}
static std::string quote(const std::string&s){std::string r="\"";for(unsigned char c:s){if(c=='"'||c=='\\')r+='\\';if(c>=32)r+=c;}return r+'"';}
std::vector<int> ali_templates(const LcUi&u){return u.showUntested?std::vector<int>{1,0,2,3,5,4,6,7}:std::vector<int>{1,0,2,3,5};}
std::vector<int> ali_library(const LcUi&u,const LcStore&s){std::vector<int> r;auto query=low(u.libraryQuery);for(int n=0;n<s.count;n++){const auto&i=s.items[n];if(low(std::string(i.name)+" "+i.minecraft+" "+i.loader+" "+i.group).find(query)==std::string::npos)continue;if(u.libraryFilter==1&&strcmp(i.loader,"fabric")||u.libraryFilter==2&&strcmp(i.loader,"vanilla"))continue;if(!u.groupFilter.empty()&&u.groupFilter!=i.group)continue;r.push_back(n);}
 std::stable_sort(r.begin(),r.end(),[&](int a,int b){const auto&x=s.items[a];const auto&y=s.items[b];if(u.librarySort==1)return low(x.name)<low(y.name);if(u.librarySort==2)return std::string(x.minecraft)>y.minecraft;return x.lastPlayed>y.lastPlayed;});return r;
}
void ali_request(LcUi&u,const std::string&action,const LcStore&s,const std::string& fields){if(u.serviceBusy){u.message="A task is running; Downloads has pause/cancel controls";return;}u.requestAction=action;u.request="{\"schema\":1,\"action\":"+quote(action)+",\"instanceId\":"+quote(s.count?s.items[u.selected].id:"")+",\"category\":"+std::to_string(u.contentCategory)+",\"world\":"+quote(u.worldTarget)+",\"query\":"+quote(u.query)+",\"filter\":"+std::to_string(u.tab==8?u.contentFilter:0)+",\"sort\":"+std::to_string(u.tab==8?u.contentSort:0)+(fields.empty()?"":","+fields)+"}";u.message="Loading...";}
int ali_action(int id,int value,LcUi&u,LcStore&s,LcInstance*){
 switch(id){
 case ALI_TOP_NAV:u.profile=false;lc_navigate(u,s,value);return 0;
 case ALI_INSTANCE_SETTINGS:lc_profile_action(u,s,3);return 0;
 case ALI_SORT:if(u.tab==8){u.contentSort=!u.contentSort;ali_request(u,"content.list",s);}else u.librarySort=(u.librarySort+1)%3;return 0;
 case ALI_FILTER:if(u.tab==8){u.contentFilter=(u.contentFilter+1)%3;ali_request(u,"content.list",s);}else u.libraryFilter=(u.libraryFilter+1)%3;return 0;
 case ALI_DISPLAY:u.outputWidth=u.outputWidth==1920?1280:1920;u.message="Changing launcher output; game rendering settings remain separate";return 0;
 case ALI_VIEW:u.listView=!u.listView;return 0;
 case ALI_GROUP:u.edit=s.count?s.items[u.selected].group:"";u.modal=8;return 0;
 case ALI_GROUP_FILTER:{std::vector<std::string>groups={""};for(int n=0;n<s.count;n++){std::string g=s.items[n].group;if(!g.empty()&&std::find(groups.begin(),groups.end(),g)==groups.end())groups.push_back(g);}auto at=std::find(groups.begin(),groups.end(),u.groupFilter);u.groupFilter=groups[(at==groups.end()?0:(at-groups.begin()+1)%groups.size())];return 0;}
 case ALI_IMPORT:lc_navigate(u,s,9);return 0;
 case ALI_UNTESTED:u.showUntested=!u.showUntested;if(!u.showUntested&&u.createKind!=0&&u.createKind!=1&&u.createKind!=2&&u.createKind!=3&&u.createKind!=5)u.createKind=1;return 0;
 case ALI_DETAIL:u.detailTab=value;u.contentCategory=value==0?0:value==1?5:6;u.tab=8;u.listKind="content";u.query.clear();u.rows.clear();ali_request(u,"content.list",s);return 0;
 case ALI_CATEGORY:u.worldTarget.clear();u.contentCategory=value;u.detailTab=0;u.tab=8;u.listKind="content";u.query.clear();u.rows.clear();ali_request(u,"content.list",s);return 0;
 case ALI_COVER:u.profile=true;u.tab=10;u.listKind="covers";u.rows.clear();u.row=0;ali_request(u,"appearance.list",s);return 0;
 case ALI_CHECK_UPDATES:if(u.contentCategory!=0){u.message="Updates apply to managed Modrinth mods";return 0;}ali_request(u,"content.updates",s);return 0;
 case ALI_UPDATE_ALL:{if(u.contentCategory!=0)return 0;std::string selected="[";for(const auto&r:u.rows)if(r.selected){if(selected.size()>1)selected+=',';selected+=quote(r.id);}selected+=']';ali_request(u,"content.updateAll",s,"\"selected\":"+selected);return 0;}
 case ALI_CHECK_ROW:if(value>=0&&value<(int)u.rows.size())u.rows[value].selected=!u.rows[value].selected;return 0;
 case ALI_BACKUP:ali_request(u,"instance.backup",s);return 0;
 case ALI_RESTORE:u.tab=10;u.row=0;u.listKind=value==1?"instance-trash":"content-trash";ali_request(u,value==1?"instance.trashList":"content.trashList",s);return 0;
 default:return -1;
 }
}

void ali_group_save(LcUi&u,const LcStore&s){ali_request(u,"appearance.set",s,"\"group\":"+quote(u.edit));}

void ali_page(LcUi&u,const LcStore&s,int direction){
 if(u.tab==0&&!u.profile){auto items=ali_library(u,s);auto at=std::find(items.begin(),items.end(),u.selected);int n=at==items.end()?0:int(at-items.begin());if(!items.empty())u.selected=items[std::max(0,std::min(int(items.size()-1),n+direction*(u.listView?7:6)))];return;}
 int count=u.tab==8&&u.listKind=="content"?4:5;int next=u.row/count*count+direction*count;
 if(u.listKind=="search"&&(next<0||next>=int(u.rows.size()))){lc_page(u,s,direction);return;}
 u.row=std::max(0,std::min(std::max(0,int(u.rows.size()-1)),next));
}
