#include "store.h"
#include "ui.h"
#include "ui_layout.h"
#include "r4_bridge.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <fstream>
#include <fcntl.h>
using namespace orbiscraft;
static int click(LegacyBridge&bridge,LcUi&u,LcStore&s,LcInstance&chosen,int id,int value=0){
 auto targets=lc_targets(u,s);bool found=false;Rect r;
 for(const auto&t:targets)if(t.id==id&&t.value==value){r=t.rect;found=true;assert(!(t.flags&Disabled));break;}
 assert(found);Events e;Event v;v.type=PointerMove;v.x=r.x+r.w/2;v.y=r.y+r.h/2;e.push(v);v.type=PointerDown;v.button=0;e.push(v);v.type=PointerUp;e.push(v);return bridge.input(e,u,s,&chosen);
}
static void typing(LegacyBridge&bridge,LcUi&u,LcStore&s,LcInstance&chosen,const char*text){Events e;for(const char*p=text;*p;p++){Event v;v.type=Text;v.codepoint=*p;e.push(v);}bridge.input(e,u,s,&chosen);}
static void key(LegacyBridge&bridge,LcUi&u,LcStore&s,LcInstance&chosen,int key){Events e;Event v;v.type=KeyDown;v.key=key;e.push(v);bridge.input(e,u,s,&chosen);}
static void image(const char*name,LegacyBridge&bridge,LcUi&u,LcStore&s,const std::vector<unsigned char>&font){std::vector<uint32_t>pixels(1280*720);bridge.draw(pixels.data(),font.data(),u,s,true,false);FILE*f=fopen(name,"wb");assert(f);fprintf(f,"P6\n1280 720\n255\n");for(auto p:pixels){unsigned char rgb[]={static_cast<unsigned char>(p>>16),static_cast<unsigned char>(p>>8),static_cast<unsigned char>(p)};fwrite(rgb,1,3,f);}fclose(f);}
int main(int argc,char**argv){
 _set_fmode(_O_BINARY);assert(argc==3);LcStore s;assert(!lc_init(&s,argv[1]));LcInstance old,copy,chosen;
 assert(!lc_create(&s,"Existing world - preserved","vanilla",1536,&old));
 {std::ofstream f(std::string(s.root)+"/instances/"+old.id+"/game/saves/keep.txt");f<<"original world sentinel";}
 assert(!lc_seed_optimized(&s));assert(s.count==2);assert(!strcmp(s.items[0].name,"Fabulously Optimized 5.2.8"));assert(s.items[0].mods==49&&s.items[0].heap==2048);assert(!lc_seed_optimized(&s)&&s.count==2);
 assert(!lc_clone(&s,&old,"Working copy",&copy,nullptr));assert(!lc_trash(&s,&copy));assert(!lc_restore(&s,copy.id));
 std::ifstream sentinel(std::string(s.root)+"/instances/"+old.id+"/game/saves/keep.txt");std::string text;getline(sentinel,text);assert(text=="original world sentinel");
 for(int n=0;n<5;n++){char name[40];snprintf(name,sizeof(name),"Vanilla profile %d",n+1);{int code=lc_create(&s,name,"vanilla",1536,&copy);if(code)fprintf(stderr,"Create failed code=%d error=%s name=%s\n",code,s.error,name);assert(!code);}}
 LcUi u;assert(u.createKind==1);LegacyBridge bridge;std::ifstream file(argv[2],std::ios::binary);std::vector<unsigned char>font((std::istreambuf_iterator<char>(file)),{});assert(!font.empty());image("library.ppm",bridge,u,s,font);{std::vector<uint32_t>p(1280*720);lc_draw_loading(p.data(),font.data(),1,5,37000000,13000000);FILE*f=fopen("loading.ppm","wb");assert(f);fprintf(f,"P6\n1280 720\n255\n");for(auto v:p){unsigned char b[]={static_cast<unsigned char>(v>>16),static_cast<unsigned char>(v>>8),static_cast<unsigned char>(v)};fwrite(b,1,3,f);}fclose(f);}
 // Visible card opens a profile; it never accidentally launches its world.
 assert(click(bridge,u,s,chosen,LC_CARD,0)==0&&u.profile&&u.tab==0);image("profile.ppm",bridge,u,s,font);
 click(bridge,u,s,chosen,LC_PROFILE_ACTION,2);assert(u.tab==2&&u.requestAction=="modrinth.search"&&u.request.find(s.items[0].id)!=std::string::npos==false);u.request.clear();
 click(bridge,u,s,chosen,LC_SEARCH,u.tab);typing(bridge,u,s,chosen,"FerriteCore");key(bridge,u,s,chosen,Enter);assert(u.query=="FerriteCore"&&u.request.find("FerriteCore")!=std::string::npos);u.request.clear();
 u.rows={{"uXXizFIs","FerriteCore","Reduce memory use","Experimental","Fabric1.20.1","",true}};u.listKind="search";u.totalResults=40;
 image("browse.ppm",bridge,u,s,font);click(bridge,u,s,chosen,LC_INSTALL,0);assert(u.requestAction=="mods.installRecommended"&&u.request.find(s.items[u.selected].id)!=std::string::npos);u.request.clear();
 u.serviceBusy=true;auto targets=lc_targets(u,s);bool disabled=false;for(auto&t:targets)if(t.id==LC_INSTALL)disabled=t.flags&Disabled;assert(disabled);u.serviceBusy=false;
 click(bridge,u,s,chosen,LC_PROFILE_ACTION,1);assert(u.tab==8&&u.requestAction=="mods.list");u.request.clear();u.listKind="installed";u.rows={{"uXXizFIs","FerriteCore","Memory optimization","Experimental","6.0.0","",true}};image("content.ppm",bridge,u,s,font);
 click(bridge,u,s,chosen,LC_INSTALL,0);assert(u.requestAction=="mods.toggle"&&u.request.find("false")!=std::string::npos);u.request.clear();click(bridge,u,s,chosen,LC_UPDATE,0);assert(u.requestAction=="mods.update");u.request.clear();click(bridge,u,s,chosen,LC_REMOVE,0);assert(u.requestAction=="mods.uninstall");u.request.clear();
 click(bridge,u,s,chosen,LC_PROFILE_ACTION,3);assert(u.tab==5);
 click(bridge,u,s,chosen,LC_SETTING,1);assert(u.modal==4);click(bridge,u,s,chosen,LC_NAME);Event select;select.type=KeyDown;select.key=4;select.modifiers=0x11;Events events;events.push(select);bridge.input(events,u,s,&chosen);typing(bridge,u,s,chosen,"Renamed Pack");key(bridge,u,s,chosen,Enter);assert(!u.modal&&!strcmp(s.items[0].name,"Renamed Pack"));
 // Controller navigation has explicit focus and no Options-to-exit surprise.
 u={};lc_input(u,s,LC_CROSS,&chosen);assert(u.profile);lc_input(u,s,LC_R1,&chosen);assert(u.toolbarFocus);lc_input(u,s,LC_RIGHT,&chosen);lc_input(u,s,LC_RIGHT,&chosen);lc_input(u,s,LC_CROSS,&chosen);assert(u.tab==2&&!u.toolbarFocus);
 lc_input(u,s,LC_OPTIONS,&chosen);assert(u.tab==5);u.setting=6;assert(lc_input(u,s,LC_CROSS,&chosen)==0&&u.modal==7);assert(lc_input(u,s,LC_CIRCLE,&chosen)==0&&!u.modal);
 lc_input(u,s,LC_L1,&chosen);assert(u.navFocus);u.navIndex=0;lc_input(u,s,LC_CROSS,&chosen);assert(u.tab==0&&!u.profile);click(bridge,u,s,chosen,LC_PAGE,1);assert(u.selected==6);
 click(bridge,u,s,chosen,LC_CREATE);assert(u.tab==1);click(bridge,u,s,chosen,LC_TEMPLATE,0);assert(u.modal==1);key(bridge,u,s,chosen,orbiscraft::Escape);assert(!u.modal);
 // Play always retains installed mods. Settings no longer expose recovery mode.
 for(const auto&target:lc_targets(u,s))assert(target.label.find("Safe Mode")==std::string::npos);
 // Actual Vanilla Play transaction and lock are exercised (host OS boundary only).
 lc_navigate(u,s,0);for(int n=0;n<s.count;n++)if(!strcmp(s.items[n].id,old.id))u.selected=n;
 assert(click(bridge,u,s,chosen,LC_PLAY,u.selected)==1&&!strcmp(chosen.id,old.id));assert(!lc_release(&s));
 // Old recovery choices cannot silently empty this real pack's mods directory.
 assert(!lc_select(&s,&s.items[0],1));assert(!lc_release(&s));
 {std::ifstream selected(std::string(s.root)+"/selected.ini");std::string body((std::istreambuf_iterator<char>(selected)),{});assert(body.find("safe=0\n")!=std::string::npos);}
 u={};assert(click(bridge,u,s,chosen,LC_PLAY,0)==1&&chosen.mods==49);assert(!lc_release(&s));
 puts("UI_NATIVE_ACTIONS_PASS FO49_default=true worldsPreserved=true cardProfile=true clickPlay=true controllerFocus=true searchTyping=true installToggleUpdateRemove=true modalEdit=true sixCardPaging=true optionsSafe=true physicalPS4=false");
}
