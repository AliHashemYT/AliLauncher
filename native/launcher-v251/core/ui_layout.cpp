// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.51: two-pane native USB and instance file management; upstream notices remain intact.
#include "ui_layout.h"
#include <algorithm>
std::vector<LcTarget> lc_targets(const LcUi&u,const LcStore&s){
 using namespace orbiscraft;std::vector<LcTarget> v;
 auto add=[&](int id,int value,Rect r,std::string label="",unsigned flags=Focusable|Clickable){v.push_back({r,id,value,flags,label});};
 if(u.modal){
  if(u.modal==14){add(LC_ACCEPT,0,{321,470,420,65},"Run separate C2 test");add(LC_CANCEL,0,{755,470,420,65},"Cancel");return v;}
  if(u.modal==13){add(LC_ACCEPT,0,{321,470,420,65},"Save reviewed report locally");add(LC_CANCEL,0,{755,470,420,65},"Cancel");return v;}
  if(u.modal==12){add(LC_ACCEPT,0,{321,470,420,65},u.fmPendingAction=="delete"?"Move to recoverable backup":u.fmPendingAction=="restore"?"Restore backup":"Copy files");add(LC_CANCEL,0,{755,470,420,65},"Cancel");if(u.fmPendingAction=="paste")add(ALI_FM_OVERWRITE,0,{321,401,854,46},u.fmOverwrite?"[x] Replace collisions only after verified backup":"[ ] Replace existing files (off by default)");return v;}

  if(u.modal==10){add(ALI_MEMORY_APPLY,1536,{321,456,270,65},"1536 MiB / baseline");add(ALI_MEMORY_APPLY,2048,{610,456,270,65},"2048 MiB / tested");add(LC_CANCEL,0,{899,456,276,65},"Cancel");return v;}
  if(u.modal==3||u.modal==7||u.modal==9){add(u.modal==3?LC_DELETE:LC_ACCEPT,0,{321,386,420,65},u.modal==3?"Move to Trash":u.modal==9?(u.usbMode?"Export copy":"Import copy"):"Exit AliLauncher");add(LC_CANCEL,0,{755,386,420,65},"Cancel");}
  else{add(LC_NAME,0,lc_name_rect(),"",Focusable|Clickable|TextField|Draggable);const char*keys="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_.";
   for(int k=0;k<40;k++)add(LC_KEY,k,{321.f+(k%10)*87,304.f+(k/10)*57,75,46},keys[k]==' '?"Space":std::string(1,keys[k]));
   add(LC_ACCEPT,0,{321,542,280,55},"Done");add(LC_ERASE,0,{616,542,280,55},"Backspace");add(LC_CANCEL,0,{911,542,280,55},"Cancel");}return v;
 }
 for(int n=0;n<6;n++)add(LC_NAV,LC_NAV_TABS[n],{16,152.f+n*56,166,45},LC_NAV_NAMES[n]);
 add(LC_SEARCH,u.tab,lc_search_rect(),"",Focusable|Clickable|TextField|Draggable);add(LC_SEARCH_GO,0,{892,29,100,46},"Search");
 if(u.listKind=="fm-browser"){
  add(ALI_FM_UP,0,{204,94,82,36},"< Up");add(ALI_FM_RESCAN,0,{294,94,142,36},"Rescan USB");add(ALI_FM_DIAGNOSTICS,0,{444,94,150,36},"Diagnostics");add(LC_BACK,0,{602,94,102,36},"< Library");
  const char*actions[]={"Copy","Paste","Rename","New folder","Delete","Backups"};int ids[]={ALI_FM_COPY,ALI_FM_PASTE,ALI_FM_RENAME,ALI_FM_MKDIR,ALI_FM_DELETE,ALI_FM_RESTORE};for(int n=0;n<6;n++)add(ids[n],0,{204.f+n*132,142,124,38},actions[n],Focusable|Clickable|(u.serviceBusy?Disabled:0));
  for(int pane=0;pane<2;pane++){
   add(ALI_FM_PANE,pane,{204.f+pane*398,226,390,38},pane?"INSTANCE / game":"USB DRIVE");int start=u.fmIndex[pane]/8*8;
   for(int slot=0;slot<8&&start+slot<(int)u.fmRows[pane].size();slot++){int value=pane*2048+start+slot;auto r=ali_fm_row_rect(pane,slot);add(ALI_FM_ROW,value,r);if(u.fmRows[pane][start+slot].title!=".. Parent folder"&&u.fmRows[pane][start+slot].status.find("root")==std::string::npos)add(ALI_FM_CHECK,value,{r.x+4,r.y+8,22,22},u.fmRows[pane][start+slot].selected?"x":"");}
  }
  add(LC_PAGE,-1,{204,658,90,28},"<");add(LC_PAGE,1,{902,658,90,28},">");return v;
 }
 if(u.listKind.rfind("usb-",0)==0){
  if(u.listKind=="usb-browse"){
   add(ALI_USB_UP,0,{204,191,110,42},"< Up");add(ALI_USB_DRIVES,0,{322,191,126,42},"USB drives");
   add(ALI_USB_SELECT,0,{456,191,344,42},u.usbMode?"Export here":"Import selected (Square)",Focusable|Clickable|((u.usbMode?u.usbPath.empty():u.rows.empty())||u.serviceBusy?Disabled:0));
   add(ALI_USB_CANCEL,0,{808,191,184,42},"Cancel / Back");
  }else add(ALI_USB_CANCEL,0,{808,191,184,42},"< Content");
  int start=u.row/5*5;for(int n=0;n<5&&start+n<(int)u.rows.size();n++)add(LC_RESULT,start+n,ali_row_rect(u,s,n));
  add(LC_PAGE,-1,{204,658,90,28},"<");add(LC_PAGE,1,{902,658,90,28},">");return v;
 }
 if(u.tab==5)add(ALI_RUNTIME_CATALOG,0,{710,float(ali_page_title_y(u,s)),282,36},"Java runtime status");
 if(u.tab==3)add(ALI_USB_PACK,0,{770,float(ali_page_title_y(u,s)),222,36},"Import .mrpack USB");
 if(u.tab==0&&!u.profile){
  add(ALI_TOP_NAV,3,{383,92,110,35},"Discover");add(ALI_TOP_NAV,2,{501,92,110,35},"Browse");
  add(LC_CREATE,0,{204,144,140,40},"+ Create");add(ALI_IMPORT,0,{354,144,130,40},"Import");add(ALI_GROUP,0,{494,144,138,40},"+ Group");
  add(ALI_SORT,0,{646,144,112,40},u.librarySort==0?"Recent":u.librarySort==1?"A - Z":"Version");add(ALI_FILTER,0,{766,144,112,40},u.libraryFilter==0?"All":u.libraryFilter==1?"Fabric":"Vanilla");add(ALI_VIEW,0,{886,144,106,40},u.listView?"Grid":"List");
  auto items=ali_library(u,s);int at=0;for(int n=0;n<(int)items.size();n++)if(items[n]==u.selected)at=n;int capacity=u.listView?7:6,start=at/capacity*capacity;
  for(int n=0;n<capacity&&start+n<(int)items.size();n++){int id=items[start+n];Rect r=u.listView?Rect{204,202.f+n*60,788,54}:lc_card_rect(n);add(LC_CARD,id,r);add(LC_PLAY,id,{r.x+r.w-75,r.y+r.h-33,65,28},"Play");}
  add(LC_PAGE,-1,{204,658,90,28},"<");add(LC_PAGE,1,{902,658,90,28},">");add(ALI_GROUP_FILTER,0,{666,658,222,28},u.groupFilter.empty()?"All groups":u.groupFilter);return v;
 }
 if(ali_profile_header(u,s)){
  add(LC_BACK,0,{204,89,90,30},"< Library");add(LC_PROFILE_ACTION,0,{842,145,150,48},"Play");add(ALI_COVER,0,{204,130,104,104});add(ALI_INSTANCE_SETTINGS,0,{798,145,32,48},"...");add(LC_PROFILE_ACTION,4,{326,198,204,31},"Version / loader");add(LC_PROFILE_ACTION,5,{842,204,150,31},"Duplicate");
  if(ali_detail_page(u,s)){const char*tabs[]={"Content","Logs","Screenshots"};for(int n=0;n<3;n++)add(ALI_DETAIL,n,{204.f+n*157,247,147,35},tabs[n]);}
  if(u.tab==0||u.tab==8){if(u.detailTab==0){const char*names[]={"Mods","Data Packs","Resources","Shaders","Worlds"};for(int n=0;n<5;n++)add(ALI_CATEGORY,n,{204.f+n*157,289,147,32},std::string(names[n])+" ("+std::to_string(u.contentCounts[n])+")");}}
 }
 if(u.tab==1){auto kinds=ali_templates(u);for(int n=0;n<(int)kinds.size();n++)add(LC_TEMPLATE,kinds[n],{204,191.f+n*49,788,43});if(u.showUntested)add(LC_PROFILE_ACTION,4,{204,589,788,39},"Open complete official version catalog (unsupported versions are labeled)");add(ALI_UNTESTED,0,{204,637,788,39},u.showUntested?"[x] Show untested versions / templates":"[ ] Show untested versions / templates");return v;}
 if(u.tab==0&&u.profile)return v;
 if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9||u.tab==10){
  if(u.tab==10&&u.listKind=="covers")add(ALI_USB_ICON,0,{668,float(ali_page_title_y(u,s)),324,36},"Import PNG/JPG from USB");
  bool content=u.tab==8&&u.listKind=="content";int count=content?4:5;int start=u.row/count*count;
  for(int n=0;n<count&&start+n<(int)u.rows.size();n++){int idx=start+n;Rect r=ali_row_rect(u,s,n);add(LC_RESULT,idx,r);
   if(u.listKind=="search"&&(u.tab==2||u.tab==3))add(LC_INSTALL,idx,{900,r.y+10,82,32},"Install",Focusable|Clickable|(u.serviceBusy?Disabled:0));
   if(content){if(u.contentCategory==0)add(ALI_CHECK_ROW,idx,{210,r.y+18,18,18},u.rows[idx].selected?"x":"");
    if(u.contentCategory<4){add(LC_INSTALL,idx,{853,r.y+11,65,31},u.rows[idx].enabled?"ON":"OFF");if(u.contentCategory==0)add(LC_UPDATE,idx,{778,r.y+11,67,31},u.rows[idx].update?"UP":"-",Focusable|Clickable|(u.rows[idx].update?0:Disabled));}
    if(u.contentCategory<5)add(LC_REMOVE,idx,{927,r.y+11,55,31},"X");}
  }
  if(content){
   add(LC_PROFILE_ACTION,2,{204,329,110,30},"Online",Focusable|Clickable|(u.contentCategory==0?0:Disabled));
   add(ALI_USB_IMPORT,0,{322,329,110,30},"USB import",Focusable|Clickable|(u.contentCategory<5?0:Disabled));
   add(ALI_USB_EXPORT,0,{440,329,110,30},"USB export",Focusable|Clickable|(u.contentCategory<5&&!u.rows.empty()?0:Disabled));
   add(ALI_FM_OPEN,0,{558,329,136,30},"Files / USB");
   add(ALI_CHECK_UPDATES,0,{702,329,100,30},"Updates",Focusable|Clickable|(u.contentCategory==0?0:Disabled));
   add(ALI_UPDATE_ALL,0,{810,329,106,30},"Update all",Focusable|Clickable|(u.contentCategory==0?0:Disabled));
   add(ALI_RESTORE,0,{924,329,68,30},"Trash");
  }
  add(LC_PAGE,-1,{204,658,90,28},"<");add(LC_PAGE,1,{902,658,90,28},">");
 }else if(u.tab==5){const char*labels[]={"Java heap presets / graphics memory budget","Rename selected instance","Move selected instance to recoverable Trash","Repair official game files (worlds preserved)","Sign Out / Switch Account","Remember account securely","Quit AliLauncher"};for(int n=0;n<7;n++)add(LC_SETTING,n,ali_setting_rect(u,s,n),labels[n]);int y=ali_settings_actions_y(u,s);add(ALI_DISPLAY,0,{204,float(y+343),788,35},u.outputWidth==1920?"Launcher display: 1920 x 1080 (click for 720p)":"Launcher display: 1280 x 720 (click for 1080p)");if(s.count){add(ALI_COVER,1,{204,float(y),175,36},"Change cover");add(ALI_FM_OPEN,0,{390,float(y),175,36},"Files / USB");add(ALI_BACKUP,0,{576,float(y),175,36},"Backup/export");add(ALI_RESTORE,1,{762,float(y),230,36},"Restore instances");}}
 else if(u.tab==7){const char*labels[]={"Sign in / refresh account","OrbisCraft public application ID","Registered application name","Private development registration","Override client ID","Override application name","Choose configured provider","Sign out","Network diagnostics"};for(int n=0;n<9;n++)add(LC_ACCOUNT,n,{204,177.f+n*48,788,42},labels[n]);}
 else if(u.tab==4){const char*labels[]={"Pause","Cancel","Retry","Recover lock"};for(int n=0;n<4;n++)add(LC_DOWNLOAD,n,{204.f+n*200,380,188,48},labels[n]);}
 return v;
}
