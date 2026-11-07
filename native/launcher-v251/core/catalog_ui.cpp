// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.51: two-pane native USB and instance file management; upstream notices remain intact.
#include "ui.h"
#include <algorithm>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <string.h>
static std::string q(const std::string&s){std::string r="\"";for(unsigned char c:s){if(c=='"'||c=='\\'){r+='\\';r+=c;}else if(c>=32&&c!=127)r+=c;}return r+'"';}
static std::string selected(const LcUi&u,const LcStore&s){return s.count?q(s.items[u.selected].id):"\"\"";}
void lc_page(LcUi&u,const LcStore&s,int direction){if(u.serviceBusy||u.listKind!="search"||(u.tab!=2&&u.tab!=3))return;if(direction>0&&u.offset+20>=u.totalResults)return;u.offset=std::max(0,u.offset+(direction>0?20:-20));lc_search(u,s);}
static void request(LcUi&u,const std::string&action,const std::string&fields=""){if(u.serviceBusy){u.message="A download or catalog request is still running";return;}u.requestAction=action;u.request="{\"schema\":1,\"action\":"+q(action)+(fields.empty()?"":","+fields)+"}";u.message="Working...";}
void lc_search(LcUi&u,const LcStore&s){if(u.serviceBusy){u.message="Wait for the current operation or cancel it in Downloads";return;}u.row=0;
 if(u.listKind=="fm-browser"){ali_fm_refresh(u,s);return;}
 if(u.listKind=="usb-browse"){ali_usb_list(u,s,u.usbPath);return;}
 if(u.tab==0&&!u.profile){u.libraryQuery=u.query;return;}
 if(u.tab==6){u.listKind="catalog";const char*types[]={"","release","snapshot","old_alpha","old_beta"};request(u,"catalog","\"query\":"+q(u.query)+",\"type\":"+q(types[u.versionFilter])+",\"sort\":"+q(u.sort?"oldest":"newest"));}
 else if((u.tab==2||u.tab==3)&&s.count&&!strcmp(s.items[u.selected].minecraft,"1.8.9")){u.rows.clear();u.listKind="legacy-content";u.serviceTitle="Minecraft 1.8.9 legacy content";u.message="Use only explicit compatible Forge mod imports. OptiFine is optional and not bundled; online installation remains unavailable.";}
 else if(u.tab==2||u.tab==3){const char*cats[]={"","optimization","adventure","worldgen","utility"};u.listKind="search";request(u,"modrinth.search","\"query\":"+q(u.query)+",\"type\":"+q(u.tab==2?"mod":"modpack")+",\"category\":"+q(cats[u.category])+",\"version\":"+q(s.count?s.items[u.selected].minecraft:"1.20.1")+",\"offset\":"+std::to_string(u.offset));}
 else if(u.tab==8){u.listKind="content";ali_request(u,"content.list",s);}
 else if(u.tab==9){u.listKind="imports";request(u,"imports.list");}
}
void lc_row_action(LcUi&u,LcStore&s,int command){
 if(u.serviceBusy)return;
 if(u.row<0||u.row>=(int)u.rows.size())return;auto r=u.rows[u.row];
 if(u.listKind=="fm-trash"){u.usbPending=r.path;u.fmPendingAction="restore";u.modal=12;return;}
 if(u.listKind=="runtime-catalog"){if(r.id=="c2-test"){u.modal=14;return;}if(r.id.rfind("install:",0)==0)ali_request(u,"runtime.install",s,"\"runtimeId\":"+q(r.id.substr(8)));else ali_request(u,"runtime.inspect",s,"\"runtimeId\":"+q(r.id));return;}
 if(u.listKind=="sanitized-preview"){if(r.status=="Export sanitized report"&&r.id.rfind("export-",0)==0){u.projectId=r.id.substr(7);u.usbPending=r.path;u.modal=13;}return;}
 if(u.listKind=="usb-browse"){
  if(u.usbMode==1){if(r.status=="USB directory"||r.status=="USB world")ali_usb_list(u,s,r.path);else u.message="Choose a USB folder, then Export here";return;}
  if(command==1&&(r.status=="USB directory"||r.status=="USB world")){ali_usb_list(u,s,r.path);return;}
  if(r.status=="USB directory"){u.message="Open a folder to choose compatible content";return;}
  u.usbPending=r.path;u.modal=9;return;
 }
 if(u.listKind=="usb-world-target"){u.worldTarget=r.id;ali_usb_list(u,s,"");return;}
 if(u.listKind=="usb-result"){u.usbPath.clear();ali_usb_back(u,s);return;}
 if(u.listKind=="covers"){u.tab=8;u.listKind="content";ali_request(u,"appearance.set",s,"\"cover\":"+q(r.id));return;}
 if(u.listKind=="content-import"){if(r.status=="Choose world"){u.worldTarget=r.id;ali_request(u,"content.importList",s);return;}u.tab=8;u.listKind="content";ali_request(u,"content.import",s,"\"contentId\":"+q(r.id));return;}
 if(u.listKind=="content-trash"||u.listKind=="instance-trash"){ali_request(u,u.listKind=="content-trash"?"content.restore":"instance.restore",s,"\"contentId\":"+q(r.id));return;}
 if(u.listKind=="content"){
  if(u.contentCategory==4&&command==1){u.message=r.path+" / world preserved; select Play to open Minecraft";return;}
  if(u.contentCategory>=5){u.tab=10;u.listKind=u.contentCategory==5?"sanitized-preview":"preview";ali_request(u,u.contentCategory==5?"logs.sanitizedPreview":"content.preview",s,"\"contentId\":"+q(r.id));return;}
  if(command==3){if(!r.update){u.message="Check updates first; no verified repository update is available";return;}request(u,"mods.update","\"instanceId\":"+selected(u,s)+",\"projectId\":"+q(r.id));return;}
  ali_request(u,command==2?"content.remove":"content.toggle",s,"\"contentId\":"+q(r.id));return;
 }
 if(u.listKind=="catalog"){
  if(!s.count){u.message="Create or select an instance first";return;}
  auto i=s.items[u.selected];
  if(!strcmp(i.id,"i-bench204-fo")&&r.id!="1.20.1"){u.message="Keep the proven standard profile intact. Create a separate legacy profile.";return;}
  if(std::string(i.minecraft)!=r.id&&i.mods){u.message="This profile has mods. Create an isolated profile for another game version.";return;}
  const char*loader=i.loader;const char*loaderVersion=!strcmp(loader,"forge")?i.forgeLoader:i.fabricLoader;
  if(r.id=="1.8.9"&&!strcmp(loader,"fabric")){u.message="Fabric does not target 1.8.9. Create its separate Vanilla or Forge profile.";return;}
  int c=lc_version(&s,&i,r.id.c_str(),loader,loaderVersion);
  u.message=c?s.error:"Version saved. Experimental native compatibility is checked by Play.";return;
 }
 if(u.listKind=="search"){
  if(command==3){
   if(u.tab==3){char id[48];snprintf(id,sizeof(id),"i-pack-%llx",(unsigned long long)time(NULL));request(u,"pack.installRecommended","\"projectId\":"+q(r.id)+",\"instanceId\":"+q(id)+",\"name\":"+q(r.title.substr(0,48)));}
   else {if(!s.count){u.message="Select a Fabric instance first";return;}request(u,"mods.installRecommended","\"instanceId\":"+selected(u,s)+",\"projectId\":"+q(r.id));}
  }else {u.projectId=r.id;u.listKind="details";request(u,"modrinth.details","\"projectId\":"+q(r.id));}
  return;
 }
 if(u.listKind=="details"){u.listKind="versions";request(u,"modrinth.versions","\"projectId\":"+q(u.projectId)+",\"version\":"+q(s.count?s.items[u.selected].minecraft:"1.20.1"));return;}
 if(u.listKind=="versions"){
  if(u.tab==3){char id[48];snprintf(id,sizeof(id),"i-pack-%llx",(unsigned long long)time(NULL));request(u,"pack.install","\"versionId\":"+q(r.id)+",\"instanceId\":"+q(id)+",\"name\":"+q("Modpack "+r.title.substr(0,30)));}
  else request(u,"mods.install","\"instanceId\":"+selected(u,s)+",\"versionId\":"+q(r.id));return;
 }
 if(u.listKind=="installed"){
  std::string fields="\"instanceId\":"+selected(u,s)+",\"projectId\":"+q(r.id);
  if(command==2)request(u,"mods.uninstall",fields);
  else if(command==3)request(u,"mods.update",fields);
  else request(u,"mods.toggle",fields+",\"enabled\":"+(r.enabled?"false":"true"));return;
 }
 if(u.listKind=="imports"){char id[48];snprintf(id,sizeof(id),"i-pack-%llx",(unsigned long long)time(NULL));request(u,r.id.size()>15&&r.id.substr(r.id.size()-15)==".ocinstance.zip"?"instance.import":"pack.import","\"archivePath\":"+q(r.actionId)+",\"instanceId\":"+q(id)+",\"name\":\"Imported Modpack\"");}
}
