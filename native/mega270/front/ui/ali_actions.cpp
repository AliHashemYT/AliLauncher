// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.70: plain-language launcher with a single focus; upstream notices remain intact.
#include "ui_layout.h"
#include <algorithm>
#include <string.h>
#include <ctype.h>
#include <stdio.h>
#include <time.h>
static std::string low(std::string s){for(auto&c:s)c=tolower((unsigned char)c);return s;}
static std::string quote(const std::string&s){std::string r="\"";for(unsigned char c:s){if(c=='"'||c=='\\')r+='\\';if(c>=32)r+=c;}return r+'"';}
std::vector<int> ali_templates(const LcUi&u){if(u.showUntested)return {9,0,3,5,4,6};if(u.newestVersion.empty())return {8,1,7};return {8,10,1,7};}
std::vector<int> ali_library(const LcUi&u,const LcStore&s){std::vector<int> r;auto query=low(u.libraryQuery);for(int n=0;n<s.count;n++){const auto&i=s.items[n];if(low(std::string(i.name)+" "+i.minecraft+" "+i.loader+" "+i.group).find(query)==std::string::npos)continue;if(u.libraryFilter==1&&strcmp(i.loader,"fabric")||u.libraryFilter==2&&strcmp(i.loader,"vanilla"))continue;if(!u.groupFilter.empty()&&u.groupFilter!=i.group)continue;r.push_back(n);}
 std::stable_sort(r.begin(),r.end(),[&](int a,int b){const auto&x=s.items[a];const auto&y=s.items[b];if(u.librarySort==1)return low(x.name)<low(y.name);if(u.librarySort==2)return std::string(x.minecraft)>y.minecraft;return x.lastPlayed>y.lastPlayed;});return r;
}
void ali_request(LcUi&u,const std::string&action,const LcStore&s,const std::string& fields){if(u.serviceBusy){u.message="Something is still running. Wait for it, or stop it in Downloads.";return;}u.requestAction=action;u.request="{\"schema\":1,\"action\":"+quote(action)+",\"instanceId\":"+quote(s.count?s.items[u.selected].id:"")+",\"category\":"+std::to_string(action.rfind("usb.",0)==0?u.usbCategory:u.contentCategory)+",\"world\":"+quote(u.worldTarget)+",\"query\":"+quote(u.query)+",\"filter\":"+std::to_string(u.tab==8?u.contentFilter:0)+",\"sort\":"+std::to_string(u.tab==8?u.contentSort:0)+(fields.empty()?"":","+fields)+"}";u.message="Loading...";}

void ali_usb_list(LcUi&u,const LcStore&s,const std::string&path){
 if(u.serviceBusy){u.message="Wait for the current job to finish first";return;}
 if(u.usbPath!=path)u.query.clear();u.usbPath=path;u.tab=10;u.listKind="usb-browse";u.rows.clear();u.row=0;
 ali_request(u,"usb.list",s,"\"usbPath\":"+quote(path)+",\"usbCategory\":"+std::to_string(u.usbCategory));
}
void ali_usb_open(LcUi&u,const LcStore&s,int category,int mode,const std::string&contentId){
 if(u.serviceBusy){u.message="Wait for the current job to finish first";return;}
 if(!s.count&&category!=8){u.message="Pick a game first";return;}
 u.usbCategory=category;u.usbMode=mode;u.usbExportItem=contentId;u.usbPending.clear();u.usbReturnQuery=u.query;u.profile=s.count>0;
 if(mode==0&&category==1&&u.worldTarget.empty()){
  u.tab=10;u.listKind="usb-world-target";u.rows.clear();u.row=0;
  ali_request(u,"content.importList",s);return;
 }
 ali_usb_list(u,s,"");
}
void ali_usb_back(LcUi&u,const LcStore&s){
 if(u.serviceBusy){u.message="Wait for this to finish, or stop it in Downloads";return;}
 if(u.listKind=="usb-browse"&&!u.usbPath.empty()){
  auto last=u.usbPath.find_last_of('/');
  ali_usb_list(u,s,last>4?u.usbPath.substr(0,last):"");return;
 }
 u.usbPending.clear();u.query=u.usbReturnQuery;
 if(s.count){u.tab=8;u.listKind="content";u.contentCategory=u.usbCategory<7?u.usbCategory:0;u.detailTab=0;lc_search(u,s);}
 else lc_navigate(u,s,0);
}
void ali_usb_confirm(LcUi&u,const LcStore&s){
 if(u.serviceBusy)return;
 if(u.usbMode==1){
  if(u.usbPath.empty()){u.message="Open your USB stick first";return;}
  u.listKind="usb-result";ali_request(u,"usb.export",s,"\"usbPath\":"+quote(u.usbPath)+",\"contentId\":"+quote(u.usbExportItem));
 }else{
  if(u.usbPending.empty()){u.message="Pick a file or world first";return;}
  u.listKind="usb-result";
  std::string fields="\"sourcePath\":"+quote(u.usbPending)+",\"usbCategory\":"+std::to_string(u.usbCategory);
  if(u.usbCategory==4&&s.count)fields+=",\"confirmWorldVersion\":"+quote(s.items[u.selected].minecraft);
  if(u.usbCategory==8){
   if(ali_games_full(u,s)){u.modal=0;u.listKind="usb-browse";return;}
   char name[48];snprintf(name,sizeof(name),"i-usb-%llx",(unsigned long long)time(nullptr));
   std::string packName=u.usbPending.substr(u.usbPending.find_last_of('/')+1);const size_t ext=packName.rfind(packName.size()>15&&packName.rfind(".ocinstance.zip")==packName.size()-15?".ocinstance.zip":".");if(ext!=std::string::npos&&ext)packName.erase(ext);
   // Unique new instance identity; never apply a pack to the selected world.
   u.requestAction="usb.import";u.request="{\"schema\":1,\"action\":\"usb.import\",\"category\":8,\"instanceId\":"+quote(name)+","+fields+",\"name\":"+quote(ali_game_name(packName))+"}";u.message="Installing the modpack as a new game";
  }else ali_request(u,"usb.import",s,fields);
 }
 u.modal=0;
}


static const char* fm_pane(int n){return n?"instance":"usb";}
static std::string fm_array(const std::vector<std::string>&paths){std::string out="[";for(auto&p:paths){if(out.size()>1)out+=',';out+=quote(p);}return out+"]";}
static bool fm_selectable(const LcUi::Row&r){return r.title!=".. Parent folder"&&r.status.find("root")==std::string::npos;}
// The ticked files. With none ticked: the file the focus is on, but never from the buttons above the list, because
// the D-pad walks over every row to get there and the first one would be taken.
static std::vector<std::string> fm_selected(const LcUi&u){
 std::vector<std::string>paths;const auto&rows=u.fmRows[u.fmPane];for(const auto&r:rows)if(r.selected&&fm_selectable(r))paths.push_back(r.path);
 const bool button=u.focusId>=ALI_FM_OPEN&&u.focusId<=ALI_FM_OVERWRITE&&u.focusId!=ALI_FM_ROW;const int at=u.fmIndex[u.fmPane];
 if(paths.empty()&&!button&&at>=0&&at<(int)rows.size()&&fm_selectable(rows[at]))paths.push_back(rows[at].path);return paths;
}
static const char*const fm_tick="Tick it first: go to the file and press Square.";
static void fm_request(LcUi&u,const LcStore&s,const std::string&action,const std::string&fields){u.tab=11;u.listKind="fm-browser";ali_request(u,action,s,fields);}
void ali_fm_refresh(LcUi&u,const LcStore&s){if(u.serviceBusy)return;u.tab=11;u.listKind="fm-browser";ali_request(u,"fm.list",s,"\"usbPath\":"+quote(u.fmPath[0])+",\"instancePath\":"+quote(u.fmPath[1]) );}
void ali_fm_open(LcUi&u,const LcStore&s){if(u.serviceBusy){u.message="Wait for the current job to finish first";return;}if(!s.count){u.message="Pick a game first";return;}u.profile=true;u.query.clear();u.fmPath[0].clear();u.fmPath[1].clear();u.fmIndex[0]=u.fmIndex[1]=0;u.fmRoot[1].clear();u.fmRows[0].clear();u.fmRows[1].clear();u.fmPane=0;ali_fm_refresh(u,s);}
void ali_fm_accept_rows(LcUi&u){std::vector<LcUi::Row>next[2];for(auto&r:u.rows){int pane=r.status.rfind("FM USB",0)==0?0:r.status.rfind("FM instance",0)==0?1:-1;if(pane>=0)next[pane].push_back(r);}for(int n=0;n<2;n++){for(auto&r:next[n])for(auto&old:u.fmRows[n])if(old.path==r.path)r.selected=old.selected;u.fmRows[n]=std::move(next[n]);u.fmIndex[n]=std::min(u.fmIndex[n],std::max(0,(int)u.fmRows[n].size()-1));}u.rows.clear();}
void ali_fm_back(LcUi&u,const LcStore&s){if(u.serviceBusy){u.message="Wait for this to finish, or stop it in Downloads";return;}auto&path=u.fmPath[u.fmPane];if(path.empty()||(u.fmPane&&path==u.fmRoot[1])){if(u.fmPane){u.tab=8;u.listKind="content";lc_search(u,s);}return;}auto end=path.find_last_of('/');std::string next=end==std::string::npos?"":path.substr(0,end);if(!u.fmPane&&(next=="/mnt"||next=="/"||next.empty()))next="";if(u.fmPane&&next.size()<u.fmRoot[1].size())next=u.fmRoot[1];path=next;u.fmIndex[u.fmPane]=0;ali_fm_refresh(u,s);}
void ali_fm_confirm(LcUi&u,const LcStore&s){if(u.serviceBusy)return;std::string pane="\"pane\":"+quote(fm_pane(u.fmPane));if(u.fmPendingAction=="paste"){
 if(u.fmClipboard.empty()){u.modal=0;u.message="Copy files first";return;}
 fm_request(u,s,"fm.copy","\"sourcePane\":"+quote(u.fmClipboardPane)+",\"sourcePaths\":"+fm_array(u.fmClipboard)+",\"destinationPane\":"+quote(fm_pane(u.fmPane))+",\"destinationPath\":"+quote(u.fmPath[u.fmPane])+",\"overwrite\":"+(u.fmOverwrite?"true":"false"));
 }else if(u.fmPendingAction=="delete")fm_request(u,s,"fm.remove",pane+",\"paths\":"+fm_array(u.fmPicked));
 else if(u.fmPendingAction=="restore"){if(!u.usbPending.empty())fm_request(u,s,"fm.restore",pane+",\"trashPath\":"+quote(u.usbPending));}
 u.modal=0;
}
void ali_fm_name(LcUi&u,const LcStore&s){if(u.edit.empty()){u.message="Type a name first";return;}if(u.serviceBusy)return;std::string fields="\"pane\":"+quote(fm_pane(u.fmPane))+",\"name\":"+quote(u.edit);if(u.fmPendingAction=="mkdir")fm_request(u,s,"fm.mkdir",fields+",\"parentPath\":"+quote(u.fmPath[u.fmPane]));else{auto&paths=u.fmPicked;if(paths.size()!=1){u.message="Pick one item to rename";return;}fm_request(u,s,"fm.rename",fields+",\"path\":"+quote(paths[0]));}u.modal=0;}
int ali_action(int id,int value,LcUi&u,LcStore&s,LcInstance*){
 if(u.serviceBusy&&id>=ALI_FM_OPEN&&id<=ALI_FM_OVERWRITE){u.message="Wait for this to finish, or stop it in Downloads";return 0;}
 switch(id){
 case ALI_RUNTIME_CATALOG:if(u.serviceBusy){u.message="Wait for the current job to finish first";return 0;}u.tab=10;u.listKind="runtime-catalog";u.rows.clear();ali_request(u,"runtime.catalog",s);return 0;
 case ALI_LOG_EXPORT:u.modal=13;return 0;
 case ALI_FM_OPEN:ali_fm_open(u,s);return 0;
 case ALI_FM_PANE:u.fmPane=value?1:0;return 0;
 case ALI_FM_ROW:{u.fmPane=value/2048;int index=value%2048;if(u.fmPane<0||u.fmPane>1||index>=(int)u.fmRows[u.fmPane].size())return 0;u.fmIndex[u.fmPane]=index;auto&r=u.fmRows[u.fmPane][index];if(r.status.find("directory")!=std::string::npos||r.status.find("root")!=std::string::npos){u.fmPath[u.fmPane]=r.path;u.fmIndex[u.fmPane]=0;ali_fm_refresh(u,s);}else r.selected=!r.selected;return 0;}
 case ALI_FM_CHECK:{int pane=value/2048,index=value%2048;if(pane>=0&&pane<2&&index<(int)u.fmRows[pane].size()){u.fmPane=pane;u.fmIndex[pane]=index;if(fm_selectable(u.fmRows[pane][index]))u.fmRows[pane][index].selected=!u.fmRows[pane][index].selected;else u.message="Open this folder to pick files in it";}return 0;}
 case ALI_FM_UP:ali_fm_back(u,s);return 0;
 case ALI_FM_COPY:{auto picked=fm_selected(u);if(picked.empty()){u.message=fm_tick;return 0;}u.fmClipboard=picked;u.fmClipboardPane=fm_pane(u.fmPane);u.message=std::to_string(u.fmClipboard.size())+" picked. Now go to the other side and choose Paste here.";return 0;}
 case ALI_FM_PASTE:if(u.fmClipboard.empty()){u.message="Tick some files and choose Copy first";return 0;}if(u.fmPath[u.fmPane].empty()){u.message="Open your USB stick or a folder first";return 0;}u.fmPendingAction="paste";u.fmOverwrite=false;u.modal=12;return 0;
 case ALI_FM_RENAME:u.fmPicked=fm_selected(u);if(u.fmPicked.size()!=1){u.message=u.fmPicked.empty()?fm_tick:"Tick only one file or folder to rename";return 0;}u.fmPendingAction="rename";for(const auto&r:u.fmRows[u.fmPane])if(r.path==u.fmPicked[0])u.edit=r.title;u.modal=11;return 0;
 case ALI_FM_MKDIR:if(u.fmPath[u.fmPane].empty()){u.message="Open a folder first";return 0;}u.fmPendingAction="mkdir";u.edit="New Folder";u.modal=11;return 0;
 case ALI_FM_DELETE:u.fmPicked=fm_selected(u);if(u.fmPicked.empty()){u.message=fm_tick;return 0;}u.fmPendingAction="delete";u.modal=12;return 0;
 case ALI_FM_RESTORE:if(!u.fmPane&&u.fmPath[0].empty())u.fmPane=1; // no USB stick open: the deleted files of this game
  u.tab=10;u.rows.clear();u.listKind="fm-trash";ali_request(u,"fm.trash",s,"\"pane\":"+quote(fm_pane(u.fmPane))+",\"path\":"+quote(u.fmPath[u.fmPane]));return 0;
 case ALI_FM_OVERWRITE:u.fmOverwrite=!u.fmOverwrite;return 0;
 case ALI_FM_RESCAN:u.fmPath[0].clear();u.fmPane=0;ali_fm_refresh(u,s);return 0;
 case ALI_FM_DIAGNOSTICS:fm_request(u,s,"usb.diagnostics","");return 0;

 case ALI_MEMORY_APPLY:if(!s.count||(value!=1536&&value!=2048)){u.message="Pick Normal or More";return 0;}{auto i=s.items[u.selected];int e=lc_memory(&s,&i,value);u.message=e?"That could not be saved":"Memory saved";u.modal=0;}return 0;
 case ALI_TOP_NAV:u.profile=false;lc_navigate(u,s,value);return 0;
 case ALI_INSTANCE_SETTINGS:lc_profile_action(u,s,3);return 0;
 case ALI_SORT:if(u.tab==8){u.contentSort=!u.contentSort;ali_request(u,"content.list",s);}else u.librarySort=(u.librarySort+1)%3;return 0;
 case ALI_FILTER:if(u.tab==8){u.contentFilter=(u.contentFilter+1)%3;ali_request(u,"content.list",s);}else u.libraryFilter=(u.libraryFilter+1)%3;return 0;
 case ALI_DISPLAY:u.outputWidth=u.outputWidth==1920?1280:1920;u.message="Only the launcher changes. Games keep their own picture settings.";return 0;
 case ALI_VIEW:u.listView=!u.listView;return 0;
 case ALI_GROUP:u.edit=s.count?s.items[u.selected].group:"";u.modal=8;return 0;
 case ALI_GROUP_FILTER:{std::vector<std::string>groups={""};for(int n=0;n<s.count;n++){std::string g=s.items[n].group;if(!g.empty()&&std::find(groups.begin(),groups.end(),g)==groups.end())groups.push_back(g);}auto at=std::find(groups.begin(),groups.end(),u.groupFilter);u.groupFilter=groups[(at==groups.end()?0:(at-groups.begin()+1)%groups.size())];return 0;}
 case ALI_IMPORT:ali_fm_open(u,s);return 0;
 case ALI_USB_PACK:ali_usb_open(u,s,8);return 0;
 case ALI_USB_ICON:ali_usb_open(u,s,7);return 0;
 case ALI_USB_IMPORT:ali_usb_open(u,s,u.contentCategory);return 0;
 case ALI_USB_EXPORT:u.row=value;if(u.row<0||u.row>=(int)u.rows.size()){u.message="Pick an item from the list first";return 0;}if(u.contentCategory>=5){u.message="This cannot be copied to USB here";return 0;}{const auto&r=u.rows[u.row];std::string item=r.id;if(u.contentCategory==0){if(r.filename.empty()){u.message="This mod cannot be copied here. Use Files and USB.";return 0;}item="mods/"+r.filename+(r.enabled?"":".disabled");}ali_usb_open(u,s,u.contentCategory,1,item);}return 0;
 case ALI_USB_UP:ali_usb_back(u,s);return 0;
 case ALI_USB_DRIVES:ali_usb_list(u,s,"");return 0;
 case ALI_USB_CANCEL:if(u.serviceBusy){u.message="Wait for this to finish, or stop it in Downloads";return 0;}u.usbPath.clear();ali_usb_back(u,s);return 0;
 case ALI_USB_SELECT:if(u.usbMode==1){if(u.usbPath.empty()){u.message="Open your USB stick first";return 0;}u.modal=9;return 0;}if(u.row>=0&&u.row<(int)u.rows.size()){auto&r=u.rows[u.row];if(r.status=="USB directory"){u.message="Press X to open this folder first";return 0;}u.usbPending=r.path;u.modal=9;}return 0;
 case ALI_UNTESTED:u.showUntested=!u.showUntested;u.createKind=u.showUntested?9:8;u.focusAuto=true;u.focusId=0;return 0;
 case ALI_EVERY:if(u.serviceBusy){u.message="Wait for the current job to finish first";return 0;}lc_navigate(u,s,6);return 0;
 case ALI_VERSION_FILTER:if(value<0||value>3)return 0;if(u.serviceBusy){u.message="Wait a moment, something is still loading";return 0;}u.versionFilter=value;u.query.clear();u.rows.clear();u.listRow.clear();lc_search(u,s);return 0;
 case ALI_VERSION_SEARCH:u.edit=u.query;u.key=0;u.modal=5;return 0;
 case ALI_AUTO_MODS:if(s.count)ali_request(u,"mods.auto.mode",s,std::string("\"mode\":")+(ali_auto_mods(s.items[u.selected])?"\"keep\"":"\"auto\""));return 0;
 case ALI_FIX:if(!s.count)return 0;ali_request(u,"game.install",s,"\"version\":"+quote(s.items[u.selected].minecraft));if(!u.serviceBusy)u.message="Checking the game files. Your worlds are not touched.";return 0;
 case ALI_ACCOUNT_MORE:u.accountMore=!u.accountMore;return 0;
 case ALI_OPTIONS:if(value>=0&&value<s.count){u.selected=value;u.profile=true;u.tab=0;u.profileAction=0;}return 0;
 case ALI_DETAIL:if(u.serviceBusy){u.message="Wait a moment, this is still loading";return 0;}u.row=0;u.detailTab=value;u.contentCategory=value==0?0:value==1?5:6;u.tab=8;u.listKind="content";u.query.clear();u.rows.clear();ali_request(u,"content.list",s);return 0;
 case ALI_CATEGORY:if(u.serviceBusy){u.message="Wait a moment, something is still loading";return 0;}u.profile=true;u.row=0;u.worldTarget.clear();u.contentCategory=value;u.detailTab=0;u.tab=8;u.listKind="content";u.query.clear();u.rows.clear();ali_request(u,"content.list",s);return 0;
 case ALI_COVER:if(u.serviceBusy){u.message="Wait for the current job to finish first";return 0;}u.profile=true;u.tab=10;u.listKind="covers";u.rows.clear();u.row=0;ali_request(u,"appearance.list",s);return 0;
 case ALI_CHECK_UPDATES:if(u.contentCategory!=0){u.message="Only mods have updates";return 0;}ali_request(u,"content.updates",s);return 0;
 case ALI_UPDATE_ALL:{if(u.contentCategory!=0)return 0;std::string selected="[";for(const auto&r:u.rows)if(r.selected){if(selected.size()>1)selected+=',';selected+=quote(r.id);}selected+=']';ali_request(u,"content.updateAll",s,"\"selected\":"+selected);return 0;}
 case ALI_CHECK_ROW:if(value>=0&&value<(int)u.rows.size())u.rows[value].selected=!u.rows[value].selected;return 0;
 case ALI_BACKUPS:if(u.serviceBusy){u.message="Wait for the current job to finish first";return 0;}lc_navigate(u,s,9);return 0;
 case ALI_BACKUP:ali_request(u,"instance.backup",s);return 0;
 case ALI_RESTORE:if(u.serviceBusy){u.message="Wait for the current job to finish first";return 0;}u.tab=10;u.row=0;u.rows.clear();u.listKind=value==1?"instance-trash":"content-trash";ali_request(u,value==1?"instance.trashList":"content.trashList",s);return 0;
 default:return -1;
 }
}

void ali_group_save(LcUi&u,const LcStore&s){ali_request(u,"appearance.set",s,"\"group\":"+quote(u.edit));}

void ali_page(LcUi&u,const LcStore&s,int direction){
 if(u.tab==0&&!u.profile){auto items=ali_library(u,s);auto at=std::find(items.begin(),items.end(),u.selected);int n=at==items.end()?0:int(at-items.begin());if(!items.empty())u.selected=items[std::max(0,std::min(int(items.size()-1),n+direction*6))];return;}
 int count=5;int next=u.row/count*count+direction*count;
 if(u.listKind=="search"&&(next<0||next>=int(u.rows.size()))){lc_page(u,s,direction);return;}
 u.row=std::max(0,std::min(std::max(0,int(u.rows.size()-1)),next));
}
