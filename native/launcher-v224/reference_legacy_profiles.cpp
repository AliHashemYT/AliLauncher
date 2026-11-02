#include "store.h"
#include "ui.h"
#include "ui_layout.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <fstream>
#include <string>
static LcInstance byId(const LcStore&s,const char*id){for(int k=0;k<s.count;k++)if(!strcmp(s.items[k].id,id))return s.items[k];assert(false);return {};}
int main(int argc,char**argv){
 _set_fmode(_O_BINARY);assert(argc==3);LcStore s;assert(!lc_init(&s,argv[2]));std::string mode=argv[1];
 if(mode=="absent"||mode=="invalid"){
  int count=s.count;assert(!lc_legacy189_ready());assert(!lc_seed_legacy189(&s)&&s.count==count);
  LcInstance legacy;assert(!lc_create_legacy189(&s,"Unverified clean legacy",0,&legacy));assert(lc_select(&s,&legacy,0)==ENOTSUP);
 }else if(mode=="seed"||mode=="restart"){
  assert(lc_legacy189_ready()&&!lc_legacy189_ready(1));int count=s.count;assert(!lc_seed_legacy189(&s));assert(s.count==(mode=="seed"?count+4:count));
  assert(!strcmp(s.items[lc_default_index(&s)].id,"i-bench204-fo"));assert(!lc_save_default(&s));
  const char*ids[]={"i-legacy189-vanilla","i-legacy189-forge","i-legacy189-optimized","i-legacy189-forge-custom"};
  for(int n=0;n<4;n++){auto i=byId(s,ids[n]);assert(!strcmp(i.minecraft,"1.8.9")&&!strcmp(i.compatibility,"experimental")&&i.mods==0&&i.heap==1536&&!strcmp(i.gameMode,"auto"));assert(!strcmp(i.loader,n==1||n==3?"forge":"vanilla"));assert(!*i.fabricLoader);if(n==1||n==3)assert(!strcmp(i.forgeLoader,"11.15.1.2318"));else assert(!*i.forgeLoader);}
  auto vanilla=byId(s,ids[0]),forge=byId(s,ids[1]);assert(!lc_select(&s,&vanilla,0));assert(!lc_release(&s));assert(lc_select(&s,&forge,0)==ENOTSUP);
  LcInstance unsupported=vanilla;assert(!lc_version(&s,&vanilla,"1.7.10","vanilla",""));unsupported=byId(s,ids[0]);assert(lc_select(&s,&unsupported,0)==ENOTSUP);assert(!lc_version(&s,&unsupported,"1.8.9","vanilla",""));
  auto bench=byId(s,"i-bench204-fo");assert(!lc_launch_supported(&bench));
 }else if(mode=="forge"){
  assert(lc_legacy189_ready(1));int prior=s.count;assert(!lc_seed_legacy189(&s)&&s.count==prior+1);auto controller=byId(s,"i-legacy189-controller");assert(!strcmp(controller.loader,"forge")&&!strcmp(controller.preset,"optimized")&&controller.heap==1536&&controller.mods==0);assert(!lc_seed_legacy189(&s)&&s.count==prior+1);auto i=byId(s,"i-legacy189-forge");assert(!lc_select(&s,&i,0));assert(!lc_release(&s));
 }else if(mode=="ui"){
  LcUi ui;ui.tab=1;auto targets=lc_targets(ui,s);int templates=0;
  for(const auto&t:targets)if(t.id==LC_TEMPLATE){templates++;assert(t.rect.y>=188&&t.rect.y+t.rect.h<=655&&t.value>=0&&t.value<=7);}assert(templates==8);
  int old=s.count;for(int n=3;n<8;n++){ui={};ui.tab=1;ui.createKind=n;LcInstance out;assert(!lc_input(ui,s,LC_CROSS,&out)&&ui.modal==1);ui.edit="UI legacy "+std::to_string(n);assert(!lc_input(ui,s,LC_TRIANGLE,&out)&&!ui.modal);assert(!strcmp(out.minecraft,"1.8.9")&&strcmp(out.id,"i-bench204-fo"));}
  assert(s.count==old+5&&lc_default_index(&s)==0);
  // The catalog cannot retarget the user's proven standard instance or expose a Fabric-only downloader as Forge support.
  ui={};ui.tab=6;ui.selected=lc_default_index(&s);ui.listKind="catalog";ui.rows={{"1.8.9","Legacy","","Experimental","1.8.9","",true}};lc_row_action(ui,s,1);assert(!strcmp(s.items[0].minecraft,"1.20.1")&&!ui.message.empty());
  for(int k=0;k<s.count;k++)if(!strcmp(s.items[k].id,"i-legacy189-forge"))ui.selected=k;ui.tab=2;ui.serviceBusy=false;ui.request.clear();lc_search(ui,s);assert(ui.request.empty()&&ui.listKind=="legacy-content");
 }else if(mode=="rollback-resave"){
  auto bench=byId(s,"i-bench204-fo");assert(!lc_memory(&s,&bench,bench.heap));
  LcInstance vanilla,legacy,forge;assert(!lc_create(&s,"Rollback Vanilla","vanilla",1536,&vanilla));
  assert(!lc_memory(&s,&vanilla,1536));assert(!lc_create_legacy189(&s,"Rollback Legacy Vanilla",0,&legacy));assert(!lc_memory(&s,&legacy,1536));
  assert(!lc_create_legacy189(&s,"Rollback Forge",1,&forge));assert(!lc_memory(&s,&forge,forge.heap));
  LcStore restarted;assert(!lc_init(&restarted,argv[2])&&restarted.count==4);auto roundtrip=byId(restarted,forge.id);
  assert(!strcmp(roundtrip.loader,"forge")&&!strcmp(roundtrip.forgeLoader,"11.15.1.2318")&&!strcmp(roundtrip.minecraft,"1.8.9"));
 }else if(mode=="deleted"){
  auto i=byId(s,"i-legacy189-optimized");assert(!lc_trash(&s,&i));int count=s.count;assert(!lc_seed_legacy189(&s)&&s.count==count);
 }else assert(false);
 printf("LEGACY_PROFILES_PASS mode=%s count=%d physicalPS4=false\n",argv[1],s.count);
}
