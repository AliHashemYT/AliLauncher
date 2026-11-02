static std::string cover(const LcInstance&i,bool custom=true){if(custom&&i.cover[0])return i.cover;int n=i.coverBuiltin;if(n<0){unsigned seed=2166136261U;for(const char*c=i.id;*c;c++)seed=(seed^(unsigned char)*c)*16777619U;n=seed%5;if((i.mods==49&&!strcmp(i.loader,"fabric"))||strstr(i.preset,"fabul")||strstr(i.preset,"standard")||strstr(i.preset,"fo")||!strcmp(i.id,"i-bench204-fo"))n=0;}return ali_asset(("cover-"+std::to_string(n%6)+".png").c_str());}
static void coverArt(const LcInstance&i,int x,int y,int w,int h){ali_art(pix,cover(i,false),x,y,w,h);if(i.cover[0])ali_art(pix,cover(i),x,y,w,h);}
static std::string played(int64_t when){if(!when)return "Not played yet";time_t t=(time_t)when;tm*date=localtime(&t);char out[40];if(!date)return "Last played recorded";strftime(out,sizeof(out),"Last played %d %b %Y",date);return out;}
void lc_draw(uint32_t*p,const unsigned char*f,LcUi&u,const LcStore&s,bool connected,bool busy){
 pix=p;font=f;rect(0,0,1280,720,BG);rect(0,0,194,720,0xff10171e);rect(194,0,1,720,0xff2c3842);rect(1010,0,270,720,0xff11171c);
 ali_art(p,ali_asset("creator.png"),20,23,43,43);text(73,24,"AliLauncher",0,WHITE,190);text(20,82,"by AliHashemYT",0,GREEN,188);text(20,119,"MINECRAFT JAVA",0,MUTED,188);
 auto targets=lc_targets(u,s);const LcInstance*i=s.count?&s.items[std::max(0,std::min(u.selected,s.count-1))]:nullptr;
 // Creator panel contains original owner artwork, never advertising or CurseForge art.
 ali_art(p,ali_asset("creator.png"),1030,24,228,228);text(1030,271,"Built for your PS4.",0,WHITE,1260);text(1030,303,"by AliHashemYT",1,GREEN,1260);
 text(1030,351,"Subscribe to",0,MUTED,1260);text(1030,378,"AliHashemYT",1,WHITE,1260);ali_art(p,ali_asset("creator-qr.png"),1069,426,150,150);
 text(1028,601,"youtube.com/",0,MUTED,1260);text(1028,626,"@AliHashemYT",0,GREEN,1260);text(1028,677,"Native PS4 / 2.29",0,MUTED,1260);
 if(u.tab==0&&!u.profile){text(204,94,"My Instances",1);text(391,99,"Discover",0,MUTED);text(512,99,"Browse",0,MUTED);rect(204,129,146,3,GREEN);}
 if(u.profile&&i){coverArt(*i,204,130,104,104);text(326,134,i->name,1,WHITE,789);text(326,171,std::string(i->minecraft)+" / "+i->loader+" / "+number(i->heap)+" MiB",0,MUTED,790);text(544,203,played(i->lastPlayed),0,MUTED,790);}
 if(u.tab==0&&!u.profile){auto items=ali_library(u,s);int at=0;for(int n=0;n<(int)items.size();n++)if(items[n]==u.selected)at=n;int capacity=u.listView?7:6,start=at/capacity*capacity;
  for(int n=0;n<capacity&&start+n<(int)items.size();n++){const auto&item=s.items[items[start+n]];auto r=u.listView?orbiscraft::Rect{204,202.f+n*60,788,54}:lc_card_rect(n);roundbox(r.x,r.y,r.w,r.h,7,PANEL);
   if(u.listView){coverArt(item,r.x+3,r.y+3,48,48);text(r.x+62,r.y+2,item.name,0,WHITE,r.x+r.w-85);text(r.x+62,r.y+27,std::string(item.minecraft)+" / "+item.loader+" / "+number(item.mods)+" mods",0,MUTED,r.x+r.w-85);}
   else{coverArt(item,r.x,r.y,r.w,114);rect(r.x+8,r.y+8,92,24,0xff1b2530);text(r.x+14,r.y+8,item.minecraft,0,WHITE,r.x+100);rect(r.x+8,r.y+84,r.w-16,23,0xff10171e);text(r.x+14,r.y+84,item.compatibility,0,GREEN,r.x+r.w-12);text(r.x+12,r.y+119,item.name,0,WHITE,r.x+r.w-9);text(r.x+12,r.y+144,std::string(item.loader)+" / "+number(item.mods)+" mods",0,MUTED,r.x+r.w-9);text(r.x+12,r.y+169,played(item.lastPlayed),0,MUTED,r.x+r.w-10);text(r.x+12,r.y+194,number(item.heap)+" MiB",0,GREEN,r.x+164);}
  }if(items.empty()){text(228,256,"No matching instances",1);text(228,310,"Clear search/filter or create an isolated instance.",0,MUTED,978);}
 }
 if(u.tab==1){text(204,103,"Create an instance",1);text(204,147,"PS4-tested presets first. User-added mods need separate validation.",0,MUTED,992);}
 // Paint genuine interactive regions above covers; card backgrounds were already drawn.
 for(const auto&t:targets){auto r=t.rect;bool active=selectedTarget(t,u);if(t.id==LC_CARD||t.id==ALI_COVER)continue;uint32_t color=active?0xff30404c:PANEL;if(t.id==LC_PLAY||(t.id==LC_PROFILE_ACTION&&t.value==0)||t.id==LC_INSTALL||t.id==LC_CREATE||t.id==LC_ACCEPT)color=GREEN;if(t.flags&orbiscraft::Disabled)color=0xff2a3235;
  if(t.id==LC_NAV)color=(u.tab==t.value&&!u.profile)?0xff2a3844:0xff10171e;roundbox(r.x,r.y,r.w,r.h,5,color);if(active){rect(r.x,r.y+r.h-2,r.w,2,GREEN);}if(!t.label.empty())text(r.x+10,r.y+5,t.label,0,color==GREEN?BG:WHITE,r.x+r.w-6);
 }
 if(u.tab==0&&!u.profile){const auto items=ali_library(u,s);text(307,661,number(items.size())+" instances / "+(u.listView?"List":"Grid"),0,MUTED,655);}
 if(u.tab==1){const char*names[]={"Vanilla 1.20.1","Fabulously Optimized + Controlify 1.20.1","Fabric Custom 1.20.1","Vanilla 1.8.9","Forge 1.8.9 (untested template)","Forge + OptiFine 1.8.9","Forge Custom 1.8.9 (untested mods)","OptiFine + Joypad 1.8.9 (experimental controls)"};auto kinds=ali_templates(u);for(int n=0;n<(int)kinds.size();n++){int k=kinds[n];text(219,196+n*49,names[k],0,WHITE,970);} }
 bool content=u.tab==8&&u.listKind=="content";
 if(u.tab==2||u.tab==3||u.tab==6||u.tab==8||u.tab==9||u.tab==10){
  if(!u.profile||u.tab!=8){text(204,u.profile?249:103,u.tab==10?(u.listKind=="covers"?"Choose an instance cover":u.listKind.find("trash")!=std::string::npos?"Recoverable Trash":u.listKind=="content-import"?"Import content":"Preview"):title(u.tab),1);text(204,u.profile?283:147,u.serviceBusy?"Loading repository / instance data...":u.serviceTitle,0,MUTED,992);}
  int count=content?4:5;int start=u.row/count*count;if(content){text(262,366,"Name / file",0,MUTED,620);if(u.contentCategory==0)text(633,366,"Author",0,MUTED,773);text(851,366,u.contentCategory<4?"Active":"",0,MUTED,925);}
  for(int n=0;n<count&&start+n<(int)u.rows.size();n++){const auto&r=u.rows[start+n];auto box=lc_result_rect(n);if(content)box.y+=90;int x=box.x+(content&&u.contentCategory==0?28:8),y=box.y;
   rect(x+3,y+7,42,42,0xff243b3b);rect(x+13,y+16,23,7,GREEN);rect(x+13,y+23,23,19,0xff276356);ali_art(p,r.icon,x+3,y+7,42,42);int tx=x+55;int end=content?774:((u.tab==2||u.tab==3)&&u.listKind=="search"?890:980);
   text(tx,y+3,r.title.empty()?r.id:r.title,0,WHITE,end);std::string sub=!r.filename.empty()?r.filename:!r.description.empty()?r.description:r.version;text(tx,y+28,sub,0,MUTED,content?626:end);
   if(content&&!r.author.empty())text(633,y+28,r.author,0,MUTED,773);
  }if(u.rows.empty()&&!u.serviceBusy)text(222,content?404:350,"No items here yet.",0,MUTED,980);
  if(u.tab==10&&u.listKind=="preview"&&!u.rows.empty()&&!u.rows[0].icon.empty()){rect(204,294,788,348,BG);ali_art(p,u.rows[0].icon,232,303,728,335);}
 }
 if(u.tab==5){text(204,102,"Instance & launcher settings",1);const char* labels[]={"Memory: toggle 1536 / 2048 MiB (keep native/GPU headroom)","Rename selected instance","Move selected instance to recoverable Trash","Repair official game files (worlds preserved)","Sign Out / Switch Account","Remember account securely","Quit AliLauncher"};for(int n=0;n<7;n++)text(218,275+n*45,labels[n],0,WHITE,980);}
 if(u.tab==7){text(204,102,"Account",1);const char*labels[]={"Sign in / refresh account","OrbisCraft public application ID","Registered application name","Private development registration","Override client ID","Override application name","Choose configured provider","Sign out","Network diagnostics"};for(int n=0;n<9;n++)text(218,182+n*48,labels[n],0,WHITE,980);}
 if(u.tab==4){text(204,103,"Downloads",1);for(int n=0;n<5&&n*75<(int)u.serviceMessage.size();n++)text(218,225+n*27,u.serviceMessage.substr(n*75,75),0,MUTED,980);}
 // Text search uses the same physical keyboard editor and native hit rectangle.
 text(216,38,u.query.empty()?"Search instances, mods or content...":u.query,0,u.query.empty()?MUTED:WHITE,872);
 text(20,534,connected?"DS4 connected":"USB input ready",0,MUTED,188);text(20,571,"Tap / press: click",0,MUTED,188);text(20,598,"2 fingers: scroll",0,MUTED,188);button(29,640,0,GREEN);text(45,627,"Select",0,MUTED,102);button(117,640,1,GREEN);text(132,627,"Back",0,MUTED,190);text(20,664,"AliHashemYT",0,GREEN,188);
 if(!u.message.empty()){rect(204,690,788,25,0xff202930);text(212,690,u.message,0,WHITE,989);}
 if(u.modal){rect(280,145,950,490,0xff10171e);text(321,169,u.modal==8?"Group name for selected instance":u.modal==7?"Exit AliLauncher?":u.modal==3?"Move instance to Trash?":u.modal==5?"Search":u.modal==4?"Rename instance":"Name your instance",1);
  for(const auto&t:targets){auto r=t.rect;roundbox(r.x,r.y,r.w,r.h,6,t.id==LC_ACCEPT||t.id==LC_DELETE?GREEN:PANEL);if(!t.label.empty())text(r.x+12,r.y+7,t.label,t.id==LC_KEY?1:0,t.id==LC_ACCEPT||t.id==LC_DELETE?BG:WHITE,r.x+r.w-6);}if(u.modal==3||u.modal==7)text(321,282,"Worlds and account settings remain preserved.",0,MUTED,1180);else text(339,233,u.edit,1,WHITE,1180);
 }
 if(busy){roundbox(250,230,735,280,12,PANEL);text(280,259,u.serviceTitle.empty()?"Preparing instance safely":u.serviceTitle,1);text(280,330,number(u.copiedFiles)+" files / "+number(u.copiedBytes/1048576)+" MiB",1,GREEN);text(280,420,"Existing worlds remain untouched.",0,MUTED,960);}
}
