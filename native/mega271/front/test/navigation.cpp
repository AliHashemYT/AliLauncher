// AliLauncher — created and maintained by AliHashemYT.
// 2.71: drives the real native UI with DualShock buttons. Only the disk/store boundary is inert.
#include "ui.h"
#include "ui_layout.h"
#include "r4_bridge.h"
#include "artwork.h"
#include "font.h"
#include <algorithm>
#include <functional>
#include <map>
#include <random>
#include <set>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
using namespace orbiscraft;
static long checked=0;static std::string where;
#define CHECK(x) do {++checked;if(!(x)){fprintf(stderr,"line %d [%s]: %s\n",__LINE__,where.c_str(),#x);exit(1);}}while(0)
static int trashed=0,selects=0;
int lc_init(LcStore*,const char*){return 0;} int lc_reload(LcStore*){return 0;}
int lc_rename(LcStore*s,const LcInstance*i,const char*n){for(int k=0;k<s->count;k++)if(!strcmp(s->items[k].id,i->id))snprintf(s->items[k].name,sizeof(s->items[k].name),"%s",n);return 0;}
int lc_memory(LcStore*,const LcInstance*,int){return 0;}
int lc_trash(LcStore*s,const LcInstance*i){trashed++;int k=int(i-s->items);for(;k+1<s->count;k++)s->items[k]=s->items[k+1];s->count--;return 0;}
int lc_select(LcStore*,const LcInstance*,int){selects++;return 0;}
int lc_create_template(LcStore*,const char*,int,LcInstance*,void(*)(uint64_t,uint64_t),const char*){CHECK(false);return 0;} // the UI must leave this to the worker
int lc_version(LcStore*,const LcInstance*,const char*,const char*,const char*){return 0;}
void lc_account_load(LcUi&,const LcStore&){}int lc_account_save(LcUi&,const LcStore&){return 0;}
int lc_account_signout(const LcStore&){return 1;}int lc_account_storage(const LcStore&,bool){return 0;}
void ali_art(uint32_t*,const std::string&,int,int,int,int){}void ali_art_stop(){}std::string ali_asset(const char*n){return n;}

static void game(LcStore&s,const char*name,const char*mc,const char*loader,const char*preset){auto&i=s.items[s.count];i={};snprintf(i.id,sizeof(i.id),"i-%d",s.count);strcpy(i.name,name);strcpy(i.minecraft,mc);strcpy(i.loader,loader);strcpy(i.preset,preset);i.heap=1536;i.coverBuiltin=-1;i.ready=1;i.route=!strcmp(mc,"26.4")?25:!strcmp(mc,"26.3")?263:0;i.fabric=i.route==25;i.modsMode=i.fabric?LC_MODS_AUTO:LC_MODS_NONE;strcpy(i.gameMode,"auto");strcpy(i.compatibility,"experimental");s.count++;}
static LcUi::Row row(int n,const char*status){LcUi::Row r;r.id="id-"+std::to_string(n);r.title="Item "+std::to_string(n);r.filename="item.jar";r.path="/mnt/usb0/"+r.id;r.status=status;r.update=n%3==0;r.enabled=n%2==0;return r;}
static void fill(LcUi&u,int n,const char*status="file"){u.rows.clear();for(int k=0;k<n;k++)u.rows.push_back(row(k,status));}

// Rows as the catalog job gives them.
static void versions(LcUi&u,int n){static const char*const what[]={"ready","try","check","no"};u.rows.clear();for(int k=0;k<n;k++){LcUi::Row r;r.id=r.title="1."+std::to_string(k);r.version=k%2?"Snapshot":"Release";r.filename="8 Dec 2026";r.description="A plain sentence";r.status=what[k%4];u.rows.push_back(r);}}

static bool overlap(const Rect&a,const Rect&b){return std::min(a.x+a.w,b.x+b.w)>std::max(a.x,b.x)&&std::min(a.y+a.h,b.y+b.h)>std::max(a.y,b.y);}
static bool inside(const Rect&a,const Rect&b){return b.x>=a.x&&b.y>=a.y&&b.x+b.w<=a.x+a.w&&b.y+b.h<=a.y+a.h;}
static void geometry(const LcUi&u,const LcStore&s){
 auto all=lc_targets(u,s);std::set<std::pair<int,int>> ids;CHECK(all.size()<=160);
 for(const auto&t:all){CHECK(ids.insert({t.id,t.value}).second);CHECK(t.rect.w>0&&t.rect.h>0&&t.rect.x>=0&&t.rect.y>=0&&t.rect.x+t.rect.w<=1280&&t.rect.y+t.rect.h<=670);}
 for(size_t i=0;i<all.size();i++)for(size_t j=i+1;j<all.size();j++){const auto&a=all[i];const auto&b=all[j];if(!overlap(a.rect,b.rect))continue;
  const bool card=a.id==LC_CARD&&(b.id==LC_PLAY||b.id==ALI_OPTIONS),list=a.id==LC_RESULT&&(b.id==LC_INSTALL||b.id==LC_UPDATE||b.id==LC_REMOVE||b.id==ALI_USB_EXPORT),file=a.id==ALI_FM_ROW&&b.id==ALI_FM_CHECK;
  if(!((card||list||file)&&a.value==b.value&&inside(a.rect,b.rect)))fprintf(stderr,"overlap %d/%d and %d/%d\n",a.id,a.value,b.id,b.value);
  CHECK((card||list||file)&&a.value==b.value&&inside(a.rect,b.rect));}
}
static const unsigned char*font;static std::vector<uint32_t> pixels(1280*720);
static bool focusable(const LcUi&u,const LcStore&s){for(const auto&t:lc_targets(u,s))if(t.id==u.focusId&&t.value==u.focusValue)return (t.flags&Focusable)&&!(t.flags&Disabled);return false;}
// Starting from the first focus of a page, the D-pad alone must reach every control of that page.
static void reach(LcUi start,LcStore s,bool flipsPages=false){
 geometry(start,s);LegacyBridge b;b.draw(pixels.data(),font,start,s,true,false,true);CHECK(focusable(start,s));
 std::map<std::string,LcUi> seen;std::vector<LcUi> todo{start};std::set<std::pair<int,int>> found;
 auto key=[](const LcUi&u){return std::to_string(u.focusId)+"/"+std::to_string(u.focusValue)+"/"+std::to_string(u.row)+"/"+std::to_string(u.selected)+"/"+std::to_string(u.fmIndex[0])+"/"+std::to_string(u.fmIndex[1]);};
 seen[key(start)]=start;
 while(!todo.empty()&&seen.size()<6000){LcUi u=todo.back();todo.pop_back();found.insert({u.focusId,u.focusValue});if(!focusable(u,s))fprintf(stderr,"focus %d/%d tab %d row %d of %d\n",u.focusId,u.focusValue,u.tab,u.row,(int)u.rows.size());CHECK(focusable(u,s));
  for(uint32_t d:{LC_UP,LC_DOWN,LC_LEFT,LC_RIGHT}){LcUi v=u;LegacyBridge q;LcInstance out={};CHECK(!q.pad(d,v,s,&out));CHECK(v.tab==u.tab&&v.modal==u.modal&&v.profile==u.profile);if(!flipsPages)CHECK(v.request==u.request);else q.draw(pixels.data(),font,v,s,true,false,true);if(seen.emplace(key(v),v).second)todo.push_back(v);}}
 for(const auto&t:lc_targets(start,s))if((t.flags&Focusable)&&!(t.flags&Disabled)){if(!found.count({t.id,t.value}))fprintf(stderr,"cannot reach %d/%d '%s'\n",t.id,t.value,t.label.c_str());CHECK(found.count({t.id,t.value}));}
}
static int press(LegacyBridge&b,uint32_t k,LcUi&u,LcStore&s,LcInstance&o){b.draw(pixels.data(),font,u,s,true,false,true);int c=b.pad(k,u,s,&o);b.draw(pixels.data(),font,u,s,true,false,true);if(!focusable(u,s)&&!(u.modal&&u.focusId==LC_NAME))fprintf(stderr,"key %u tab %d modal %d %s focus %d/%d row %d of %d\n",k,u.tab,u.modal,u.listKind.c_str(),u.focusId,u.focusValue,u.row,(int)u.rows.size());CHECK(focusable(u,s)||(u.modal&&u.focusId==LC_NAME));return c;}
static bool clickOn(LegacyBridge&b,LcUi&u,LcStore&s,LcInstance&o,int id,int value,int&code,Device device=Mouse){
 for(const auto&t:lc_targets(u,s))if(t.id==id&&t.value==value){Events e;Event a;a.device=device;a.x=t.rect.x+t.rect.w/2;a.y=t.rect.y+t.rect.h/2;a.type=PointerMove;e.push(a);a.type=PointerDown;a.button=0;e.push(a);a.type=PointerUp;e.push(a);code=b.input(e,u,s,&o);return true;}return false;
}

int main(int argc,char**argv){
 CHECK(argc==2);FILE*f=fopen(argv[1],"rb");CHECK(f);static std::vector<unsigned char> bytes(LC_FONT_BYTES);CHECK(fread(bytes.data(),1,bytes.size(),f)==bytes.size());fclose(f);font=bytes.data();
 LcStore none={},s={};game(s,"Minecraft 26.4","26.4","vanilla","vanilla");game(s,"Minecraft 1.20.1","1.20.1","fabric","modpack");game(s,"Minecraft 1.8.9","1.8.9","forge","optimized");
 LcStore many=s;for(int n=0;n<9;n++)game(many,("Extra "+std::to_string(n)).c_str(),"1.20.1","vanilla","vanilla");LcInstance o={};

 // Every page, every control.
 int pages=0;auto page=[&](const char*name,const LcStore&t,std::function<void(LcUi&)> set,bool flips=false){where=name;LcUi u;set(u);reach(u,t,flips);pages++;};
 page("home empty",none,[](LcUi&){});page("home",s,[](LcUi&){});page("home two pages",many,[](LcUi&){});
 for(int g=0;g<3;g++){page("game",s,[=](LcUi&u){u.profile=true;u.selected=g;});page("game options",s,[=](LcUi&u){u.profile=true;u.selected=g;u.tab=5;});}
 // 2.71: games of the version list: smooth ones, ones whose mods are not out yet, and plain ones.
 LcStore v={};for(const char*mc:{"1.19.4","26.5","1.16.5","26.4.1-rc-3","1.21.11"})game(v,(std::string("Minecraft ")+mc).c_str(),mc,"vanilla","vanilla");
 for(int n=0;n<v.count;n++){auto&i=v.items[n];i.route=strncmp(i.minecraft,"26",2)?17:25;i.fabric=n!=2;i.modsMode=n==0?LC_MODS_AUTO:n==1?LC_MODS_KEEP:n==3?LC_MODS_AUTO:LC_MODS_NONE;strcpy(i.modsMissing,n==3?"sodium,controller":n==0?"controller":"");i.heap=n!=1&&n!=3?2048:1536;}
 for(int g=0;g<v.count;g++){page("version game",v,[=](LcUi&u){u.profile=true;u.selected=g;});page("version game options",v,[=](LcUi&u){u.profile=true;u.selected=g;u.tab=5;});page("version game mods",v,[=](LcUi&u){u.profile=true;u.tab=8;u.selected=g;u.listKind="content";fill(u,3);});}
 page("version games",v,[](LcUi&){});
 for(int f=0;f<4;f++)for(int n:{0,1,5,6,23})page("every version",s,[=](LcUi&u){u.tab=6;u.listKind="catalog";u.versionFilter=f;u.totalResults=n;versions(u,n);});
 page("new with a newer release",s,[](LcUi&u){u.tab=1;u.newestVersion="26.10.2";});
 page("new",s,[](LcUi&u){u.tab=1;});page("new more",s,[](LcUi&u){u.tab=1;u.showUntested=true;});
 for(int tab:{2,3})for(int n:{0,1,5,20})page("search",s,[=](LcUi&u){u.tab=tab;u.selected=1;u.listKind="search";u.totalResults=n==20?100:n;fill(u,n);},true);
 page("downloads",s,[](LcUi&u){u.tab=4;});page("downloads busy",s,[](LcUi&u){u.tab=4;u.serviceBusy=true;});
 page("settings",s,[](LcUi&u){u.tab=5;});page("account",s,[](LcUi&u){u.tab=7;u.accountRequired=true;});page("account more",s,[](LcUi&u){u.tab=7;u.accountMore=true;});
 for(int g=0;g<3;g++)for(int k=0;k<7;k++)for(int n:{0,3,12})page("content",s,[=](LcUi&u){u.profile=true;u.tab=8;u.selected=g;u.listKind="content";u.contentCategory=k;fill(u,n);});
 for(auto kind:{"usb-browse","usb-world-target","usb-result","covers","instance-trash","content-trash","runtime-catalog","preview"})for(int n:{0,2,11})page(kind,s,[=](LcUi&u){u.tab=10;u.listKind=kind;fill(u,n);});
 for(int a:{0,3,19})for(int b:{0,3,19})page("files",s,[=](LcUi&u){u.tab=11;u.profile=true;u.listKind="fm-browser";for(int n=0;n<a;n++)u.fmRows[0].push_back(row(n,n%2?"FM USB file":"FM USB directory"));for(int n=0;n<b;n++)u.fmRows[1].push_back(row(n,"FM instance file"));});
 for(int n:{0,1,11})page("backups",s,[=](LcUi&u){u.tab=9;u.listKind="imports";fill(u,n);});
 for(int m=1;m<=16;m++)for(auto pending:{"paste","delete"})page("dialog",s,[=](LcUi&u){u.modal=m;u.fmPendingAction=pending;});

 // Fresh start: X, X, X makes a 26.4 game with the suggested name, in the background worker.
 where="first game";{LcUi u;LegacyBridge b;CHECK(press(b,LC_CROSS,u,none,o)==0&&u.tab==1);CHECK(press(b,LC_CROSS,u,none,o)==0&&u.modal==1&&u.edit=="Minecraft 26.4");CHECK(press(b,LC_CROSS,u,none,o)==6&&u.modal==0&&u.createKind==8&&u.edit=="Minecraft 26.4");}
 where="all kinds";for(int more=0;more<2;more++){LcUi u;u.tab=1;u.showUntested=more;const auto kinds=ali_templates(u);for(size_t n=0;n<kinds.size();n++){LcUi v=u;LegacyBridge b;for(size_t k=0;k<n;k++)press(b,LC_DOWN,v,s,o);press(b,LC_CROSS,v,s,o);CHECK(v.modal==1&&v.createKind==kinds[n]&&!v.edit.empty()&&v.edit.size()<=48);CHECK(press(b,LC_TRIANGLE,v,s,o)==6);}}
 // 2.71: the list of every version.
 {std::string all;for(const auto&k:ali_templates(LcUi{}))all+=std::to_string(k)+" ";where="new game choices "+all;CHECK(all=="8 1 7 ");LcUi u;u.newestVersion="26.5";CHECK(ali_templates(u).size()==4&&ali_templates(u)[1]==10);u.showUntested=true;for(int k:ali_templates(u))CHECK(k!=8&&k!=1&&k!=7&&k!=10);}
 where="no pack name";for(int k=0;k<10;k++)for(std::string t:{ali_template(k).name,ali_template(k).title,ali_template(k).hint})CHECK(t.find("abulous")==std::string::npos);
 where="every version";{LcUi u;u.tab=1;LegacyBridge b;for(int n=0;n<3;n++)press(b,LC_DOWN,u,s,o);CHECK(u.focusId==ALI_EVERY);CHECK(press(b,LC_CROSS,u,s,o)==0&&u.tab==6&&u.versionFilter==1&&u.request==ali_versions_request(u,false)&&u.request.find("\"cacheOnly\":true")!=std::string::npos&&u.request.find("\"type\":\"release\"")!=std::string::npos);
  u.request.clear();versions(u,934);u.totalResults=934;u.focusAuto=true;u.focusId=0;press(b,0,u,s,o);CHECK(u.focusId==LC_RESULT&&u.row==0);
  for(int n=0;n<933;n++){const int c=b.pad(LC_DOWN,u,s,&o);CHECK(!c&&u.row==n+1&&u.focusId==LC_RESULT);}b.pad(LC_DOWN,u,s,&o);CHECK(u.row==933);geometry(u,s);b.draw(pixels.data(),font,u,s,true,false,true);
  for(int n=0;n<200&&u.row;n++)press(b,256,u,s,o);CHECK(u.row<ALI_ROWS);press(b,512,u,s,o);CHECK(u.row>=ALI_ROWS&&u.row<2*ALI_ROWS&&u.focusId==LC_RESULT&&u.focusValue==u.row);
  press(b,LC_CIRCLE,u,s,o);CHECK(u.tab==1&&u.focusId==ALI_EVERY);press(b,LC_CIRCLE,u,s,o);CHECK(u.tab==0);}
 auto list=[&](LcUi&u,const char*id,const char*status){u.tab=6;u.listKind="catalog";LcUi::Row r;r.id=r.title=id;r.status=status;r.description="Because of this.";u.rows={r};u.row=0;};
 struct Known{const char*id;int kind;};for(auto k:{Known{"26.4",8},{"1.20.1",1},{"1.8.9",7},{"26.3",9}}){where=k.id;LcUi u;LegacyBridge b;list(u,k.id,"ready");press(b,LC_CROSS,u,s,o);CHECK(u.modal==1&&u.createKind==k.kind&&u.edit==std::string("Minecraft ")+k.id);CHECK(press(b,LC_TRIANGLE,u,s,o)==6&&u.request.empty());}
 for(const char*status:{"ready","try"}){where=status;LcUi u;LegacyBridge b;list(u,"1.19.4",status);press(b,LC_CROSS,u,s,o);CHECK(u.modal==1&&u.createKind==10&&u.edit=="Minecraft 1.19.4"&&u.request.empty());
  LcUi cancel=u;LegacyBridge q;press(q,LC_CIRCLE,cancel,s,o);CHECK(!cancel.modal&&cancel.request.empty()&&cancel.tab==6&&cancel.makeVersion.empty());
  LcUi busy=u;busy.serviceBusy=true;LegacyBridge r;CHECK(press(r,LC_TRIANGLE,busy,s,o)==0&&busy.request.empty()&&!busy.message.empty());
  CHECK(press(b,LC_TRIANGLE,u,s,o)==0); // not 6: the files come first
  CHECK(u.tab==4&&u.request=="{\"schema\":1,\"action\":\"game.install\",\"version\":\"1.19.4\",\"name\":\"Minecraft 1.19.4\"}"&&u.makeVersion.empty());}
 where="check";{LcUi u;LegacyBridge b;list(u,"26.5","check");press(b,LC_CROSS,u,s,o);CHECK(!u.modal&&u.request.find("\"game.check\",\"version\":\"26.5\"")!=std::string::npos&&u.listKind=="catalog"&&u.listRow=="26.5");}
 where="why not";for(const char*status:{"no","","something new"}){LcUi u;LegacyBridge b;list(u,"1.12.2",status);press(b,LC_CROSS,u,s,o);CHECK(u.modal==16&&u.infoText=="Because of this."&&u.infoTitle=="Minecraft 1.12.2"&&u.request.empty());press(b,LC_CROSS,u,s,o);CHECK(!u.modal&&u.tab==6&&u.focusId==LC_RESULT);}
 where="32 games";{LcStore t={};for(int n=0;n<LC_INSTANCE_LIMIT;n++)game(t,"Game","1.20.1","vanilla","vanilla");LcUi u;LegacyBridge b;list(u,"1.19.4","ready");press(b,LC_CROSS,u,t,o);CHECK(!u.modal&&u.request.empty()&&u.message.find("32")!=std::string::npos);
  LcUi n;n.tab=1;LegacyBridge q;press(q,LC_CROSS,n,t,o);CHECK(!n.modal&&n.message.find("32")!=std::string::npos);}
 where="search versions";{LcUi u;LegacyBridge b;lc_navigate(u,s,6);u.request.clear();versions(u,3);press(b,LC_TRIANGLE,u,s,o);CHECK(u.modal==5);u.edit="1.16";press(b,LC_TRIANGLE,u,s,o);CHECK(u.tab==6&&u.query=="1.16"&&u.rows.empty()&&u.request.find("\"query\":\"1.16\",\"type\":\"\"")!=std::string::npos);u.request.clear();versions(u,2);press(b,LC_CIRCLE,u,s,o);CHECK(u.tab==6&&u.query.empty()&&u.request.find("\"type\":\"release\"")!=std::string::npos);}
 where="filters";{const char*const types[]={"works","release","snapshot","old"};for(int f=0;f<4;f++){LcUi u;LegacyBridge b;int c=0;u.tab=6;u.listKind="catalog";versions(u,3);CHECK(clickOn(b,u,s,o,ALI_VERSION_FILTER,f,c)&&u.versionFilter==f&&u.request.find(std::string("\"type\":\"")+types[f]+"\"")!=std::string::npos);}}
 where="update switch";{LcStore t=v;LcUi u;LegacyBridge b;int c=0;u.profile=true;u.tab=5;CHECK(clickOn(b,u,t,o,ALI_AUTO_MODS,0,c)&&u.request.find("\"mods.auto.mode\"")!=std::string::npos&&u.request.find("\"mode\":\"keep\"")!=std::string::npos&&u.request.find("\"i-0\"")!=std::string::npos);
  LcUi w;LegacyBridge q;w.profile=true;w.tab=5;w.selected=1;CHECK(clickOn(q,w,t,o,ALI_AUTO_MODS,0,c)&&w.request.find("\"mode\":\"auto\"")!=std::string::npos);
  LcUi x;LegacyBridge r;x.profile=true;x.tab=5;x.selected=2;CHECK(!clickOn(r,x,t,o,ALI_AUTO_MODS,0,c));CHECK(clickOn(r,x,t,o,ALI_FIX,0,c)&&x.request.find("\"game.install\"")!=std::string::npos&&x.request.find("\"name\"")==std::string::npos&&x.request.find("\"1.16.5\"")!=std::string::npos);
  t.items[0].plainGame=1;LcUi y;LegacyBridge z;y.profile=true;y.tab=5;CHECK(!clickOn(z,y,t,o,ALI_AUTO_MODS,0,c));CHECK(ali_kind(t.items[0])=="Plain Minecraft");}
 where="notes";CHECK(ali_mods_note(v.items[0]).find("controller")!=std::string::npos&&ali_mods_note(v.items[1]).empty()&&ali_mods_note(v.items[2]).empty()&&ali_mods_note(v.items[3]).find("Sodium and a controller mod are")==0&&ali_kind(v.items[3])=="Plain Minecraft");
 where="delete waits for the quiet job";{LcStore t=s;LcUi u;u.profile=true;u.modal=3;u.quietBusy=true;const int before=trashed;lc_input(u,t,LC_CROSS,&o);CHECK(u.deleteWhenFree&&u.modal==3&&trashed==before&&t.count==3);lc_input(u,t,LC_CIRCLE,&o);CHECK(!u.deleteWhenFree&&!u.modal&&trashed==before);}
 // My Games: X plays the highlighted game, Triangle opens it, the page starts on PLAY.
 where="play";{LcUi u;LegacyBridge b;press(b,LC_RIGHT,u,s,o);const int at=u.selected;CHECK(press(b,LC_CROSS,u,s,o)==1&&!strcmp(o.id,s.items[at].id));CHECK(press(b,LC_TRIANGLE,u,s,o)==0&&u.profile&&u.selected==at);CHECK(press(b,LC_CROSS,u,s,o)==1&&!strcmp(o.id,s.items[at].id));CHECK(press(b,LC_CIRCLE,u,s,o)==0&&!u.profile&&u.selected==at);}
 where="no play while installing";{LcUi u;u.serviceBusy=true;LegacyBridge b;CHECK(press(b,LC_CROSS,u,s,o)==0&&!u.message.empty());}
 // Delete: from options, starts on Cancel, needs an extra move.
 where="delete";{LcStore t=s;LcUi u;u.profile=true;u.tab=5;LegacyBridge b;for(int n=0;n<12;n++)press(b,LC_DOWN,u,t,o);CHECK(u.focusId==LC_SETTING&&u.focusValue==2);press(b,LC_CROSS,u,t,o);CHECK(u.modal==3&&u.focusId==LC_CANCEL);press(b,LC_CROSS,u,t,o);CHECK(!u.modal&&!trashed);press(b,LC_CROSS,u,t,o);press(b,LC_LEFT,u,t,o);press(b,LC_CROSS,u,t,o);CHECK(trashed==1&&t.count==2&&u.tab==0&&!u.profile);}
 where="delete the last one";{LcStore t={};game(t,"Only","1.20.1","fabric","modpack");LcUi u;u.modal=3;LegacyBridge b;press(b,LC_LEFT,u,t,o);press(b,LC_CROSS,u,t,o);CHECK(t.count==0&&u.focusId==LC_CREATE);press(b,LC_TRIANGLE,u,t,o);press(b,LC_CROSS,u,t,o);CHECK(u.tab==1);}
 // Rename with the on-screen keys.
 where="rename";{LcStore t=s;LcUi u;u.profile=true;u.tab=5;LegacyBridge b;press(b,LC_CROSS,u,t,o);CHECK(u.modal==4&&u.edit=="Minecraft 26.4");press(b,LC_SQUARE,u,t,o);CHECK(u.edit=="Minecraft 26.");press(b,LC_UP,u,t,o);CHECK(u.focusId==LC_KEY);const size_t n=u.edit.size();press(b,LC_CROSS,u,t,o);CHECK(u.edit.size()==n+1);const std::string name=u.edit;press(b,LC_TRIANGLE,u,t,o);CHECK(!u.modal&&name==t.items[0].name);}
 where="copy";{LcUi u;u.profile=true;u.tab=5;LegacyBridge b;int c=0;CHECK(clickOn(b,u,s,o,LC_PROFILE_ACTION,5,c)&&u.modal==2);CHECK(press(b,LC_TRIANGLE,u,s,o)==3&&!strcmp(o.id,"i-0")&&u.edit=="Minecraft 26.4 Copy");}
 // Mods: X installs, Square explains. Pages of 5 and the next 20 from the network.
 where="search";{LcUi u;u.tab=2;u.selected=1;u.listKind="search";u.totalResults=45;fill(u,20);LegacyBridge b;press(b,LC_DOWN,u,s,o);CHECK(u.row==1);press(b,LC_CROSS,u,s,o);CHECK(u.request.find("install")!=std::string::npos&&u.request.find("\"i-1\"")!=std::string::npos);u.request.clear();u.listKind="search";for(int n=0;n<18;n++)press(b,LC_DOWN,u,s,o);CHECK(u.row==19&&u.request.empty());press(b,LC_DOWN,u,s,o);CHECK(u.offset==20&&!u.request.empty());}
 where="search info";{LcUi u;u.tab=2;u.selected=1;u.listKind="search";fill(u,3);LegacyBridge b;press(b,LC_SQUARE,u,s,o);CHECK(u.request.find("install")==std::string::npos&&!u.request.empty());}
 where="only 1.20.1 takes online mods";{LcUi u;lc_navigate(u,s,2);CHECK(u.selected==1&&u.request.find("1.20.1")!=std::string::npos);LcStore t={};game(t,"New","26.4","vanilla","vanilla");LcUi v;lc_navigate(v,t,2);CHECK(v.request.empty()&&v.rows.empty());}
 where="mod buttons";{LcUi u;u.profile=true;u.tab=8;u.selected=1;u.listKind="content";fill(u,4);LegacyBridge b;press(b,LC_RIGHT,u,s,o);CHECK(u.focusId==LC_UPDATE);press(b,LC_RIGHT,u,s,o);CHECK(u.focusId==ALI_USB_EXPORT);press(b,LC_RIGHT,u,s,o);CHECK(u.focusId==LC_INSTALL);press(b,LC_RIGHT,u,s,o);CHECK(u.focusId==LC_REMOVE);press(b,LC_DOWN,u,s,o);CHECK(u.focusId==LC_REMOVE&&u.row==1);press(b,LC_CROSS,u,s,o);CHECK(!u.request.empty());}
 // L1/R1 go round the menu; Circle always leads home, then asks before quitting.
 where="menu";{LcUi u;LegacyBridge b;std::set<int> tabs;for(int n=0;n<LC_NAV_COUNT;n++){tabs.insert(u.tab);press(b,LC_R1,u,s,o);u.serviceBusy=false;u.request.clear();}CHECK(tabs.size()==LC_NAV_COUNT&&u.tab==0);press(b,LC_L1,u,s,o);CHECK(u.tab==7);press(b,LC_CIRCLE,u,s,o);CHECK(u.tab==0);press(b,LC_CIRCLE,u,s,o);CHECK(u.modal==7);CHECK(press(b,LC_CIRCLE,u,s,o)==0&&!u.modal);press(b,LC_CIRCLE,u,s,o);CHECK(press(b,LC_CROSS,u,s,o)==2);}
 where="signed out";{LcUi u;u.accountRequired=true;u.tab=7;LegacyBridge b;CHECK(press(b,LC_CROSS,u,s,o)==4);press(b,LC_CIRCLE,u,s,o);CHECK(u.modal==7);CHECK(press(b,LC_CROSS,u,s,o)==2);}
 // Pointer (mouse and DualShock touchpad): a click on the card opens it, the small buttons act at once.
 where="pointer";for(Device d:{Mouse,Controller}){LcUi u;LegacyBridge b;int c=0;CHECK(clickOn(b,u,s,o,LC_PLAY,1,c,d)&&c==1&&!strcmp(o.id,"i-1"));CHECK(clickOn(b,u,s,o,ALI_OPTIONS,2,c,d)&&!c&&u.profile&&u.selected==2);LcUi v;LegacyBridge q;for(const auto&t:lc_targets(v,s))if(t.id==LC_CARD&&t.value==1){Events e;Event a;a.device=d;a.x=t.rect.x+30;a.y=t.rect.y+60;a.type=PointerMove;e.push(a);a.type=PointerDown;a.button=0;e.push(a);a.type=PointerUp;e.push(a);c=q.input(e,v,s,&o);}CHECK(!c&&v.profile&&v.selected==1);}
 // A USB keyboard can type at once, and Enter accepts.
 where="keyboard";{LcUi u;u.tab=1;LegacyBridge b;press(b,LC_CROSS,u,s,o);CHECK(u.modal==1);Events e;Event t;t.type=Text;t.codepoint='Z';t.device=Keyboard;e.push(t);b.input(e,u,s,&o);CHECK(u.edit=="Minecraft 26.4Z");Events k;Event a;a.type=KeyDown;a.key=Enter;a.device=Keyboard;k.push(a);CHECK(b.input(k,u,s,&o)==6);
  LcUi v;LegacyBridge q;q.draw(pixels.data(),font,v,s,true,false,true);const int before=v.focusValue;Events r;a.key=Right;r.push(a);q.input(r,v,s,&o);CHECK(v.focusId!=LC_CARD||v.focusValue!=before);Events g;a.key=Enter;g.push(a);CHECK(q.input(g,v,s,&o)==1);}
 // Every message the player can see avoids the old technical words.
 where="words";for(auto t:{"Modpack installed into separate isolated instance","Verified repository metadata","Cannot rename active/invalid instance (code 22)"}){auto p=ali_plain(t);for(auto bad:{"instance","isolated","repository","metadata"})CHECK(p.find(bad)==std::string::npos);}
 CHECK(ali_plain("My instance-free mod").find("mod")!=std::string::npos&&ali_plain("").empty());

 // Random presses with random service answers: never a dead focus, never an unasked delete.
 where="random";std::mt19937 rng(271);const uint32_t buttons[]={LC_UP,LC_DOWN,LC_LEFT,LC_RIGHT,LC_CROSS,LC_CIRCLE,LC_SQUARE,LC_TRIANGLE,LC_L1,LC_R1,LC_OPTIONS,256,512};
 for(int round=0;round<300;round++){LcUi u;LcStore t=round%4==3?v:round%3?many:round%2?s:none;LegacyBridge b;
  for(int n=0;n<400;n++){
   if(!u.request.empty()){u.request.clear();u.serviceBusy=rng()%2;}
   if(rng()%9==0){u.serviceBusy=false;if(u.listKind=="fm-browser"){u.fmPath[0]="/mnt/usb0";u.fmPath[1]=u.fmRoot[1]="/data/game";for(int p=0;p<2;p++){u.fmRows[p].clear();for(unsigned k=rng()%14;k--;)u.fmRows[p].push_back(row(k,k%2?"FM USB file":"FM USB directory"));}}else if(u.tab==6){versions(u,rng()%21);u.totalResults=u.rows.size();u.versionNews=rng()%4;}else if(!u.listKind.empty()){fill(u,rng()%21);u.totalResults=rng()%90;}}
   const int tab=u.tab,modal=u.modal,deleted=trashed,focus=u.focusId;const uint32_t k=buttons[rng()%13];const int c=b.pad(k,u,t,&o);CHECK(c>=0&&c<=6);
   if(trashed!=deleted)CHECK(k==LC_CROSS&&modal==3&&focus==LC_DELETE);(void)tab;
   where="random "+std::to_string(round)+" "+std::to_string(n)+" tab "+std::to_string(u.tab)+" "+u.listKind;geometry(u,t);if(n%5==0)b.draw(pixels.data(),font,u,t,true,false,true);else b.regions(u,t);}}
 printf("{\"checks\":%ld,\"pages\":%d,\"everyControlReachable\":true,\"physicalPs4Verified\":false}\n",checked,pages);
}
