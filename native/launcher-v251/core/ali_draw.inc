// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.51: two-pane native USB and instance file management; upstream notices remain intact.
// AliLauncher by AliHashemYT: bounded text cells shared with visible controls.
static int ali_text_width(const std::string&s,int size){int n=0;for(unsigned char c:s)n+=LC_GLYPHS[size][(c<32||c>126?'?':c)-32].advance;return n;}
static std::string ali_fit(std::string s,int size,int width){if(ali_text_width(s,size)<=width)return s;const std::string dots="...";int remain=width-ali_text_width(dots,size),used=0;size_t end=0;for(;end<s.size();end++){unsigned char c=s[end];int next=LC_GLYPHS[size][(c<32||c>126?'?':c)-32].advance;if(used+next>remain)break;used+=next;}return width<ali_text_width(dots,size)?"":s.substr(0,end)+dots;}
static void ali_text_box(orbiscraft::Rect r,const std::string&label,int size=0,uint32_t color=WHITE,int padding=10){
 if(r.w<=padding*2||r.h<1)return;std::string value=ali_fit(label,size,int(r.w)-padding*2);int top=100,bottom=0;
 for(int c=1;c<95;c++){const auto&g=LC_GLYPHS[size][c];top=std::min(top,g.top);bottom=std::max(bottom,g.top+g.h);}if(value.empty())return;
 int l=textClipLeft,t=textClipTop,rr=textClipRight,b=textClipBottom;textClipLeft=std::max(l,int(r.x));textClipTop=std::max(t,int(r.y));textClipRight=std::min(rr,int(r.x+r.w));textClipBottom=std::min(b,int(r.y+r.h));
 text(r.x+padding,r.y+(r.h-(bottom-top))/2-top,value,size,color,r.x+r.w-padding);textClipLeft=l;textClipTop=t;textClipRight=rr;textClipBottom=b;
}
static void ali_modal(const LcUi&u,const std::vector<LcTarget>&targets){
 rect(0,0,1280,720,BG);text(35,31,"AliLauncher",1);text(36,76,"by AliHashemYT",0,GREEN);roundbox(295,153,924,467,14,PANEL);
 ali_text_box({321,166,870,42},u.modal==14?"C2 runtime validation":u.modal==13?"Save sanitized crash report?":u.modal==12?(u.fmPendingAction=="delete"?"Move selected files to backup?":u.fmPendingAction=="restore"?"Restore this backup?":"Copy selected files?"):u.modal==11?(u.fmPendingAction=="mkdir"?"Create a folder":"Rename selected item"):u.modal==10?"Java and graphics memory":u.modal==9?(u.usbMode?"Export a safe USB copy?":"Import into this instance?"):u.modal==8?"Group name for selected instance":u.modal==7?"Exit AliLauncher?":u.modal==3?"Move instance to Trash?":u.modal==5?"Search":u.modal==4?"Rename instance":"Name your instance",1,WHITE,0);
 for(const auto&t:targets){auto r=t.rect;roundbox(r.x,r.y,r.w,r.h,6,t.id==LC_ACCEPT||t.id==LC_DELETE?GREEN:0xff2b343e);if(!t.label.empty())ali_text_box(r,t.label,t.id==LC_KEY&&t.label.size()==1?1:0,t.id==LC_ACCEPT||t.id==LC_DELETE?BG:WHITE);}
 if(u.modal==13){
  ali_text_box({321,225,870,38},"The reviewed, redacted report is saved only on this PS4.",0,GREEN,0);
  ali_text_box({321,270,870,38},"Nothing is uploaded or shared with another service.",0,WHITE,0);
  ali_text_box({321,315,870,38},"If the source log changed, preview it again before confirming.",0,MUTED,0);
 }
 if(u.modal==14){
  ali_text_box({321,225,870,38},"Experimental C2 / Parallel GC runtime validation",0,GREEN,0);
  ali_text_box({321,270,870,38},"The launcher closes and a separate native process runs Java checks.",0,WHITE,0);
  ali_text_box({321,315,870,38},"No Minecraft worlds, profiles or account storage are opened by the test.",0,MUTED,0);
  ali_text_box({321,358,870,38},"A black screen is expected. Results are logged; the launcher should return.",0,MUTED,0);
 }
 if(u.modal==12){
  ali_text_box({321,225,870,38},u.fmPendingAction=="paste"?std::to_string(u.fmClipboard.size())+" clipboard items -> "+u.fmPath[u.fmPane]:u.fmPendingAction=="delete"?"Files are moved to recoverable backup; this does not permanently erase them.":"Restore the selected backup without opening or converting any worlds.",0,GREEN,0);
  ali_text_box({321,270,870,38},"Only mounted USB drives and the selected instance game folder are accessible.",0,MUTED,0);
  ali_text_box({321,315,870,38},"Close Minecraft before editing files. Do not mix worlds from different versions.",0,WHITE,0);
  if(u.fmOverwrite)ali_text_box({321,358,870,38},"Existing collision targets will be backed up before verified replacement.",0,WHITE,0);
 }
 if(u.modal==10){
  ali_text_box({321,225,870,38},"Java heap: choose 1536 or 2048 MiB. Larger heaps remain disabled.",0,GREEN,0);
  ali_text_box({321,268,870,38},"Graphics memory: automatic native allocator; no artificial GPU cap.",0,WHITE,0);
  ali_text_box({321,311,870,38},"2 GiB passed a previous PS4 workload with about 266 MiB minimum direct headroom.",0,MUTED,0);
  ali_text_box({321,354,870,38},"That measurement is not a guarantee for every modpack, shader or render distance.",0,MUTED,0);
  ali_text_box({321,397,870,38},"The runtime backs its heap reservation up front. Lower Xms does not free GPU memory.",0,MUTED,0);
 }
 if(u.modal==9){
  ali_text_box({321,225,870,38},u.usbMode?u.usbExportItem:u.usbPending,0,GREEN,0);
  ali_text_box({321,268,870,38},u.usbMode?"A new backup is created; USB files and game data are preserved.":"Existing files are never overwritten. Unsafe or incompatible imports are rejected.",0,MUTED,0);
  if(!u.usbMode&&u.usbCategory==4)ali_text_box({321,316,870,38},"Confirm this world belongs to the selected Minecraft version. Never downgrade worlds.",0,WHITE,0);
  else ali_text_box({321,316,870,38},u.usbCategory==8?"This modpack creates a new isolated instance; existing worlds stay untouched.":"No account credentials or private settings are exported.",0,MUTED,0);
 }
 if(u.modal==3||u.modal==7)ali_text_box({321,268,870,48},"Worlds and account settings remain preserved.",0,MUTED,0);
 ali_text_box({321,649,870,38},"Touchpad: move / tap to select     Cross: click     Circle: back",0,MUTED,0);
}
static std::string cover(const LcInstance&i,bool custom=true){if(custom&&i.cover[0])return i.cover;int n=i.coverBuiltin;if(n<0){unsigned seed=2166136261U;for(const char*c=i.id;*c;c++)seed=(seed^(unsigned char)*c)*16777619U;n=seed%5;if((i.mods==49&&!strcmp(i.loader,"fabric"))||strstr(i.preset,"fabul")||strstr(i.preset,"standard")||strstr(i.preset,"fo")||!strcmp(i.id,"i-bench204-fo"))n=0;}return ali_asset(("cover-"+std::to_string(n%6)+".png").c_str());}
static void coverArt(const LcInstance&i,int x,int y,int w,int h){ali_art(pix,cover(i,false),x,y,w,h);if(i.cover[0])ali_art(pix,cover(i),x,y,w,h);}
static std::string played(int64_t when){if(!when)return "Not played yet";time_t t=(time_t)when;tm*date=localtime(&t);char out[40];if(!date)return "Last played recorded";strftime(out,sizeof(out),"Last played %d %b %Y",date);return out;}
void lc_draw(uint32_t*p,const unsigned char*f,LcUi&u,const LcStore&s,bool connected,bool busy){
 pix=p;font=f;if(u.modal){ali_modal(u,lc_targets(u,s));return;}rect(0,0,1280,720,BG);rect(0,0,194,720,0xff10171e);rect(194,0,1,720,0xff2c3842);rect(1010,0,270,720,0xff11171c);
 ali_art(p,ali_asset("creator.png"),20,23,43,43);text(73,24,"AliLauncher",0,WHITE,190);text(20,82,"by AliHashemYT",0,GREEN,188);text(20,119,"MINECRAFT JAVA",0,MUTED,188);
 auto targets=lc_targets(u,s);const LcInstance*i=s.count?&s.items[std::max(0,std::min(u.selected,s.count-1))]:nullptr;
 // Creator panel contains original owner artwork, never advertising or CurseForge art.
 ali_art(p,ali_asset("creator.png"),1030,24,228,228);text(1030,271,"Built for your PS4.",0,WHITE,1260);text(1030,303,"by AliHashemYT",1,GREEN,1260);
 text(1030,351,"Subscribe to",0,MUTED,1260);text(1030,378,"AliHashemYT",1,WHITE,1260);ali_art(p,ali_asset("creator-qr.png"),1069,426,150,150);
 text(1028,601,"youtube.com/",0,MUTED,1260);text(1028,626,"@AliHashemYT",0,GREEN,1260);text(1028,677,"Native PS4 / Dev 2.51",0,MUTED,1260);
 if(u.listKind=="fm-browser"){
  ali_text_box({204,185,788,32},"Files: USB on the left / selected instance on the right",0,GREEN,0);
  for(int pane=0;pane<2;pane++){
   auto frame=ali_fm_pane_rect(pane);roundbox(frame.x,frame.y,frame.w,frame.h,5,PANEL);
   ali_text_box({frame.x+8,frame.y+3,frame.w-16,32},pane?"INSTANCE / game":"USB DRIVE",0,pane==u.fmPane?GREEN:WHITE,0);
   int start=u.fmIndex[pane]/8*8;for(int slot=0;slot<8&&start+slot<(int)u.fmRows[pane].size();slot++){
    const auto&r=u.fmRows[pane][start+slot];auto box=ali_fm_row_rect(pane,slot);roundbox(box.x,box.y,box.w,box.h,3,start+slot==u.fmIndex[pane]&&pane==u.fmPane?0xff30404c:0xff1b252d);
    std::string label=(r.status.find("directory")!=std::string::npos||r.status.find("root")!=std::string::npos?"[+] ":"")+r.title;
    ali_text_box({box.x+34,box.y,box.w-38,box.h},label,0,WHITE,0);
   }
   if(u.fmRows[pane].empty())ali_text_box({frame.x+12,277,frame.w-24,100},u.serviceBusy?"Reading files...":pane?"This folder is empty":"No mounted USB detected. Rescan / Diagnostics",0,MUTED,0);
   ali_text_box({frame.x+8,611,frame.w-16,22},u.fmPath[pane].empty()?(pane?"Selected instance / game":"Mounted USB roots"):u.fmPath[pane],0,MUTED,0);
   std::string free=u.fmFree[pane].empty()||u.fmFree[pane]=="-1"?"Space: unavailable":("Free: "+u.fmFree[pane]+" bytes");ali_text_box({frame.x+8,633,frame.w-16,22},free,0,MUTED,0);
  }
  std::string selection=std::to_string(std::count_if(u.fmRows[u.fmPane].begin(),u.fmRows[u.fmPane].end(),[](const LcUi::Row&r){return r.selected;}))+" selected";
  ali_text_box({304,665,588,24},u.serviceBusy?u.serviceMessage:selection+" / Square: select / Triangle: copy / Options: paste",0,MUTED,0);
 }
 if(u.tab==0&&!u.profile){text(204,94,"My Instances",1);rect(204,129,146,3,GREEN);}
 if(ali_profile_header(u,s)&&i){coverArt(*i,204,130,104,104);ali_text_box({326,130,462,36},i->name,1,WHITE,0);ali_text_box({326,169,462,28},std::string(i->minecraft)+" / "+i->loader+" / "+number(i->heap)+" MiB",0,MUTED,0);ali_text_box({544,202,246,30},played(i->lastPlayed),0,MUTED,0);}
 if(u.tab==0&&!u.profile){auto items=ali_library(u,s);int at=0;for(int n=0;n<(int)items.size();n++)if(items[n]==u.selected)at=n;int capacity=u.listView?7:6,start=at/capacity*capacity;
  for(int n=0;n<capacity&&start+n<(int)items.size();n++){const auto&item=s.items[items[start+n]];auto r=u.listView?orbiscraft::Rect{204,202.f+n*60,788,54}:lc_card_rect(n);roundbox(r.x,r.y,r.w,r.h,7,PANEL);
   if(u.listView){coverArt(item,r.x+3,r.y+3,48,48);ali_text_box({r.x+62,r.y+2,r.w-147,24},item.name,0,WHITE,0);ali_text_box({r.x+62,r.y+27,r.w-147,24},std::string(item.minecraft)+" / "+item.loader+" / "+number(item.mods)+" mods",0,MUTED,0);}
   else{coverArt(item,r.x,r.y,r.w,114);rect(r.x+8,r.y+8,92,24,0xff1b2530);ali_text_box({r.x+8,r.y+8,92,24},item.minecraft,0,WHITE,6);rect(r.x+8,r.y+84,r.w-16,23,0xff10171e);ali_text_box({r.x+8,r.y+84,r.w-16,23},item.compatibility,0,GREEN,6);ali_text_box({r.x+12,r.y+119,r.w-24,24},item.name,0,WHITE,0);ali_text_box({r.x+12,r.y+144,r.w-24,22},std::string(item.loader)+" / "+number(item.mods)+" mods",0,MUTED,0);ali_text_box({r.x+12,r.y+166,r.w-24,23},played(item.lastPlayed),0,MUTED,0);ali_text_box({r.x+12,r.y+194,152,24},number(item.heap)+" MiB",0,GREEN,0);}
  }if(items.empty()){text(228,256,"No matching instances",1);text(228,310,"Clear search/filter or create an isolated instance.",0,MUTED,978);}
 }
 if(u.tab==1){text(204,103,"Create an instance",1);text(204,147,"PS4-tested presets first. User-added mods need separate validation.",0,MUTED,992);}
 // Paint genuine interactive regions above covers; card backgrounds were already drawn.
 for(const auto&t:targets){auto r=t.rect;bool active=selectedTarget(t,u);if(t.id==LC_CARD||t.id==ALI_FM_ROW||t.id==ALI_FM_PANE||(t.id==ALI_COVER&&t.value==0))continue;uint32_t color=active?0xff30404c:PANEL;if(t.id==LC_PLAY||(t.id==LC_PROFILE_ACTION&&t.value==0)||t.id==LC_INSTALL||t.id==LC_CREATE||t.id==LC_ACCEPT)color=GREEN;if(t.flags&orbiscraft::Disabled)color=0xff2a3235;
  if(t.id==LC_NAV)color=(u.tab==t.value&&!u.profile)?0xff2a3844:0xff10171e;roundbox(r.x,r.y,r.w,r.h,5,color);if(active){rect(r.x,r.y+r.h-2,r.w,2,GREEN);}if(t.id==ALI_INSTANCE_SETTINGS){for(int n=0;n<3;n++)roundbox(r.x+7+n*7,r.y+r.h/2-1,3,3,1,WHITE);}else if(!t.label.empty())ali_text_box(r,t.label,0,color==GREEN?BG:WHITE,r.w<45?3:r.w<120?6:10);
 }
 if(u.tab==0&&!u.profile){const auto items=ali_library(u,s);text(307,661,number(items.size())+" instances / "+(u.listView?"List":"Grid"),0,MUTED,655);}
 if(u.tab==1){const char*names[]={"Vanilla 1.20.1","Fabulously Optimized + Controlify 1.20.1","Fabric Custom 1.20.1","Vanilla 1.8.9","Forge 1.8.9 (untested template)","Forge + OptiFine 1.8.9","Forge Custom 1.8.9 (untested mods)","OptiFine + Joypad 1.8.9 (experimental controls)"};auto kinds=ali_templates(u);for(int n=0;n<(int)kinds.size();n++){int k=kinds[n];ali_text_box({204,191.f+n*49,788,43},names[k]);} }
 bool content=u.tab==8&&u.listKind=="content";
 if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9||u.tab==10){
  if(u.tab!=8){ali_text_box({204,float(ali_page_title_y(u,s)),788,36},u.listKind=="usb-browse"?(u.usbMode?"Choose USB backup destination":"Import from USB"):u.listKind=="usb-world-target"?"Choose a data-pack world":u.listKind=="usb-result"?"USB operation result":u.tab==10?(u.listKind=="fm-diagnostics"?"USB mount diagnostics":u.listKind=="fm-trash"?"Recoverable backups":u.listKind=="runtime-catalog"?"Java runtimes / native ABI status":u.listKind=="sanitized-preview"?"Sanitized log preview":u.listKind=="covers"?"Choose an instance cover":u.listKind.find("trash")!=std::string::npos?"Recoverable Trash":u.listKind=="content-import"?"Import content":"Preview"):title(u.tab),1,WHITE,0);ali_text_box({204,float(ali_page_subtitle_y(u,s)),788,28},u.serviceBusy?"Loading USB / instance data...":u.listKind=="usb-browse"?(u.usbPath.empty()?"Mounted USB drives / Cross: open / Square: import":u.usbPath):u.serviceTitle,0,MUTED,0);}
  int count=content?4:5;int start=u.row/count*count;if(content){text(262,366,"Name / file",0,MUTED,620);if(u.contentCategory==0)text(633,366,"Author",0,MUTED,773);text(851,366,u.contentCategory<4?"Active":"",0,MUTED,925);}
  for(int n=0;n<count&&start+n<(int)u.rows.size();n++){const auto&r=u.rows[start+n];auto box=ali_row_rect(u,s,n);int x=box.x+(content&&u.contentCategory==0?28:8),y=box.y;
   int dy=int((box.h-48)/2);rect(x+3,y+dy+3,42,42,0xff243b3b);rect(x+13,y+dy+12,23,7,GREEN);rect(x+13,y+dy+19,23,19,0xff276356);ali_art(p,r.icon,x+3,y+dy+3,42,42);int tx=x+55;int end=content?626:((u.tab==2||u.tab==3)&&u.listKind=="search"?890:980);
   ali_text_box({float(tx),float(y+dy),float(end-tx),24},r.title.empty()?r.id:r.title,0,WHITE,0);std::string sub=u.listKind=="usb-browse"?r.status+" / "+r.description:!r.filename.empty()?r.filename:!r.description.empty()?r.description:r.version;ali_text_box({float(tx),float(y+dy+25),float(end-tx),23},sub,0,MUTED,0);
   if(content&&!r.author.empty())ali_text_box({633,float(y+dy+25),140,23},r.author,0,MUTED,0);
  }if(u.rows.empty()&&!u.serviceBusy)ali_text_box({220,ali_row_rect(u,s,0).y+12,760,32},u.listKind=="usb-browse"?"No supported items. Connect a USB drive and select USB drives to refresh.":"No items here yet.",0,MUTED,0);
  if(u.tab==10&&u.listKind=="preview"&&!u.rows.empty()&&!u.rows[0].icon.empty()){auto area=ali_row_rect(u,s,0);rect(204,area.y,788,640-area.y,BG);ali_art(p,u.rows[0].icon,224,area.y+5,748,630-area.y);}
 }
 if(u.tab==5)ali_text_box({204,float(ali_page_title_y(u,s)),788,36},"Instance & launcher settings",1,WHITE,0);
 if(u.tab==7)ali_text_box({204,103,788,36},"Account",1,WHITE,0);
 if(u.tab==4){text(204,103,"Downloads",1);for(int n=0;n<5&&n*75<(int)u.serviceMessage.size();n++)text(218,225+n*27,u.serviceMessage.substr(n*75,75),0,MUTED,980);}
 // Text search uses the same physical keyboard editor and native hit rectangle.
 text(216,38,u.query.empty()?"Search instances, mods or content...":u.query,0,u.query.empty()?MUTED:WHITE,872);
 text(20,534,connected?"DS4 connected":"USB input ready",0,MUTED,188);text(20,571,"Tap / press: click",0,MUTED,188);text(20,598,"2 fingers: scroll",0,MUTED,188);button(29,640,0,GREEN);text(45,627,"Select",0,MUTED,102);button(117,640,1,GREEN);text(132,627,"Back",0,MUTED,190);text(20,664,"AliHashemYT",0,GREEN,188);
 if(!u.message.empty()){rect(204,690,788,25,0xff202930);text(212,690,u.message,0,WHITE,989);}

 if(busy){roundbox(250,230,735,280,12,PANEL);text(280,259,u.serviceTitle.empty()?"Preparing instance safely":u.serviceTitle,1);text(280,330,number(u.copiedFiles)+" files / "+number(u.copiedBytes/1048576)+" MiB",1,GREEN);text(280,420,"Existing worlds remain untouched.",0,MUTED,960);}
}
