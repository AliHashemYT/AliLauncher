// AliLauncher — created and maintained by AliHashemYT.
// Execute the real native UI/actions/input code with an inert store boundary.
#include "ui.h"
#include "ui_layout.h"
#include "r4_bridge.h"
#include "artwork.h"
#include "font.h"
#include <fstream>
#include <assert.h>
#include <string.h>
#include <stdio.h>
#include <set>
#include <algorithm>
using namespace orbiscraft;
static int checked=0;
#define CHECK(x) do {++checked;if(!(x)){fprintf(stderr,"check failed line %d: %s\n",__LINE__,#x);abort();}}while(0)
// Only platform/store boundaries are inert. Tests do not claim filesystem or PS4 passes.
int lc_init(LcStore*,const char*){return 0;} int lc_reload(LcStore*){return 0;}
int lc_rename(LcStore*,const LcInstance*,const char*){return 0;}int lc_memory(LcStore*,const LcInstance*,int){return 0;}
int lc_trash(LcStore*,const LcInstance*){return 0;}int lc_select(LcStore*,const LcInstance*,int){return 0;}
int lc_create_template(LcStore*,const char*,int,LcInstance*){return 0;}
int lc_version(LcStore*,const LcInstance*,const char*,const char*,const char*){return 0;}
void lc_account_load(LcUi&,const LcStore&){}int lc_account_save(LcUi&,const LcStore&){return 0;}
int lc_account_signout(const LcStore&){return 0;}int lc_account_storage(const LcStore&,bool){return 0;}
void ali_art(uint32_t*,const std::string&,int,int,int,int){}void ali_art_stop(){}std::string ali_asset(const char*n){return n;}
static bool overlap(const Rect&a,const Rect&b){return std::min(a.x+a.w,b.x+b.w)>std::max(a.x,b.x)&&std::min(a.y+a.h,b.y+b.h)>std::max(a.y,b.y);}
static bool inside(const Rect&a,const Rect&b){return b.x>=a.x&&b.y>=a.y&&b.x+b.w<=a.x+a.w&&b.y+b.h<=a.y+a.h;}
static void geometry(const LcUi&u,const LcStore&s){auto all=lc_targets(u,s);std::set<std::pair<int,int>> ids;for(const auto&t:all){CHECK(ids.insert({t.id,t.value}).second);CHECK(t.rect.x>=0&&t.rect.y>=0&&t.rect.x+t.rect.w<=1280&&t.rect.y+t.rect.h<=720);}for(size_t i=0;i<all.size();i++)for(size_t j=i+1;j<all.size();j++){const auto&a=all[i];const auto&b=all[j];if(!overlap(a.rect,b.rect))continue;bool nested=a.id==LC_CARD&&b.id==LC_PLAY&&a.value==b.value&&inside(a.rect,b.rect);nested|=a.id==LC_RESULT&&(b.id==LC_INSTALL||b.id==LC_UPDATE||b.id==LC_REMOVE||b.id==ALI_CHECK_ROW)&&a.value==b.value&&inside(a.rect,b.rect);if(!nested)fprintf(stderr,"geometry tab=%d profile=%d list=%s modal=%d overlap %d/%d %.0f,%.0f,%.0f,%.0f and %d/%d %.0f,%.0f,%.0f,%.0f\n",u.tab,u.profile,u.listKind.c_str(),u.modal,a.id,a.value,a.rect.x,a.rect.y,a.rect.w,a.rect.h,b.id,b.value,b.rect.x,b.rect.y,b.rect.w,b.rect.h);CHECK(nested);}}
static void click(LegacyBridge&b,LcUi&u,LcStore&s,LcInstance&o,int id){auto all=lc_targets(u,s);auto it=std::find_if(all.begin(),all.end(),[=](const LcTarget&t){return t.id==id;});CHECK(it!=all.end());float x=it->rect.x+it->rect.w/2,y=it->rect.y+it->rect.h/2;Events e;Event a;a.type=PointerMove;a.x=x;a.y=y;a.device=Mouse;e.push(a);a.type=PointerDown;a.button=0;e.push(a);a.type=PointerUp;e.push(a);b.input(e,u,s,&o,false);}
int main(int argc,char**argv){LcStore s={};s.count=1;strcpy(s.items[0].id,"i-original");strcpy(s.items[0].name,"Original world preserved");strcpy(s.items[0].minecraft,"1.20.1");strcpy(s.items[0].loader,"fabric");s.items[0].heap=2048;LcInstance out={};LegacyBridge bridge;
 // Real mouse click opens USB browsing from selected-world content.
 LcUi u;u.profile=true;u.tab=8;u.listKind="content";u.contentCategory=4;
 click(bridge,u,s,out,ALI_USB_IMPORT);CHECK(u.listKind=="usb-browse");CHECK(u.request.find("\"action\":\"usb.list\"")!=std::string::npos);CHECK(u.request.find("\"category\":4")!=std::string::npos);
 // Cross browses; Square chooses a world folder and requires an explicit confirmation.
 u.request.clear();LcUi::Row folder;folder.id=folder.path="/mnt/usb7/MyWorld";folder.title="MyWorld";folder.status="USB world";u.rows={folder};
 lc_input(u,s,LC_CROSS,&out);CHECK(u.usbPath==folder.path&&u.modal==0);u.rows={folder};u.request.clear();lc_input(u,s,LC_SQUARE,&out);CHECK(u.modal==9&&u.request.empty());
 lc_input(u,s,LC_CIRCLE,&out);CHECK(u.modal==0&&u.request.empty());lc_input(u,s,LC_SQUARE,&out);click(bridge,u,s,out,LC_ACCEPT);CHECK(u.modal==0&&u.listKind=="usb-result");CHECK(u.request.find("\"confirmWorldVersion\":\"1.20.1\"")!=std::string::npos);CHECK(u.request.find("\"sourcePath\":\"/mnt/usb7/MyWorld\"")!=std::string::npos);
 // Physical keyboard Enter uses the same explicit confirmation, without opening a text editor.
 u={};ali_usb_open(u,s,7);u.usbPending="/mnt/usb3/icon.png";u.modal=9;bridge.gamepadUsed(u);Events keys;Event enter;enter.type=KeyDown;enter.key=Enter;enter.device=Keyboard;keys.push(enter);bridge.input(keys,u,s,&out);CHECK(u.modal==0&&u.request.find("\"category\":7")!=std::string::npos);CHECK(u.request.find("\"sourcePath\":\"/mnt/usb3/icon.png\"")!=std::string::npos);
 // Up cannot escape the mounted-drive picker.
 u={};ali_usb_open(u,s,0);ali_usb_list(u,s,"/mnt/usb0/folder");ali_usb_back(u,s);CHECK(u.usbPath=="/mnt/usb0");ali_usb_back(u,s);CHECK(u.usbPath.empty());
 // Export maps the real disabled mod filename, never its synthetic content metadata ID.
 u={};u.tab=8;u.listKind="content";u.contentCategory=0;LcUi::Row mod;mod.id="local-abc";mod.filename="example.jar";mod.enabled=false;u.rows={mod};ali_action(ALI_USB_EXPORT,0,u,s,&out);CHECK(u.usbExportItem=="mods/example.jar.disabled");CHECK(u.usbMode==1);ali_action(ALI_USB_SELECT,0,u,s,&out);CHECK(u.modal==0);ali_usb_list(u,s,"/mnt/usb2");ali_action(ALI_USB_SELECT,0,u,s,&out);CHECK(u.modal==9);lc_input(u,s,LC_CROSS,&out);CHECK(u.request.find("\"contentId\":\"mods/example.jar.disabled\"")!=std::string::npos);CHECK(u.request.find("\"usbPath\":\"/mnt/usb2\"")!=std::string::npos);
 // Data packs require a world belonging to this instance before USB selection.
 u={};u.tab=8;u.contentCategory=1;ali_usb_open(u,s,1);CHECK(u.listKind=="usb-world-target"&&u.requestAction=="content.importList");LcUi::Row world;world.id="saves/Test";world.status="Choose world";u.rows={world};lc_row_action(u,s,1);CHECK(u.worldTarget=="saves/Test"&&u.requestAction=="usb.list");
 // Local mrpack receives a new ID; selected instance ID is never passed as destination.
 u={};ali_usb_open(u,s,8);u.usbPending="/mnt/usb4/test.mrpack";u.modal=9;lc_input(u,s,LC_CROSS,&out);CHECK(u.request.find("\"instanceId\":\"i-usb-")!=std::string::npos);CHECK(u.request.find("i-original")==std::string::npos);CHECK(u.request.find("\"category\":8")!=std::string::npos);
 // Busy operation cannot be replaced; logs/private account material has no USB export.
 u={};u.serviceBusy=true;u.request="sentinel";ali_usb_open(u,s,0);CHECK(u.request=="sentinel"&&u.listKind.empty());u={};u.rows={mod};u.contentCategory=5;ali_action(ALI_USB_EXPORT,0,u,s,&out);CHECK(u.request.empty());
 // The actual memory editor offers only the previously tested heap presets.
 u={};u.tab=5;u.setting=0;lc_input(u,s,LC_CROSS,&out);CHECK(u.modal==10&&u.key==1);auto memory=lc_targets(u,s);int presets=0;for(auto&r:memory)if(r.id==ALI_MEMORY_APPLY){CHECK(r.value==1536||r.value==2048);presets++;}CHECK(presets==2);lc_input(u,s,LC_CIRCLE,&out);CHECK(u.modal==0);
 // All legacy pages and new USB states retain non-overlapping hit controls.
 int states=0;for(int profile=0;profile<2;profile++)for(int tab=0;tab<11;tab++){u={};u.profile=profile;u.tab=tab;u.listKind=tab==8?"content":tab==10?"covers":tab==2||tab==3?"search":"";u.rows.resize(7);geometry(u,s);states++;}
 for(int cat=0;cat<7;cat++){u={};u.profile=true;u.tab=8;u.listKind="content";u.contentCategory=cat;u.rows.resize(7);geometry(u,s);states++;}
 for(const char* kind:{"usb-browse","usb-world-target","usb-result"}){u={};u.tab=10;u.profile=true;u.listKind=kind;u.rows.resize(8);geometry(u,s);states++;}
 for(int modal=1;modal<=10;modal++){u={};u.modal=modal;geometry(u,s);states++;}
 if(argc==2){
  std::ifstream input(argv[1],std::ios::binary);std::vector<unsigned char>font((std::istreambuf_iterator<char>(input)),{});CHECK(font.size()==LC_FONT_BYTES);
  auto capture=[&](const char*name,LcUi&state){std::vector<uint32_t>pixels(1280*720);bridge.draw(pixels.data(),font.data(),state,s,true,false,true);FILE*f=fopen((std::string("ui249-")+name+".ppm").c_str(),"wb");CHECK(f);fprintf(f,"P6\n1280 720\n255\n");for(auto c:pixels){unsigned char b[]={static_cast<unsigned char>(c>>16),static_cast<unsigned char>(c>>8),static_cast<unsigned char>(c)};fwrite(b,1,3,f);}fclose(f);};
  u={};u.tab=10;u.profile=true;u.listKind="usb-browse";u.usbPath="/mnt/usb7/Backups";for(int n=0;n<8;n++){auto r=folder;r.title="Minecraft world backup "+std::to_string(n);r.description="World folder / press Cross to browse or Square to import";u.rows.push_back(r);}capture("usb-browser",u);
  u.modal=9;u.usbCategory=4;u.usbPending="/mnt/usb7/Backups/MyWorld";capture("world-confirm",u);
  u={};u.profile=true;u.tab=5;u.modal=10;u.key=1;capture("memory",u);
  u={};u.tab=8;u.profile=true;u.listKind="content";for(int n=0;n<7;n++){auto r=mod;r.title="Example authentic mod title "+std::to_string(n);r.filename="example-minecraft-1.20.1.jar";r.author="Upstream Author";r.update=true;u.rows.push_back(r);}capture("mods",u);
 }
 CHECK(!strcmp(s.items[0].id,"i-original")&&s.items[0].heap==2048);
 printf("{\"checks\":%d,\"layoutStates\":%d,\"nativeUiActionsExecuted\":true,\"filesystemStubbed\":true,\"physicalPs4Verified\":false}\n",checked,states);
}
