// AliLauncher — created and maintained by AliHashemYT.
// Revision 2.71: plain-language launcher with a single focus; upstream notices remain intact.
static int ali_text_width(const std::string&s,int size){int n=0;for(unsigned char c:s){if((c&0xc0)==0x80)continue;n+=LC_GLYPHS[size][(c<32||c>126?'?':c)-32].advance;}return n;}
static std::string ali_fit(std::string s,int size,int width){
 if(ali_text_width(s,size)<=width)return s;const std::string dots="...";int room=width-ali_text_width(dots,size);if(room<=0)return "";
 while(!s.empty()&&ali_text_width(s,size)>room)s.pop_back();while(!s.empty()&&s.back()==' ')s.pop_back();return s+dots;
}
static void ali_text_box(orbiscraft::Rect r,const std::string&label,int size=0,uint32_t color=WHITE,int padding=10,bool center=false){
 if(r.w<=padding*2||r.h<1)return;std::string value=ali_fit(label,size,int(r.w)-padding*2);if(value.empty())return;const auto&cap=LC_GLYPHS[size]['H'-32]; // centre on capital letters
 int l=textClipLeft,t=textClipTop,rr=textClipRight,b=textClipBottom;textClipLeft=std::max(l,int(r.x));textClipTop=std::max(t,int(r.y));textClipRight=std::min(rr,int(r.x+r.w));textClipBottom=std::min(b,int(r.y+r.h));
 int x=center?int(r.x+(r.w-ali_text_width(value,size))/2):int(r.x)+padding;text(x,int(r.y+(r.h-cap.h)/2)-cap.top,value,size,color,r.x+r.w);
 textClipLeft=l;textClipTop=t;textClipRight=rr;textClipBottom=b;
}
static void ali_wrap(int x,int y,int width,int lines,const std::string&value,int size,uint32_t color,int step){
 size_t at=0;
 for(int n=0;n<lines&&at<value.size();n++){
  size_t end=at,last=std::string::npos;int used=0;
  for(;end<value.size();end++){unsigned char c=value[end];used+=LC_GLYPHS[size][(c<32||c>126?'?':c)-32].advance;if(used>width)break;if(c==' ')last=end;}
  if(end<value.size()&&last!=std::string::npos&&last>at)end=last;
  std::string part=n==lines-1&&end<value.size()?ali_fit(value.substr(at),size,width):value.substr(at,end-at);
  text(x,y+n*step,part,size,color,x+width+2);at=end;while(at<value.size()&&value[at]==' ')at++;
 }
}
static bool ali_focused(const LcUi&u,const LcTarget&t){return u.focusVisible&&u.focusId==t.id&&u.focusValue==t.value;}
static const char*ali_modal_title(const LcUi&u){
 switch(u.modal){
 case 16:return u.infoTitle.c_str();case 2:return "Name the copy";case 3:return "Delete this game?";case 4:return "New name for this game";case 5:return u.tab==6?"Which version? For example 1.16":"What are you looking for?";case 6:return "Edit";case 7:return "Quit AliLauncher?";case 8:return "Group name";
 case 9:return u.usbMode?"Copy this to your USB stick?":"Copy this from your USB stick?";case 10:return "How much memory should this game use?";case 11:return u.fmPendingAction=="mkdir"?"Name the new folder":"New name";
 case 12:return u.fmPendingAction=="delete"?"Delete these files?":u.fmPendingAction=="restore"?"Bring this file back?":"Copy files here?";case 15:return "Delete this world?";case 13:return "Save a crash report?";case 14:return "Run the Java test?";default:return "Name your new game";}
}
static void ali_modal(const LcUi&u,const LcStore&s,const std::vector<LcTarget>&targets){
 rect(0,0,1280,720,BG);roundbox(285,143,944,487,14,SIDE);ali_text_box({321,166,870,44},ali_modal_title(u),1,WHITE,0);
 for(const auto&t:targets){
  auto r=t.rect;const bool on=ali_focused(u,t),main=t.id==LC_ACCEPT;if(t.id==LC_NAME){roundbox(r.x,r.y,r.w,r.h,6,RAISED);continue;}
  roundbox(r.x,r.y,r.w,r.h,6,t.id==LC_DELETE?(on?0xff9a3434:0xff5a2626):on?FOCUS:main?0xff1d5048:RAISED);if(on)frame(r.x-3,r.y-3,r.w+6,r.h+6,3,GREEN);ali_text_box(r,t.label,t.label=="Space"?0:1,WHITE,4,true);
 }
 auto say=[&](int n,const std::string&value,uint32_t color=MUTED){ali_text_box({321,222.f+n*42,880,38},value,n?0:1,color,0);};
 const std::string game=s.count?s.items[std::max(0,std::min(u.selected,s.count-1))].name:"";
 if(u.modal==16)ali_wrap(321,232,880,5,u.infoText,1,WHITE,42);
 if(u.modal==13){say(0,"It stays on this PS4. Nothing is sent anywhere.",WHITE);say(1,"Most private details are removed. Read it before you share it.");}
 if(u.modal==14){say(0,"The launcher closes, tests Java, and opens again.",WHITE);say(1,"A black screen is normal. Your games and worlds are not used.");}
 if(u.modal==12){
  say(0,u.fmPendingAction=="paste"?number(u.fmClipboard.size())+(u.fmClipboard.size()==1?" item will be copied":" items will be copied"):u.fmPendingAction=="delete"?"You can get them back with Deleted files.":"It goes back to where it was.",WHITE);
  if(u.fmPendingAction=="delete"){std::string names;for(const auto&p:u.fmPicked){if(!names.empty())names+=", ";names+=p.substr(p.find_last_of('/')+1);}say(1,(u.fmPicked.size()>1?number(u.fmPicked.size())+" items: ":"")+names,WHITE);}
  if(u.fmPendingAction=="paste"){say(1,"To: "+u.fmPath[u.fmPane]);say(2,"A world must come from the same Minecraft version, or it can break.");}
 }
 if(u.modal==10){say(0,"Games with mods start on More. Plain games use Normal.",WHITE);say(1,"You normally do not need to change this.");say(2,"More memory for Java leaves less for graphics, so more is not always better.");}
 if(u.modal==9){
  std::string name=u.usbMode?u.usbExportItem:u.usbPending;auto slash=name.find_last_of('/');if(slash!=std::string::npos)name=name.substr(slash+1);say(0,name,GREEN);
  say(1,u.usbMode?"A new copy is made. Nothing on the USB stick is replaced.":u.usbCategory==4?"Only add worlds made in the same Minecraft version, or they can break.":u.usbCategory==8?"This modpack becomes a new game. Your other games stay the same.":"Nothing you already have is replaced.");
 }
 if(u.modal==3){say(0,game,WHITE);say(1,"Its worlds go with it. You can bring it all back from Settings, Deleted games.");}
 if(u.modal==15){auto slash=u.usbPending.find_last_of('/');say(0,slash==std::string::npos?u.usbPending:u.usbPending.substr(slash+1),WHITE);say(1,"You can bring it back with the Deleted button.");}
 if(u.modal==7)say(0,"Your games and worlds stay saved.");
}
static std::string cover(const LcInstance&i,bool custom=true){
 if(custom&&i.cover[0])return i.cover;int n=i.coverBuiltin;
 if(n<0)n=i.route==25||!strcmp(i.minecraft,"26.4")?0:!strcmp(i.minecraft,"1.20.1")?(!strcmp(i.loader,"fabric")?1:4):!strcmp(i.minecraft,"1.8.9")?2:3;
 return ali_asset(("cover-"+std::to_string(n%6)+".png").c_str());
}
static void coverArt(const LcInstance&i,int x,int y,int w,int h){rect(x,y,w,h,RAISED);ali_art(pix,cover(i,false),x,y,w,h);if(i.cover[0])ali_art(pix,cover(i),x,y,w,h);}
static std::string played(int64_t when){if(!when)return "Not played yet";time_t t=(time_t)when;tm*date=localtime(&t);char out[40];if(!date)return "Played before";strftime(out,sizeof(out),"Last played %d %b %Y",date);return out;}
struct AliHint {int kind;std::string label;}; // kind 5 is the OPTIONS button, 6 is L2 and R2
// The button guide: exactly what each button does on this page right now.
static std::vector<AliHint> ali_hints(const LcUi&u,const LcStore&s){
 const int f=u.focusId;
 if(u.modal){if(ali_typing(u))return {{0,"Press key"},{2,"Delete letter"},{3,u.modal==1?"Create":u.modal==5?"Search":"Done"},{1,"Cancel"}};if(u.modal==16)return {{0,"OK"}};return {{0,"Select"},{1,"Cancel"}};}
 if(f==LC_NAV)return {{0,"Open"},{1,u.tab==0&&!u.profile?"Quit":"Back"}};
 if(u.tab==0&&!u.profile){if(f==LC_CREATE||!s.count)return {{0,"Make a new game"},{1,"Quit"}};return {{0,"Play"},{3,"Options"},{2,"New game"},{1,"Quit"}};}
 if(u.listKind=="fm-browser"){if(f==ALI_FM_ROW)return {{0,"Open / tick"},{2,"Tick"},{3,"Copy"},{5,"Paste"},{1,"Back"}};return {{0,"Select"},{3,"Copy"},{5,"Paste"},{1,"Back"}};}
 if(u.listKind=="usb-browse"){if(u.usbMode)return {{0,f==LC_RESULT?"Open":"Select"},{2,"Save here"},{1,"Back"}};if(f==LC_RESULT)return {{0,"Open"},{2,"Use this one"},{1,"Back"}};return {{0,"Select"},{1,"Back"}};}
 if(u.tab==6){std::string what="Select";if(f==LC_RESULT&&u.row<(int)u.rows.size()){const auto&st=u.rows[u.row].status;what=st=="ready"||st=="try"?"Make a game":st=="check"?"Check it":"Why not?";}std::vector<AliHint> h={{0,what},{3,"Search"},{6,"Other pages"},{1,u.query.empty()?"Back":"Stop searching"}};if((int)u.rows.size()<=ALI_ROWS)h.erase(h.begin()+2);return h;}
 if(f==LC_RESULT&&u.listKind=="search")return {{0,"Install"},{2,"More info"},{3,"Search"},{1,"Back"}};
 if(f==LC_SEARCH)return {{0,"Type"},{1,"Back"}};
 if(f==LC_RESULT&&u.tab==9)return {{0,"Bring it back"},{1,"Back"}};
 if(f==LC_RESULT&&u.tab==8)return {{0,u.contentCategory==4?"Info":u.contentCategory>4?"Open":"Turn on or off"},{1,"Back"}};
 return {{0,"Select"},{1,u.tab==7&&u.accountRequired?"Quit":"Back"}};
}
static void ali_guide(const LcUi&u,const LcStore&s){
 rect(0,670,1280,50,0xff05080a);int x=u.modal?300:ALI_X;
 for(const auto&h:ali_hints(u,s)){if(h.kind==5){roundbox(x,683,84,24,6,RAISED);ali_text_box({float(x),683,84,24},"OPTIONS",0,WHITE,2,true);x+=94;}else if(h.kind==6){roundbox(x,683,64,24,6,RAISED);ali_text_box({float(x),683,64,24},"L2  R2",0,WHITE,2,true);x+=74;}else{button(x+14,695,h.kind);x+=36;}x=text(x,682,h.label,1,WHITE)+30;}
 if(!u.modal){roundbox(14,683,34,24,6,RAISED);ali_text_box({14,683,34,24},"L1",0,WHITE,2,true);roundbox(54,683,34,24,6,RAISED);ali_text_box({54,683,34,24},"R1",0,WHITE,2,true);text(98,682,"Menu",1,MUTED,220);}
}
static void ali_title(const LcUi&u,const LcStore&s,const LcInstance*i){
 std::string head,sub;const std::string&k=u.listKind;const bool game=u.profile&&i;const std::string name=i?i->name:"";
 auto set=[&](const std::string&a,const std::string&b=""){head=a;sub=b;};
 if(u.tab==0)set(game?name:"My Games",game?"":s.count?"Pick a game and press X to play":"You have no games yet. Press X to make one.");
 else if(u.tab==1)set("New Game","Which Minecraft do you want?");
 else if(u.tab==4)set("Downloads");
 else if(u.tab==5)set(game?"Options for this game":"Settings",game?name:"");
 else if(u.tab==7)set("Account",u.accountRequired?"Sign in to play. You need to own Minecraft Java.":"You are signed in");
 else if(u.tab==11)set("Files and USB","Tick files on one side, press Copy, go to the other side, press Paste");
 else if(k=="usb-browse")set(u.usbMode?"Save to USB":"Get from USB",u.usbPath.empty()?"Pick your USB stick":u.usbPath);
 else if(k=="usb-world-target")set("Which world?","The data pack is added to the world you pick");
 else if(k=="usb-result")set("USB copy");
 else if(k=="covers")set("Pick a picture",name);
 else if(k=="instance-trash")set("Deleted games","Press X on a game to bring it back");
 else if(k=="content-trash")set("Deleted items","Press X on an item to bring it back");
 else if(k=="fm-trash")set("Deleted files","Press X on a file to bring it back");
 else if(k=="fm-diagnostics")set("USB not found?","Use a FAT32 or exFAT stick, plug it in, then choose Find USB again");
 else if(k=="runtime-catalog")set("Java (advanced)","Every game already picks the right Java by itself");
 else if(k=="sanitized-preview")set("Crash report","Most private details are removed");
 else if(k=="preview")set("Preview");
 else if(k=="content-import")set("Add from USB",name);
 else if(u.tab==8)set(name);
 else if(u.tab==2)set("Get Mods",i&&ali_can_download_mods(*i)?"Mods go into: "+name:"");
 else if(u.tab==3)set("Modpacks","A modpack becomes its own new game");
 else if(u.tab==9)set("Backups","Press X on a backup to bring it back as a new game");
 else set("Every Minecraft version","Press X on a version to make a game with it");
 const float width=u.tab==3||k=="covers"?602:882;ali_text_box({ALI_X,22,width,42},head,2,WHITE,0);if(!sub.empty())ali_text_box({ALI_X,66,width,28},sub,ali_text_width(sub,1)<=width?1:0,MUTED,0); // readable from the sofa
}
static std::string ali_empty(const LcUi&u,const LcStore&s,const LcInstance*i){
 if(u.serviceBusy)return "Loading...";
 if(u.listKind=="usb-browse")return u.usbPath.empty()?"No USB stick found. Plug one in, then choose Show USB sticks.":"Nothing here that can be used.";
 if(u.tab==2&&!(i&&ali_can_download_mods(*i)))return s.count?"Mod downloads only work for Minecraft 1.20.1 games. Make one with New Game, or open your game and use Add files from USB.":"Make a Minecraft 1.20.1 game first, with New Game.";
 if(u.tab==6)return u.listFailed?"The list could not be loaded. Press one of the buttons above to try again.":!u.query.empty()?"No version has that in its name. Try only the first numbers, like 1.16.":u.versionFilter?"Nothing here yet.":"No version is ready. Connect to the internet and come back.";
 if(u.listFailed)return "This could not be loaded. Choose another page and come back to try again.";
 if(u.tab==2||u.tab==3)return u.listKind.empty()?"Press Search to load the list.":"Nothing found. Try another word.";
 if(u.tab==9)return "No backups yet. To make one: open a game, Options for this game, Back up.";
 if(u.listKind.find("trash")!=std::string::npos)return "Nothing deleted.";
 if(u.tab==8){if(i&&!u.contentCategory&&ali_new_java(*i)&&!i->lastPlayed)return "Play this game once. Its mods show up here after that.";
  const char*none[]={"No mods in this game yet.","No data packs yet.","No texture packs yet.","No shaders yet.","No worlds yet. Play the game once to make one.","No logs yet.","No pictures yet."};return none[std::max(0,std::min(6,u.contentCategory))];}
 return "Nothing here yet.";
}
// Above the list of versions: what is shown, and whether new ones were looked for.
static std::string ali_versions_line(const LcUi&u){
 if(u.rows.empty())return "";const int n=std::max(u.totalResults,(int)u.rows.size());const std::string many=number(n);
 static const char*const one[]={" version works here."," release."," snapshot."," old version."};static const char*const all[]={" versions work here."," releases, the newest first."," snapshots: test versions of Minecraft."," old versions, from before Minecraft 1.0."};const int f=std::max(0,std::min(3,u.versionFilter));
 std::string s=!u.query.empty()?many+(n==1?" version":" versions")+" with \""+u.query+"\" in the name.":many+(n==1?one:all)[f];
 return s+(u.versionNews==1?" Looking for new ones...":u.versionNews==2?" The list is up to date.":u.versionNews==3?" No internet, so this is the saved list.":"");
}
void lc_draw(uint32_t*p,const unsigned char*f,LcUi&u,const LcStore&s,bool connected,bool busy){
 using orbiscraft::Rect;
 pix=p;font=f;auto targets=lc_targets(u,s);if(u.modal){ali_modal(u,s,targets);ali_guide(u,s);return;}
 rect(0,0,1280,720,BG);rect(0,0,220,670,SIDE);const LcInstance*i=s.count?&s.items[std::max(0,std::min(u.selected,s.count-1))]:nullptr;
 ali_art(p,ali_asset("creator.png"),14,22,56,56);text(80,24,"AliLauncher",1,WHITE,220);text(80,56,"by AliHashemYT",0,GREEN,218);
 text(20,612,connected?"Controller connected":"No controller found",0,connected?MUTED:RED,216);text(20,638,"Version 2.71",0,MUTED,216);
 ali_title(u,s,i);
 const bool page=ali_game_page(u,s),content=u.tab==8&&u.listKind=="content";
 if(page){
  coverArt(*i,ALI_X,112,352,235);ali_text_box({ALI_X,362,352,34},std::string("Minecraft ")+i->minecraft,1,WHITE,0);ali_text_box({ALI_X,398,352,28},ali_kind(*i),0,GREEN,0);
  ali_text_box({ALI_X,426,352,28},played(i->lastPlayed),0,MUTED,0);if(i->mods)ali_text_box({ALI_X,454,352,28},number(i->mods)+(i->mods==1?" mod":" mods"),0,MUTED,0);
  ali_wrap(ALI_X,492,352,4,ali_mods_note(*i),0,0xffffd58a,26);
 }
 if(u.listKind=="fm-browser")for(int pane=0;pane<2;pane++){
  auto box=ali_fm_pane_rect(pane);const bool here=pane==u.fmPane;roundbox(box.x,box.y,box.w,box.h,6,SIDE);if(here)frame(box.x,box.y,box.w,box.h,2,GREEN);ali_text_box({box.x+12,box.y,150,38},pane?"This game":"USB stick",1,here?GREEN:WHITE,0);
  std::string path=u.fmPath[pane];if(pane&&!u.fmRoot[1].empty()&&path.rfind(u.fmRoot[1],0)==0){path=path.substr(u.fmRoot[1].size());if(path.empty())path="/";}ali_text_box({box.x+170,box.y,box.w-180,38},path,0,MUTED,0);
  if(u.fmRows[pane].empty())ali_wrap(box.x+14,box.y+56,box.w-28,3,u.serviceBusy?"Loading...":pane?"This folder is empty.":"No USB stick found. Plug one in and choose Find USB again.",0,MUTED,28);
 }
 if(u.tab==6)ali_text_box({ALI_X,154,ALI_W,46},ali_versions_line(u),0,MUTED,2);
 // Every control is painted from the same list the buttons and the pointer use.
 for(const auto&t:targets){
  const Rect&r=t.rect;const bool on=ali_focused(u,t),off=t.flags&orbiscraft::Disabled;
  if(t.id==ALI_FM_PANE)continue;
  if(t.id==LC_BACK){roundbox(r.x,r.y,r.w,r.h,6,PANEL);ali_text_box(r,t.label,0,WHITE,6,true);continue;}
  if(t.id==LC_SEARCH){roundbox(r.x,r.y,r.w,r.h,6,PANEL);if(on)frame(r.x-3,r.y-3,r.w+6,r.h+6,3,GREEN);ali_text_box(r,u.query.empty()?(u.tab==3?"Search modpacks":"Search mods"):u.query,1,u.query.empty()?MUTED:WHITE,14);continue;}
  if(t.id==LC_NAV){
   const bool here=u.profile?t.value==0:(u.tab==t.value||((u.tab==9||u.tab==10)&&t.value==5)||(u.tab==6&&t.value==1));if(here||on)roundbox(r.x,r.y,r.w,r.h,8,on?FOCUS:RAISED);if(here)rect(r.x,r.y+10,4,r.h-20,GREEN);if(on)frame(r.x-2,r.y-2,r.w+4,r.h+4,3,GREEN);
   ali_text_box(r,t.label,1,here||on?WHITE:MUTED,16);if(t.value==4&&u.serviceBusy)roundbox(r.x+r.w-22,r.y+r.h/2-5,10,10,5,GREEN);continue;}
  if(t.id==LC_CARD){
   const auto&item=s.items[t.value];roundbox(r.x,r.y,r.w,r.h,8,on?FOCUS:PANEL);coverArt(item,r.x,r.y,r.w,136);if(on)frame(r.x-4,r.y-4,r.w+8,r.h+8,4,GREEN);
   ali_text_box({r.x,r.y+141,r.w,34},item.name,1,WHITE,12);ali_text_box({r.x,r.y+173,r.w-84,26},ali_kind(item),0,on?WHITE:GREEN,12);ali_text_box({r.x,r.y+200,r.w-84,26},played(item.lastPlayed),0,MUTED,12);continue;}
  if(t.id==LC_CREATE){
   roundbox(r.x,r.y,r.w,r.h,8,on?FOCUS:SIDE);const int o=on?4:0;frame(r.x-o,r.y-o,r.w+2*o,r.h+2*o,on?4:2,on?GREEN:RAISED);rect(r.x+r.w/2-26,r.y+74,52,6,GREEN);rect(r.x+r.w/2-3,r.y+51,6,52,GREEN);
   ali_text_box({r.x,r.y+130,r.w,34},t.label,1,WHITE,8,true);ali_text_box({r.x,r.y+166,r.w,26},t.hint,0,on?WHITE:MUTED,8,true);continue;}
  if(t.id==LC_RESULT&&u.tab==6){ // a version: its name, what it is and when it came out, and what it can do here
   const auto&row=u.rows[t.value];const uint32_t state=row.status=="ready"?GREEN:row.status=="try"?0xffffd58a:row.status=="check"?0xff8fb4ff:0xff66737a;roundbox(r.x,r.y,r.w,r.h,6,on?FOCUS:PANEL);if(on)frame(r.x-3,r.y-3,r.w+6,r.h+6,3,GREEN);rect(int(r.x)+8,int(r.y)+10,5,int(r.h)-20,state);
   const std::string name=row.title.empty()?row.id:row.title;ali_text_box({r.x+26,r.y+3,400,36},name,1,WHITE,0);const float end=r.x+r.w-168,from=r.x+26+std::max(190,std::min(400,ali_text_width(name,1))+24);
   ali_text_box({from,r.y+5,end-from,34},row.version+(row.filename.empty()?"":"  -  "+row.filename),0,on?WHITE:MUTED,0);ali_text_box({r.x+26,r.y+37,end-r.x-26,28},ali_plain(row.description),0,row.status=="no"?MUTED:state,0);continue;}
  if(t.id==LC_RESULT){
   const auto&row=u.rows[t.value];roundbox(r.x,r.y,r.w,r.h,6,on?FOCUS:PANEL);if(on)frame(r.x-3,r.y-3,r.w+6,r.h+6,3,GREEN);
   int tx=int(r.x)+16;if(!row.icon.empty()){const int size=int(r.h)-16;rect(r.x+10,r.y+8,size,size,RAISED);ali_art(p,row.icon,r.x+10,r.y+8,size,size);tx+=size+8;}
   int end=r.x+r.w-12;for(const auto&q:targets)if(q.value==t.value&&(q.id==LC_INSTALL||q.id==LC_UPDATE||q.id==LC_REMOVE||q.id==ALI_USB_EXPORT))end=std::min(end,int(q.rect.x)-12);
   const bool dimmed=content&&u.contentCategory<4&&!row.enabled;std::string sub=!row.description.empty()?row.description:!row.filename.empty()?row.filename:row.version;if(u.tab!=2&&u.tab!=3)sub=ali_plain(sub);if(dimmed)sub="Turned off. "+sub;
   const float mid=r.y+r.h/2;ali_text_box({float(tx),sub.empty()?r.y:mid-33,float(end-tx),sub.empty()?r.h:34},row.title.empty()?row.id:row.title,1,dimmed?MUTED:WHITE,0);if(!sub.empty())ali_text_box({float(tx),mid+3,float(end-tx),26},sub,0,MUTED,0);continue;}
  if(t.id==ALI_FM_ROW){
   const auto&row=u.fmRows[t.value/2048][t.value%2048];const bool folder=row.status.find("directory")!=std::string::npos||row.status.find("root")!=std::string::npos;roundbox(r.x,r.y,r.w,r.h,4,on?FOCUS:PANEL);if(on)frame(r.x-2,r.y-2,r.w+4,r.h+4,2,GREEN);
   if(folder){rect(r.x+36,r.y+11,10,4,0xffe8c06a);rect(r.x+36,r.y+14,22,14,0xffe8c06a);}ali_text_box({r.x+(folder?68.f:36.f),r.y,r.w-74,r.h},row.title==".. Parent folder"?"Go up one folder":row.title,0,WHITE,0);continue;}
  if(t.id==ALI_FM_CHECK){roundbox(r.x,r.y,r.w,r.h,4,t.label.empty()?RAISED:GREEN);if(!t.label.empty()){line(r.x+5,r.y+11,r.x+9,r.y+15,BG);line(r.x+9,r.y+15,r.x+16,r.y+6,BG);}continue;}
  const bool play=t.id==LC_PLAY||(page&&t.id==LC_PROFILE_ACTION&&t.value==0),big=page||(u.tab==1&&(t.id==LC_TEMPLATE||t.id==ALI_EVERY)&&r.h>60),menu=u.tab==5||u.tab==7||u.tab==1;
  const bool chosen=(t.id==ALI_VERSION_FILTER&&u.query.empty()&&u.versionFilter==t.value)||(t.id==ALI_VERSION_SEARCH&&!u.query.empty())||(t.id==ALI_CATEGORY&&u.contentCategory==t.value)||(t.id==ALI_DETAIL&&u.contentCategory==(t.value==1?5:6)),danger=u.tab==5&&t.id==LC_SETTING&&t.value==2;
  roundbox(r.x,r.y,r.w,r.h,6,off?0xff171d22:on?FOCUS:play?0xff0a6a5e:chosen?RAISED:t.id==ALI_OPTIONS?SIDE:PANEL);if(on)frame(r.x-3,r.y-3,r.w+6,r.h+6,3,GREEN);if(chosen)rect(r.x+6,r.y+r.h-4,r.w-12,4,GREEN);
  const uint32_t color=off?0xff66737a:danger?RED:WHITE;
  if(big){ali_text_box({r.x,r.y+r.h/2-31,r.w,34},t.label,1,color,18);ali_text_box({r.x,r.y+r.h/2+3,r.w,28},t.hint,ali_text_width(t.hint,1)+36<=r.w?1:0,on||play?WHITE:MUTED,18);}
  else if(menu){ali_text_box({r.x,r.y,430,r.h},t.label,1,color,18);ali_text_box({r.x+430,r.y,r.w-430,r.h},t.hint,0,on?WHITE:MUTED,10);}
  else ali_text_box(r,t.label,r.h>=40&&ali_text_width(t.label,1)+16<=r.w?1:0,color,6,true);
 }
 if(ali_list_page(u)&&u.rows.empty()){auto first=ali_row_rect(u,0);ali_wrap(ALI_X+8,first.y+20,ALI_W-16,3,ali_empty(u,s,i),1,MUTED,36);}
 if(u.tab==10&&u.listKind=="preview"&&!u.rows.empty()&&!u.rows[0].icon.empty()){rect(ALI_X,104,ALI_W,526,BG);ali_art(p,u.rows[0].icon,ALI_X+60,110,892,502);}
 if(u.tab==4){
  roundbox(ALI_X,124,ALI_W,240,10,PANEL);ali_text_box({ALI_X+20,140,ALI_W-40,40},u.serviceBusy?(u.serviceTitle.empty()?"Working...":u.serviceTitle):"Nothing is downloading",1,WHITE,0);
  ali_wrap(ALI_X+20,192,ALI_W-40,5,u.serviceMessage.empty()?(u.serviceBusy?"Starting":"Games, mods and modpacks you get show up here."):ali_plain(u.serviceMessage),0,MUTED,28);
 }
 if(u.tab==5&&!u.profile){ali_art(p,ali_asset("creator-qr.png"),ALI_X,500,112,112);text(ALI_X+130,512,"AliLauncher by AliHashemYT",1,WHITE);text(ALI_X+130,548,"Scan the code or visit youtube.com/@AliHashemYT",0,MUTED);}
 const std::string note=!u.message.empty()?ali_plain(u.message):u.serviceBusy&&u.tab!=4?ali_plain(u.serviceMessage):"";
 if(!note.empty()){roundbox(ALI_X,634,ALI_W,32,6,0xff16433e);ali_text_box({ALI_X,634,ALI_W,32},note,0,WHITE,12);}
 ali_guide(u,s);
 if(busy){
  rect(0,0,1280,720,BG);roundbox(240,220,800,271,14,PANEL);text(280,246,u.serviceTitle.empty()?"Copying your game":u.serviceTitle,2,WHITE,1020);
  text(280,318,number(u.copiedFiles)+" files done, "+number(u.copiedBytes/1048576)+" MB",1,GREEN);text(280,370,"This can take a minute or two. Please wait.",1,MUTED,1020);
 }
}
