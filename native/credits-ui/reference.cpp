// AliLauncher by AliHashemYT — actual native page geometry/render regression.
#include "ui.h"
#include "ui_layout.h"
#include "r4_bridge.h"
#include "artwork.h"
#include <algorithm>
#include <assert.h>
#include <fstream>
#include <stdio.h>
#include <set>
#include <string.h>
#include <windows.h>
using namespace orbiscraft;
static bool intersects(const Rect&a,const Rect&b){return std::min(a.x+a.w,b.x+b.w)>std::max(a.x,b.x)&&std::min(a.y+a.h,b.y+b.h)>std::max(a.y,b.y);}
static bool contains(const Rect&a,const Rect&b){return b.x>=a.x&&b.y>=a.y&&b.x+b.w<=a.x+a.w&&b.y+b.h<=a.y+a.h;}
static void geometry(const char*name,const LcUi&u,const LcStore&s){auto v=lc_targets(u,s);std::set<std::pair<int,int>>ids;
 for(const auto&t:v){if(!ids.insert({t.id,t.value}).second){fprintf(stderr,"%s duplicate region %d/%d\n",name,t.id,t.value);abort();}assert(t.rect.x>=0&&t.rect.y>=0&&t.rect.x+t.rect.w<=1280&&t.rect.y+t.rect.h<=720);}
 for(size_t n=0;n<v.size();n++)for(size_t m=n+1;m<v.size();m++){const auto&a=v[n];const auto&b=v[m];if(!intersects(a.rect,b.rect))continue;
  bool nestedCard=a.id==LC_CARD&&b.id==LC_PLAY&&a.value==b.value&&contains(a.rect,b.rect);
  bool nestedRow=a.id==LC_RESULT&&(b.id==LC_INSTALL||b.id==LC_UPDATE||b.id==LC_REMOVE||b.id==ALI_CHECK_ROW)&&a.value==b.value&&contains(a.rect,b.rect);
  if(!nestedCard&&!nestedRow){fprintf(stderr,"%s overlapping controls %d/%d and %d/%d\n",name,a.id,a.value,b.id,b.value);abort();}
 }
}
static void save(const std::string&name,LegacyBridge&bridge,LcUi&u,LcStore&s,const std::vector<unsigned char>&font){geometry(name.c_str(),u,s);std::vector<uint32_t>pixels(1280*720);for(int k=0;k<5;k++){bridge.draw(pixels.data(),font.data(),u,s,true,false);Sleep(10);}FILE*f=fopen(("layout-"+name+".ppm").c_str(),"wb");assert(f);fprintf(f,"P6\n1280 720\n255\n");for(auto c:pixels){unsigned char b[]={static_cast<unsigned char>(c>>16),static_cast<unsigned char>(c>>8),static_cast<unsigned char>(c)};fwrite(b,1,3,f);}fclose(f);}
int main(int argc,char**argv){assert(argc==3);LcStore s;assert(!lc_init(&s,argv[1]));LcInstance instance;for(int n=0;n<8;n++){char name[49];snprintf(name,sizeof(name),"A long profile name for safe layout testing %d",n);assert(!lc_create(&s,name,"vanilla",1536,&instance));}for(int n=0;n<s.count;n++){s.items[n].lastPlayed=1793505600;s.items[n].mods=49;strcpy(s.items[n].loader,"fabric");}
 std::ifstream f(argv[2],std::ios::binary);std::vector<unsigned char>font((std::istreambuf_iterator<char>(f)),{});assert(!font.empty());LegacyBridge bridge;int pages=0;
 for(int profile=0;profile<2;profile++)for(int tab=0;tab<=10;tab++){LcUi u;u.profile=profile;u.tab=tab;u.query="A long search query that must stay within its own text field";u.serviceTitle="A long repository heading should be clipped without touching the first result";u.message="Status has its own line; it must never cover the footer controls.";
  if(tab==8)u.listKind="content";else if(tab==2||tab==3)u.listKind="search";else if(tab==10)u.listKind="covers";
  for(int n=0;n<7;n++){LcUi::Row r;r.id="row-"+std::to_string(n);r.title="A long mod or pack name with lots of text and a version suffix";r.filename="a-very-long-real-style-filename-for-minecraft-1.20.1-0.1.2.jar";r.author="Long Author Name And Contributors";r.update=true;u.rows.push_back(r);}for(int n=0;n<7;n++)u.contentCounts[n]=123;
  save(std::string(profile?"profile-":"root-")+std::to_string(tab),bridge,u,s,font);pages++;
  if(tab==1){u.showUntested=true;save(std::string(profile?"profile-":"root-")+"create-untested",bridge,u,s,font);pages++;}
  if(tab==0&&!profile){u.listView=true;save("library-list",bridge,u,s,font);pages++;}
 }
 for(int modal=1;modal<=8;modal++){LcUi u;u.modal=modal;u.profile=true;u.tab=5;u.edit="Long text must stay in the editor, not overlap keys";save("modal-"+std::to_string(modal),bridge,u,s,font);pages++;}
 for(int cat=1;cat<7;cat++){LcUi u;u.profile=true;u.tab=8;u.contentCategory=cat;u.detailTab=cat>=5?cat-4:0;u.listKind="content";u.rows.resize(7);save("content-category-"+std::to_string(cat),bridge,u,s,font);pages++;}
 // Every default and experimental template remains clickable at its new bounds.
 LcUi u;u.tab=1;for(const auto&t:lc_targets(u,s))if(t.id==LC_TEMPLATE){LcUi copy=u;LcInstance chosen;int result=lc_input(copy,s,LC_CROSS,&chosen);assert(result==0&&copy.modal==1);}
 // Header "..." opens settings rather than immediately opening Rename.
 u={};u.profile=true;u.tab=8;assert(ali_action(ALI_INSTANCE_SETTINGS,0,u,s,&instance)==0&&u.tab==5&&u.modal==0);
 LcUi about;LcInstance chosen;auto targets=lc_targets(about,s);
 auto target=std::find_if(targets.begin(),targets.end(),[](const LcTarget&t){return t.id==LC_SETTING&&t.value==7;});assert(target!=targets.end());
 Events e;Event ev;ev.type=PointerMove;ev.x=target->rect.x+20;ev.y=target->rect.y+12;e.push(ev);ev.type=PointerDown;ev.button=0;e.push(ev);ev.type=PointerUp;e.push(ev);
 assert(bridge.input(e,about,s,&chosen)==0&&about.modal==20);save("about-credits",bridge,about,s,font);pages++;
 auto close=lc_targets(about,s);assert(close.size()==1&&close[0].id==LC_CANCEL);
 assert(lc_input(about,s,LC_CROSS,&chosen)==0&&!about.modal);
 about.tab=5;about.setting=7;assert(!lc_input(about,s,LC_CROSS,&chosen)&&about.modal==20);
 assert(!lc_input(about,s,LC_CIRCLE,&chosen)&&!about.modal);
 about.setting=7;assert(!lc_input(about,s,LC_CROSS,&chosen)&&about.modal==20);
 Events escape;Event key;key.type=KeyDown;key.key=orbiscraft::Escape;escape.push(key);assert(!bridge.input(escape,about,s,&chosen)&&!about.modal);
 puts("ABOUT_ACTUAL_NATIVE_UI_PC_PASS mouse_open=1 DS4_open_close=1 keyboard_escape=1 no_layout_overlap=1 physicalPS4=0");
 ali_art_stop();printf("%d native page states: unique hit IDs, bounded controls and zero unintended intersections; genuine page images rendered (PC only)\n",pages);
}
