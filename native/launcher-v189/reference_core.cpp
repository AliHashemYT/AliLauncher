#include "store.h"
#include "ui.h"
#include "r4_bridge.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <fstream>
#include <fcntl.h>
static void press(orbiscraft::LegacyBridge&b,LcUi&u,LcStore&s,LcInstance&i,int key){orbiscraft::Events e;orbiscraft::Event v;v.type=orbiscraft::KeyDown;v.key=key;e.push(v);b.input(e,u,s,&i);}
int main(int argc,char**argv){_set_fmode(_O_BINARY);assert(argc==3);LcStore s;assert(!lc_init(&s,argv[1]));LcInstance a,b;assert(!lc_create(&s,"Vanilla baseline","vanilla",1536,&a));assert(!lc_create(&s,"Fabric isolated","fabric",2048,&b));assert(strcmp(a.id,b.id));assert(!lc_version(&s,&a,"1.8.9","vanilla",""));assert(lc_select(&s,&a,0)!=0);assert(!lc_version(&s,&a,"1.20.1","vanilla",""));assert(!lc_mode(&s,&a,"auto"));assert(!lc_reload(&s));bool modes=false;for(int k=0;k<s.count;k++)if(!strcmp(s.items[k].id,a.id)){assert(!strcmp(s.items[k].gameMode,"auto"));modes=true;}assert(modes);
 assert(!lc_clone(&s,&a,"Copy kept separate",&b,nullptr));assert(!lc_trash(&s,&b));assert(!lc_restore(&s,b.id));assert(!lc_reload(&s));assert(s.count==3);assert(!lc_seed_optimized(&s));assert(s.count==4);assert(!strcmp(s.items[0].name,"OrbisCraft Optimized"));assert(!strcmp(s.items[0].loader,"fabric"));assert(s.items[0].mods==5);assert(s.items[0].heap==2048);assert(!lc_seed_optimized(&s)&&s.count==4);
 LcUi u;LcInstance chosen;orbiscraft::LegacyBridge bridge;u.tab=6;u.query="1.20";lc_search(u,s);assert(u.request.find("catalog")!=std::string::npos);u.request.clear();u.tab=2;u.query="lithium";lc_search(u,s);assert(u.request.find("modrinth.search")!=std::string::npos);u.rows.push_back({"gvQqBUqZ","Lithium","","Experimental","","",true});u.listKind="search";lc_row_action(u,s,1);assert(u.request.find("modrinth.details")!=std::string::npos);
 u.request.clear();u.listKind="search";u.totalResults=40;u.offset=0;lc_page(u,s,1);assert(u.offset==20&&u.request.find("\"offset\":20")!=std::string::npos);u.request.clear();lc_page(u,s,1);assert(u.offset==20&&u.request.empty());lc_page(u,s,-1);assert(u.offset==0);u.serviceBusy=true;lc_page(u,s,1);assert(u.offset==0);u.serviceBusy=false;
 u.tab=0;u.modal=1;u.edit="";press(bridge,u,s,chosen,orbiscraft::Backspace);orbiscraft::Events events;orbiscraft::Event t;t.type=orbiscraft::Text;t.codepoint='A';events.push(t);bridge.input(events,u,s,&chosen);assert(u.edit=="A");

 u.modal=0;u.tab=5;u.setting=6;u.rememberAccount=false;assert(lc_input(u,s,LC_CROSS,&chosen)==0&&u.rememberAccount);LcUi loaded;lc_account_load(loaded,s);assert(loaded.rememberAccount);
 {std::ofstream vault(std::string(s.root)+"/account.vault");vault<<"SYNTHETIC_ENCRYPTED_FIXTURE";}assert(lc_input(u,s,LC_CROSS,&chosen)==0&&!u.rememberAccount);lc_account_load(loaded,s);assert(!loaded.rememberAccount);
 FILE*removed=fopen((std::string(s.root)+"/account.vault").c_str(),"rb");assert(!removed);u.setting=5;assert(lc_input(u,s,LC_CROSS,&chosen)==4);
 std::ifstream fontFile(argv[2],std::ios::binary);std::vector<unsigned char>font((std::istreambuf_iterator<char>(fontFile)),{});assert(!font.empty());std::vector<uint32_t>pixels(1280*720);u.modal=0;u.tab=0;bridge.draw(pixels.data(),font.data(),u,s,true,false);FILE*f=fopen("core-reference.ppm","wb");fprintf(f,"P6\n1280 720\n255\n");for(auto p:pixels){unsigned char rgb[]={static_cast<unsigned char>(p>>16),static_cast<unsigned char>(p>>8),static_cast<unsigned char>(p)};fwrite(rgb,1,3,f);}fclose(f);puts("CORE_REFERENCE_PASS metadata2_versions_launch_gates_isolation_clone_restore_catalog_actions_keyboard");
}
