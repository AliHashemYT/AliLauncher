// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.71: plain-language launcher with a single focus; upstream notices remain intact.
#include "ui_layout.h"
#include <algorithm>
#include <string.h>

bool ali_new_java(const LcInstance&i){return i.route==25||i.route==263||(!i.route&&!strncmp(i.minecraft,"26.",3));}
static bool looked_after(const LcInstance&i){return (i.route==17||i.route==25)&&i.fabric&&!i.plainGame;}
bool ali_auto_mods(const LcInstance&i){return looked_after(i)&&i.modsMode!=LC_MODS_KEEP&&i.modsMode!=LC_MODS_OFF;}
std::string ali_mods_note(const LcInstance&i){
 if(!ali_auto_mods(i)||!i.modsMissing[0])return "";const bool sodium=strstr(i.modsMissing,"sodium"),pad=strstr(i.modsMissing,"controller");
 return std::string(sodium&&pad?"Sodium and a controller mod are":sodium?"Sodium is":"A controller mod is")+" not out for this version yet. The launcher adds "+(sodium&&pad?"them":"it")+" later by itself.";
}
bool ali_can_download_mods(const LcInstance&i){return !strcmp(i.minecraft,"1.20.1")&&!strcmp(i.loader,"fabric");}
std::string ali_kind(const LcInstance&i){
 const bool forge=!strcmp(i.loader,"forge"),fabric=!strcmp(i.loader,"fabric"),optimized=!strcmp(i.preset,"optimized");
 if(i.plainGame||((i.route==17||i.route==25)&&!i.fabric))return "Plain Minecraft";
 if(looked_after(i)){const bool sodium=strstr(i.modsMissing,"sodium"),pad=strstr(i.modsMissing,"controller");if((sodium&&pad)||(!i.mods&&strcmp(i.minecraft,"26.4")))return "Plain Minecraft";return sodium?"Controller mod":pad?"Smooth mods":"Smooth mods + controller";}
 if(!strcmp(i.minecraft,"1.8.9")){if(optimized)return forge?"OptiFine + controller":"OptiFine";return forge?"Forge, for old mods":"Plain Minecraft";}
 if(fabric){if(!strncmp(i.id,"i-pack-",7)||!strncmp(i.id,"i-usb-",6))return "Modpack";if(!i.mods)return "Fabric, no mods yet";return strcmp(i.preset,"modpack")?"Fabric with mods":"Smooth mods + controller";}
 return forge?"Forge":"Plain Minecraft";
}
int ali_menu_tab(const LcUi&u){return u.profile?0:u.tab==9||u.tab==10?5:u.tab==6?1:u.tab;}
bool ali_takes_mods(const LcInstance&i){return strcmp(i.loader,"vanilla")||looked_after(i);}
AliTemplate ali_template(int kind){switch(kind){
 case 8:return {"Minecraft 26.4","Minecraft 26.4","The best tested new version. Smooth mods + controller included."};
 case 1:return {"Minecraft 1.20.1","Minecraft 1.20.1","Best for mods and modpacks. Smooth mods + controller included."};
 case 7:return {"Minecraft 1.8.9","Minecraft 1.8.9","Classic PvP version. OptiFine + controller included."};
 case 9:return {"Minecraft 26.3","Minecraft 26.3 (plain)","No mods. Pick 26.4 if you want it smoother."};
 case 0:return {"Minecraft 1.20.1 Plain","Minecraft 1.20.1 (plain)","No mods at all."};
 case 2:return {"Minecraft 1.20.1 Fabric","Minecraft 1.20.1 Fabric","The same game as the normal 1.20.1."};
 case 3:return {"Minecraft 1.8.9 Plain","Minecraft 1.8.9 (plain)","No mods at all."};
 case 5:return {"Minecraft 1.8.9 OptiFine","Minecraft 1.8.9 OptiFine","OptiFine, but no controller mod."};
 case 4:return {"Minecraft 1.8.9 Forge","Minecraft 1.8.9 Forge","Empty Forge game. Not tested much."};
 case 6:return {"Minecraft 1.8.9 My Mods","Minecraft 1.8.9, your mods","Forge. Add your own mods from USB. Not tested much."};
 default:return {"New Game","New game",""};}}

std::vector<LcTarget> lc_targets(const LcUi&u,const LcStore&s){
 using namespace orbiscraft;std::vector<LcTarget> v;
 const unsigned Normal=Focusable|Clickable,PointerOnly=Clickable;
 auto add=[&](int id,int value,Rect r,const std::string&label="",const std::string&hint="",unsigned flags=Focusable|Clickable){v.push_back({r,id,value,flags,label,hint});};
 const LcInstance*game=s.count?&s.items[std::max(0,std::min(u.selected,s.count-1))]:nullptr;
 if(u.modal){
  if(u.modal==16){add(LC_ACCEPT,0,{321,470,420,65},"OK");return v;}
  if(u.modal==14){add(LC_ACCEPT,0,{321,470,420,65},"Run the test");add(LC_CANCEL,0,{755,470,420,65},"Cancel");return v;}
  if(u.modal==13){add(LC_ACCEPT,0,{321,470,420,65},"Save report");add(LC_CANCEL,0,{755,470,420,65},"Cancel");return v;}
  if(u.modal==12){add(LC_ACCEPT,0,{321,470,420,65},u.fmPendingAction=="delete"?"Delete":u.fmPendingAction=="restore"?"Bring it back":"Copy here");add(LC_CANCEL,0,{755,470,420,65},"Cancel");if(u.fmPendingAction=="paste")add(ALI_FM_OVERWRITE,0,{321,396,854,50},u.fmOverwrite?"Replace files with the same name: YES":"Replace files with the same name: NO");return v;}
  if(u.modal==10){add(ALI_MEMORY_APPLY,1536,{321,456,271,65},"Normal (1.5 GB)");add(ALI_MEMORY_APPLY,2048,{610,456,271,65},"More (2 GB)");add(LC_CANCEL,0,{899,456,276,65},"Cancel");return v;}
  if(u.modal==3||u.modal==7||u.modal==9||u.modal==15){add(u.modal==3||u.modal==15?LC_DELETE:LC_ACCEPT,0,{321,386,420,65},u.modal==3?"Delete game":u.modal==15?"Delete world":u.modal==9?(u.usbMode?"Copy to USB":"Copy to PS4"):"Quit");add(LC_CANCEL,0,{755,386,420,65},"Cancel");}
  else{add(LC_NAME,0,lc_name_rect(),"","",PointerOnly|TextField|Draggable);const char*keys="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_.";
   for(int k=0;k<40;k++)add(LC_KEY,k,{321.f+(k%10)*87,304.f+(k/10)*57,75,46},keys[k]==' '?"Space":std::string(1,keys[k]));
   add(LC_ACCEPT,0,{321,542,280,55},u.modal==1?"Create":u.modal==5?"Search":u.modal==2?"Make copy":"Save");add(LC_ERASE,0,{616,542,280,55},"Delete letter");add(LC_CANCEL,0,{911,542,280,55},"Cancel");}return v;
 }
 for(int n=0;n<LC_NAV_COUNT;n++)add(LC_NAV,LC_NAV_TABS[n],{12,104.f+n*58,196,50},LC_NAV_NAMES[n]);
 const bool home=u.tab==0&&!u.profile;
 if(!home)add(LC_BACK,0,{1136,32,120,42},"< Back","",PointerOnly);
 auto pager=[&](int at,int total,int per,bool before=false,bool after=false){if(total<=per&&!before&&!after)return;add(LC_PAGE,-1,{ALI_X,600,150,30},"< Previous","",PointerOnly|(at/per||before?0:Disabled));add(LC_PAGE,1,{1106,600,150,30},"Next >","",PointerOnly|((at/per+1)*per<total||after?0:Disabled));};

 if(u.listKind=="fm-browser"){
  struct B{int id;const char*label;}a[]={{ALI_FM_COPY,"Copy"},{ALI_FM_PASTE,"Paste here"},{ALI_FM_RENAME,"Rename"},{ALI_FM_MKDIR,"New folder"},{ALI_FM_DELETE,"Delete"}},b[]={{ALI_FM_UP,"Up one folder"},{ALI_FM_RESCAN,"Find USB again"},{ALI_FM_RESTORE,"Deleted files"},{ALI_FM_DIAGNOSTICS,"USB not found?"}};
  for(int n=0;n<5;n++)add(a[n].id,0,{ALI_X+n*204.f,98,196,42},a[n].label,"",Normal|(u.serviceBusy?Disabled:0));
  for(int n=0;n<4;n++)add(b[n].id,0,{ALI_X+n*255.f,148,247,42},b[n].label);
  for(int pane=0;pane<2;pane++){
   auto frame=ali_fm_pane_rect(pane);add(ALI_FM_PANE,pane,{frame.x,frame.y,frame.w,38},"","",PointerOnly);int start=u.fmIndex[pane]/ALI_FM_ROWS*ALI_FM_ROWS;
   for(int slot=0;slot<ALI_FM_ROWS&&start+slot<(int)u.fmRows[pane].size();slot++){int value=pane*2048+start+slot;auto r=ali_fm_row_rect(pane,slot);const auto&row=u.fmRows[pane][start+slot];add(ALI_FM_ROW,value,r);if(row.title!=".. Parent folder"&&row.status.find("root")==std::string::npos)add(ALI_FM_CHECK,value,{r.x+5,r.y+8,22,22},row.selected?"x":"","",PointerOnly);}
  }
  return v;
 }
 if(u.listKind.rfind("usb-",0)==0){
  if(u.listKind=="usb-browse"){
   if(u.usbMode)add(ALI_USB_SELECT,0,{ALI_X,114,330,50},"Save it here","",Normal|(u.usbPath.empty()||u.serviceBusy?Disabled:0));
   add(ALI_USB_UP,0,{586,114,210,50},"Up one folder");add(ALI_USB_DRIVES,0,{808,114,210,50},"Show USB sticks");add(ALI_USB_CANCEL,0,{1030,114,226,50},"Cancel");
  }else add(ALI_USB_CANCEL,0,{ALI_X,114,226,50},u.listKind=="usb-result"?"Done":"Cancel");
  int start=u.row/ALI_ROWS*ALI_ROWS;for(int n=0;n<ALI_ROWS&&start+n<(int)u.rows.size();n++){Rect r=ali_row_rect(u,n);add(LC_RESULT,start+n,r);
   if(u.listKind=="usb-browse"&&!u.usbMode&&u.rows[start+n].status!="USB directory")add(LC_INSTALL,start+n,{r.x+r.w-136,r.y+(r.h-44)/2,124,44},"Use this","",Normal|(u.serviceBusy?Disabled:0));}
  pager(u.row,u.rows.size(),ALI_ROWS);return v;
 }
 if(home){
  auto items=ali_library(u,s);int total=items.size()+1,at=0;for(int n=0;n<(int)items.size();n++)if(items[n]==u.selected)at=n;if(u.focusId==LC_CREATE)at=items.size();
  int start=at/ALI_CARDS*ALI_CARDS;
  for(int n=0;n<ALI_CARDS&&start+n<total;n++){Rect r=lc_card_rect(n);if(start+n==(int)items.size()){add(LC_CREATE,0,r,"New Game","Choose a Minecraft version");continue;}
   int id=items[start+n];add(LC_CARD,id,r);add(LC_PLAY,id,{r.x+r.w-84,r.y+r.h-38,76,30},"Play","",PointerOnly);add(ALI_OPTIONS,id,{r.x+r.w-98,r.y+8,90,30},"Options","",PointerOnly);}
  pager(at,total,ALI_CARDS);return v;
 }
 if(ali_game_page(u,s)){
  int n=0;add(LC_PROFILE_ACTION,0,ali_game_rect(n++),"PLAY","Start this game");
  if(ali_takes_mods(*game))add(LC_PROFILE_ACTION,1,ali_game_rect(n++),"Mods","See, turn off or delete mods");
  if(ali_can_download_mods(*game))add(LC_PROFILE_ACTION,2,ali_game_rect(n++),"Get more mods","Download from the internet");
  else add(ALI_FM_OPEN,0,ali_game_rect(n++),"Add files from USB",ali_takes_mods(*game)?"Copy mods or worlds from a USB stick":"Copy worlds or texture packs from a USB stick");
  add(LC_PROFILE_ACTION,6,ali_game_rect(n++),"Worlds","Back up or add worlds");
  add(LC_PROFILE_ACTION,7,ali_game_rect(n++),"Texture packs",ali_takes_mods(*game)||!strcmp(game->preset,"optimized")?"Texture packs and shaders":"Change how the blocks look");
  add(LC_PROFILE_ACTION,3,ali_game_rect(n++),"Options for this game","Rename, copy, fix, delete");
  return v;
 }
 if(u.tab==1){
  auto kinds=ali_templates(u);const bool more=u.showUntested;int n=0;auto row=[&]{const int at=n++;return more?Rect{ALI_X,112.f+at*62,ALI_W,54}:Rect{ALI_X,112.f+at*88,ALI_W,78};};
  for(int kind:kinds){auto t=ali_template(kind);if(kind==10)add(LC_TEMPLATE,kind,row(),"Minecraft "+u.newestVersion+" (new)","The newest version. Nobody has tested it on a PS4 yet.");else add(LC_TEMPLATE,kind,row(),t.title,t.hint);}
  if(!more)add(ALI_EVERY,0,row(),"Every Minecraft version ever","The whole list, from 2009 until today");
  auto last=row();last.h=48;add(ALI_UNTESTED,0,last,more?"Back":"More kinds of these versions",more?"":"Plain, OptiFine only and Forge");return v;
 }
 if(u.tab==5){
  int n=0;
  if(u.profile&&game){
   const bool cared=(game->route==17||game->route==25)&&game->fabric&&!game->plainGame,tight=game->route==17;auto ali_menu_rect=[&](int k){return ::ali_menu_rect(k,tight);};
   add(LC_SETTING,1,ali_menu_rect(n++),"Rename","Now: "+std::string(game->name));
   add(ALI_COVER,1,ali_menu_rect(n++),"Change picture","The picture on the My Games screen");
   if(!ali_new_java(*game))add(LC_SETTING,0,ali_menu_rect(n++),"Memory",game->heap==2048?"Now: More (2 GB)":"Now: Normal (1.5 GB)");
   add(LC_PROFILE_ACTION,5,ali_menu_rect(n++),"Make a copy","Try mods without risking your worlds");
   add(ALI_BACKUP,0,ali_menu_rect(n++),"Back up","Bring it back later from Settings, Backups");
   add(ALI_FM_OPEN,0,ali_menu_rect(n++),"Files and USB","Copy anything to or from a USB stick");
   if(cared)add(ALI_AUTO_MODS,0,ali_menu_rect(n++),"Update mods by itself",ali_auto_mods(*game)?"Now: ON. Newest Sodium and controller mod":"Now: OFF. Sodium and controller mod stay as they are");
   if(game->route==17||(game->route==25&&strcmp(game->minecraft,"26.4")))add(ALI_FIX,0,ali_menu_rect(n++),"Fix game files","Use this if the game will not start");
   if(!game->route&&!strcmp(game->minecraft,"1.20.1"))add(LC_SETTING,3,ali_menu_rect(n++),"Fix game files","Use this if the game will not start");
   add(LC_SETTING,2,ali_menu_rect(n++),"Delete this game","You can bring it back from Settings");
  }else{
   auto line=[](int k){return Rect{ALI_X,112.f+k*54,ALI_W,48};}; // seven rows above the QR code
   add(ALI_DISPLAY,0,line(n++),"Launcher picture quality",u.outputWidth==1920?"Now: 1080p":"Now: 720p");
   add(LC_SETTING,5,line(n++),"Remember my login",u.rememberAccount?"Now: ON":"Now: OFF");
   add(LC_SETTING,4,line(n++),"Sign out","Use another Microsoft account");
   add(ALI_RESTORE,1,line(n++),"Deleted games","Bring back a game you deleted");
   add(ALI_BACKUPS,0,line(n++),"Backups","Bring back a game you backed up");
   add(ALI_RUNTIME_CATALOG,0,line(n++),"Java (advanced)","You normally never need this");
   add(LC_SETTING,6,line(n++),"Quit AliLauncher","Back to the PS4 home screen");
  }return v;
 }
 if(u.tab==7){
  auto row=[](int n){return Rect{ALI_X,112.f+n*50,ALI_W,44};};int n=0;
  add(LC_ACCOUNT,0,row(n++),u.accountRequired?"Sign in with Microsoft":"Sign in again","The account that owns Minecraft Java");
  if(!u.accountRequired)add(LC_ACCOUNT,7,row(n++),"Sign out","Use another Microsoft account");
  add(LC_ACCOUNT,8,row(n++),"Test my internet","Checks Microsoft, Minecraft and mod servers");
  add(ALI_ACCOUNT_MORE,0,row(n++),u.accountMore?"Hide advanced sign-in options":"Advanced sign-in options",u.accountMore?"":"Only for developers");
  if(u.accountMore){const char*labels[]={"App ID","App name","Private development app","Other app ID","Other app name","Use the other app"};for(int k=0;k<6;k++)add(LC_ACCOUNT,k+1,row(n++),labels[k],k==2?(u.privateDevelopment?"Now: ON":"Now: OFF"):k==5?(u.useOverride?"Now: ON":"Now: OFF"):"");}
  return v;
 }
 if(u.tab==4){
  if(u.serviceBusy){add(LC_DOWNLOAD,0,{ALI_X,392,498,64},"Pause");add(LC_DOWNLOAD,1,{758,392,498,64},"Stop");}
  else if(u.canRetry)add(LC_DOWNLOAD,2,{ALI_X,392,498,64},"Try the last one again");
  return v;
 }
 if(u.tab==6){
  const char*const names[]={"Works here","Releases","Snapshots","Old versions"};for(int n=0;n<4;n++)add(ALI_VERSION_FILTER,n,{ALI_X+n*204.f,108,196,40},names[n]);add(ALI_VERSION_SEARCH,0,{ALI_X+4*204.f,108,196,40},"Search");
  const int start=u.row/ALI_ROWS*ALI_ROWS;
  for(int n=0;n<ALI_ROWS&&start+n<(int)u.rows.size();n++){const int at=start+n;const Rect r=ali_row_rect(u,n);const auto&what=u.rows[at].status;add(LC_RESULT,at,r);add(LC_INSTALL,at,{r.x+r.w-156,r.y+14,144,42},what=="ready"||what=="try"?"Make game":what=="check"?"Check":"Why not?","",PointerOnly);}
  pager(u.row,u.rows.size(),ALI_ROWS);return v;
 }
 if(ali_list_page(u)){
  if(ali_search_page(u)){
   add(LC_SEARCH,u.tab,lc_search_rect(),"","",Normal|TextField|Draggable);add(LC_SEARCH_GO,0,{1092,112,164,50},"Search");
   if(u.tab==3)add(ALI_USB_PACK,0,{856,32,268,42},"Modpack from USB");
  }
  if(u.tab==10&&u.listKind=="covers")add(ALI_USB_ICON,0,{856,32,268,42},"My picture (USB)");
  const bool content=u.tab==8&&u.listKind=="content";int start=u.row/ALI_ROWS*ALI_ROWS;
  if(content){
   struct C{int id,value,category;const char*label;}c[]={{ALI_CATEGORY,0,0,"Mods"},{ALI_CATEGORY,4,4,"Worlds"},{ALI_CATEGORY,2,2,"Textures"},{ALI_CATEGORY,3,3,"Shaders"},{ALI_CATEGORY,1,1,"Data packs"},{ALI_DETAIL,2,6,"Pictures"},{ALI_DETAIL,1,5,"Logs"}};
   const bool shaders=game&&(ali_takes_mods(*game)||!strcmp(game->preset,"optimized")),old=game&&!strcmp(game->minecraft,"1.8.9");
   for(int n=0;n<7;n++){const int k=c[n].category;if(k!=u.contentCategory&&((!k&&game&&!ali_takes_mods(*game))||(k==3&&!shaders)||(k==1&&old)))continue;add(c[n].id,c[n].value,{ALI_X+n*145.f,100,142,42},c[n].label);}
   const int k=u.contentCategory;const bool online=k==0&&game&&ali_can_download_mods(*game),usb=k<5&&!(k==0&&game&&!strcmp(game->loader,"vanilla"));
   std::vector<std::pair<int,std::string>>actions;if(online)actions.push_back({LC_PROFILE_ACTION,"Get more mods"});if(usb)actions.push_back({ALI_USB_IMPORT,"Copy from USB"});
   if(online){actions.push_back({ALI_CHECK_UPDATES,"Find updates"});actions.push_back({ALI_UPDATE_ALL,"Update all"});}else actions.push_back({ALI_FM_OPEN,"Files and USB"});if(k<5)actions.push_back({ALI_RESTORE,"Deleted"});
   const int step=(ALI_W+6)/(int)std::max<size_t>(4,actions.size());for(size_t n=0;n<actions.size();n++)add(actions[n].first,actions[n].first==LC_PROFILE_ACTION?2:0,{float(ALI_X+int(n)*step),152,float(step-6),42},actions[n].second);
  }
  const bool usbRows=content&&u.contentCategory<5&&!(u.contentCategory==0&&game&&!strcmp(game->loader,"vanilla"));
  for(int n=0;n<ALI_ROWS&&start+n<(int)u.rows.size();n++){int idx=start+n;Rect r=ali_row_rect(u,n);add(LC_RESULT,idx,r);
   if(u.listKind=="search"&&(u.tab==2||u.tab==3))add(LC_INSTALL,idx,{r.x+r.w-136,r.y+16,124,44},"Install","",Normal|(u.serviceBusy?Disabled:0));
   if(content){const auto&row=u.rows[idx];
    if(usbRows)add(ALI_USB_EXPORT,idx,{r.x+r.w-(u.contentCategory<4?328:220),r.y+14,100,42},"To USB");
    if(u.contentCategory==0&&row.update)add(LC_UPDATE,idx,{r.x+r.w-436,r.y+14,100,42},"Update");
    if(u.contentCategory<4)add(LC_INSTALL,idx,{r.x+r.w-220,r.y+14,100,42},row.enabled?"ON":"OFF");
    if(u.contentCategory<5)add(LC_REMOVE,idx,{r.x+r.w-112,r.y+14,100,42},"Delete");}
  }
  const bool search=u.listKind=="search";pager(u.row,u.rows.size(),ALI_ROWS,search&&u.offset>0,search&&u.offset+20<u.totalResults); // search: 20 results per request
 }
 return v;
}
