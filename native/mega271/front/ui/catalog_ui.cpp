// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.71: plain-language launcher with a single focus; upstream notices remain intact.
#include "ui.h"
#include <algorithm>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <string.h>
#include <ctype.h>
std::string ali_game_name(const std::string&title){
 std::string r;for(unsigned char c:title){const bool ok=isalnum(c)||((c=='.'||c=='_'||c=='-')&&!r.empty());if(c>=128)continue;if(ok)r+=(char)c;else if(!r.empty()&&r.back()!=' ')r+=' ';if(r.size()==48)break;}
 while(!r.empty()&&r.back()==' ')r.pop_back();return r.empty()?"Modpack":r;
}
bool ali_games_full(LcUi&u,const LcStore&s){if(s.count<LC_INSTANCE_LIMIT)return false;u.message="You have 32 games, which is the most. Delete one first.";return true;}
static std::string q(const std::string&s){std::string r="\"";for(unsigned char c:s){if(c=='"'||c=='\\'){r+='\\';r+=c;}else if(c>=32&&c!=127)r+=c;}return r+'"';}
static std::string selected(const LcUi&u,const LcStore&s){return s.count?q(s.items[u.selected].id):"\"\"";}
void lc_page(LcUi&u,const LcStore&s,int direction){if(u.serviceBusy||u.listKind!="search"||(u.tab!=2&&u.tab!=3))return;if(direction>0&&u.offset+20>=u.totalResults)return;u.offset=std::max(0,u.offset+(direction>0?20:-20));lc_search(u,s);}
static void request(LcUi&u,const std::string&action,const std::string&fields=""){if(u.serviceBusy){u.message="Something is still running. Wait for it, or stop it in Downloads.";return;}u.requestAction=action;u.request="{\"schema\":1,\"action\":"+q(action)+(fields.empty()?"":","+fields)+"}";u.message="Working...";}
void lc_search(LcUi&u,const LcStore&s){if(u.serviceBusy){u.message="Wait for the current job to finish, or stop it in Downloads";return;}u.row=0;
 if(u.listKind=="fm-browser"){ali_fm_refresh(u,s);return;}
 if(u.listKind=="usb-browse"){ali_usb_list(u,s,u.usbPath);return;}
 if(u.tab==0&&!u.profile){u.libraryQuery=u.query;return;}
 // The saved list comes first, so the page is never empty. Then new versions are looked for in the background.
 if(u.tab==6){u.listKind="catalog";u.requestAction="catalog";u.request=ali_versions_request(u,false);u.message.clear();}
 // The service installs online mods into 1.20.1 Fabric only, so never offer results that cannot be installed.
 else if(u.tab==2&&!(s.count&&ali_can_download_mods(s.items[u.selected]))){u.rows.clear();u.listKind="search";u.totalResults=0;}
 else if(u.tab==2||u.tab==3){const char*cats[]={"","optimization","adventure","worldgen","utility"};u.listKind="search";request(u,"modrinth.search","\"query\":"+q(u.query)+",\"type\":"+q(u.tab==2?"mod":"modpack")+",\"category\":"+q(cats[u.category])+",\"version\":"+q("1.20.1")+",\"offset\":"+std::to_string(u.offset));}
 else if(u.tab==8){u.listKind="content";ali_request(u,"content.list",s);}
 else if(u.tab==9){u.listKind="imports";request(u,"imports.list");}
}
void lc_row_action(LcUi&u,LcStore&s,int command){
  if(u.serviceBusy){if(u.listKind=="catalog")u.message="Wait for the current job to finish, or stop it in Downloads";return;}
 if(u.row<0||u.row>=(int)u.rows.size())return;auto r=u.rows[u.row];
 if(u.listKind=="fm-trash"){u.usbPending=r.path;u.fmPendingAction="restore";u.modal=12;return;}
 if(u.listKind=="runtime-catalog"){if(r.id=="c2-test"){u.modal=14;return;}if(r.id.rfind("install:",0)==0)ali_request(u,"runtime.install",s,"\"runtimeId\":"+q(r.id.substr(8)));else ali_request(u,"runtime.inspect",s,"\"runtimeId\":"+q(r.id));return;}
 if(u.listKind=="sanitized-preview"){if(r.status=="Export sanitized report"&&r.id.rfind("export-",0)==0){u.projectId=r.id.substr(7);u.usbPending=r.path;u.modal=13;}return;}
 if(u.listKind=="usb-browse"){
  if(u.usbMode==1){if(r.status=="USB directory"||r.status=="USB world")ali_usb_list(u,s,r.path);else u.message="Open a folder, then choose Save it here";return;}
  if(command==1&&(r.status=="USB directory"||r.status=="USB world")){ali_usb_list(u,s,r.path);return;}
  if(r.status=="USB directory"){u.message="Press X to open this folder first";return;}
  u.usbPending=r.path;u.modal=9;return;
 }
 if(u.listKind=="usb-world-target"){u.worldTarget=r.id;ali_usb_list(u,s,"");return;}
 if(u.listKind=="usb-result"){u.usbPath.clear();ali_usb_back(u,s);return;}
 if(u.listKind=="covers"){u.tab=8;u.listKind="content";ali_request(u,"appearance.set",s,"\"cover\":"+q(r.id));return;}
 if(u.listKind=="content-import"){if(r.status=="Choose world"){u.worldTarget=r.id;ali_request(u,"content.importList",s);return;}u.tab=8;u.listKind="content";ali_request(u,"content.import",s,"\"contentId\":"+q(r.id));return;}
 if(u.listKind=="instance-trash"&&ali_games_full(u,s))return;
 if(u.listKind=="content-trash"||u.listKind=="instance-trash"){ali_request(u,u.listKind=="content-trash"?"content.restore":"instance.restore",s,"\"contentId\":"+q(r.id));return;}
 if(u.listKind=="content"){
  if(u.contentCategory==4&&command==2){u.usbPending=r.id;u.modal=15;return;} // ask first
  if(u.contentCategory==4&&command==1){u.message="To play this world, go back and choose PLAY";return;}
  if(u.contentCategory>=5){u.tab=10;u.listKind=u.contentCategory==5?"sanitized-preview":"preview";ali_request(u,u.contentCategory==5?"logs.sanitizedPreview":"content.preview",s,"\"contentId\":"+q(r.id));return;}
  if(command==3){if(!r.update){u.message="No update found. Choose Find updates first.";return;}request(u,"mods.update","\"instanceId\":"+selected(u,s)+",\"projectId\":"+q(r.id));return;}
  ali_request(u,command==2?"content.remove":"content.toggle",s,"\"contentId\":"+q(r.id));return;
 }
 if(u.listKind=="catalog"){ // a version is always a new game; no game ever changes its version
  if(r.status=="ready"||r.status=="try")ali_make_version(u,s,r.id);
  else if(r.status=="check"){u.listRow=r.id;request(u,"game.check","\"version\":"+q(r.id));u.message="Checking if Minecraft "+r.id+" can start on the PS4...";}
  else{u.infoTitle="Minecraft "+r.id;u.infoText=r.description.empty()?"This version does not work on the PS4 yet.":ali_plain(r.description);u.modal=16;}
  return;
 }
 if(u.listKind=="search"){
  if(command==3){
   if(u.tab==3){if(ali_games_full(u,s))return;char id[48];snprintf(id,sizeof(id),"i-pack-%llx",(unsigned long long)time(NULL));request(u,"pack.installRecommended","\"projectId\":"+q(r.id)+",\"instanceId\":"+q(id)+",\"name\":"+q(ali_game_name(r.title)));}
   else {if(!s.count){u.message="Pick a Minecraft 1.20.1 game first";return;}request(u,"mods.installRecommended","\"instanceId\":"+selected(u,s)+",\"projectId\":"+q(r.id));}
  }else {u.projectId=r.id;u.projectTitle=r.title;u.listKind="details";request(u,"modrinth.details","\"projectId\":"+q(r.id));}
  return;
 }
 if(u.listKind=="details"){u.listKind="versions";request(u,"modrinth.versions","\"projectId\":"+q(u.projectId)+",\"version\":"+q(u.tab==2&&s.count?s.items[u.selected].minecraft:"1.20.1"));return;}
 if(u.listKind=="versions"){
  if(u.tab==3){if(ali_games_full(u,s))return;char id[48];snprintf(id,sizeof(id),"i-pack-%llx",(unsigned long long)time(NULL));request(u,"pack.install","\"versionId\":"+q(r.id)+",\"instanceId\":"+q(id)+",\"name\":"+q(ali_game_name(u.projectTitle.empty()?r.title:u.projectTitle)));}
  else request(u,"mods.install","\"instanceId\":"+selected(u,s)+",\"versionId\":"+q(r.id));return;
 }
 if(u.listKind=="installed"){
  std::string fields="\"instanceId\":"+selected(u,s)+",\"projectId\":"+q(r.id);
  if(command==2)request(u,"mods.uninstall",fields);
  else if(command==3)request(u,"mods.update",fields);
  else request(u,"mods.toggle",fields+",\"enabled\":"+(r.enabled?"false":"true"));return;
 }
 if(u.listKind=="imports"){if(ali_games_full(u,s))return;char id[48];snprintf(id,sizeof(id),"i-pack-%llx",(unsigned long long)time(NULL));request(u,r.id.size()>15&&r.id.substr(r.id.size()-15)==".ocinstance.zip"?"instance.import":"pack.import","\"archivePath\":"+q(r.actionId)+",\"instanceId\":"+q(id)+",\"name\":"+q(ali_game_name(r.title)));}
}

std::string ali_json(const std::string&s){return q(s);}
std::string ali_versions_request(const LcUi&u,bool online){
 const char*const types[]={"works","release","snapshot","old"}; // a search looks through all of them
 return "{\"schema\":1,\"action\":\"catalog\",\"query\":"+q(u.query)+",\"type\":"+q(u.query.empty()?types[std::max(0,std::min(3,u.versionFilter))]:"")+",\"sort\":\"newest\",\"offset\":0,\"limit\":2048,\"cacheOnly\":"+(online?"false":"true")+"}";
}
void ali_make_version(LcUi&u,const LcStore&s,const std::string&version){
 if(ali_games_full(u,s))return;u.createKind=version=="26.4"?8:version=="1.20.1"?1:version=="1.8.9"?7:version=="26.3"?9:10;
 u.createVersion=version;u.edit=ali_game_name("Minecraft "+version);u.key=0;u.modal=1;
}
static bool once(std::vector<std::string>&done,const std::string&what){if(std::find(done.begin(),done.end(),what)!=done.end())return false;done.push_back(what);return true;}
bool ali_quiet_next(const LcStore&s,int64_t now,AliQuiet&state,std::string&out){
 const std::string head="{\"schema\":1,\"action\":";
 auto mods=[&](const std::string&id){if(!once(state.done,"mods "+id))return false;out=head+"\"mods.auto\",\"instanceId\":"+q(id)+",\"quiet\":true}";return true;};
 auto check=[&](const std::string&v){if(!once(state.done,"check "+v))return false;out=head+"\"game.check\",\"version\":"+q(v)+"}";return true;};
 while(!state.wanted.empty()){const std::string id=state.wanted.back();state.wanted.pop_back();for(int n=0;n<s.count;n++)if(id==s.items[n].id&&mods(id))return true;}
 for(int n=0;n<s.count;n++)if(s.items[n].route==25&&!s.items[n].ready&&strcmp(s.items[n].minecraft,"26.4")&&check(s.items[n].minecraft))return true; // a new AliLauncher checks its versions again
 for(int n=0;n<s.count;n++){
  const auto&i=s.items[n];if(!ali_auto_mods(i)||!i.ready)continue;
  if(i.modsMode==LC_MODS_NONE&&!strcmp(i.minecraft,"26.4"))continue; // it takes the mods of the package at its first start
  const bool due=i.modsMode==LC_MODS_NONE||i.modsMissing[0]||i.modsCheck>now||now-i.modsCheck>=86400;if(due&&mods(i.id))return true;
 }
 if(once(state.done,"versions")){out=head+"\"catalog\",\"query\":\"\",\"type\":\"release\",\"sort\":\"newest\",\"offset\":0,\"limit\":1,\"cacheOnly\":false}";return true;}
 if(!state.newest.empty()){const std::string v=state.newest;state.newest.clear();if(check(v))return true;}
 return false;
}
