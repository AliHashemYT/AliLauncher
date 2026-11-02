#include "store.h"
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <string>
#include <fstream>
static std::string read(const std::string&p){std::ifstream f(p,std::ios::binary);return std::string((std::istreambuf_iterator<char>(f)),{});}
int main(int argc,char**argv){
 _set_fmode(_O_BINARY);assert(argc==3);LcStore s;assert(!lc_init(&s,argv[2]));std::string mode=argv[1],root=argv[2];
 if(mode=="existing"||mode=="restart"){
  assert(s.count==4&&lc_default_index(&s)==0&&!strcmp(s.items[0].id,"i-bench204-fo"));
  assert(!lc_seed_optimized(&s)&&s.count==4);assert(read(root+"/default-profile.ini").find("id=i-bench204-fo\n")!=std::string::npos);
 }else if(mode=="active"){
  LcInstance chosen={};for(int k=0;k<s.count;k++)if(!strcmp(s.items[k].id,"i-other-vanilla"))chosen=s.items[k];assert(*chosen.id);
  assert(!lc_select(&s,&chosen,0));auto ticket=read(root+"/selected.ini");assert(ticket.find("id=i-other-vanilla\n")!=std::string::npos);
  LcStore game;assert(!lc_init(&game,argv[2]));assert(lc_default_index(&game)==0&&!strcmp(game.items[0].id,"i-bench204-fo"));
  assert(read(root+"/selected.ini")==ticket);assert(lc_save_default(&game)==EBUSY);assert(read(root+"/selected.ini")==ticket);assert(!lc_release(&game));
 }else if(mode=="fresh"){
  assert(s.count==0&&lc_default_index(&s)==-1);assert(!lc_seed_optimized(&s)&&s.count==1);
  const auto&i=s.items[0];assert(strcmp(i.id,"i-bench204-fo")&&!strcmp(i.name,"OrbisCraft Optimized")&&!strcmp(i.minecraft,"1.20.1")&&!strcmp(i.loader,"fabric")&&!strcmp(i.fabricLoader,"0.16.14")&&i.heap==2048&&i.mods==49);
  assert(lc_default_index(&s)==0);assert(!lc_seed_optimized(&s)&&s.count==1);
 }else if(mode=="fresh-restart"){
  assert(s.count==1&&lc_default_index(&s)==0);assert(!lc_seed_optimized(&s)&&s.count==1);
 }else if(mode=="create"){
  assert(s.count==1);std::string original=s.items[0].id;LcInstance next;assert(!lc_create_template(&s,"Separate clean Fabric",1,&next));
  assert(s.count==2&&strcmp(next.id,original.c_str()));bool installed=false;for(int k=0;k<s.count;k++)if(!strcmp(s.items[k].id,next.id))installed=s.items[k].mods==49;assert(installed);assert(!strcmp(s.items[lc_default_index(&s)].id,original.c_str()));assert(!lc_save_default(&s));
 }else if(mode=="invalid"){
  assert(s.count==2&&lc_default_index(&s)==-1);
 }else if(mode=="failure"){
  assert(s.count==0);assert(lc_seed_optimized(&s)!=0);assert(!lc_reload(&s)&&s.count==0);
 }else assert(false);
 printf("DEFAULT_TEMPLATE_PASS mode=%s count=%d physicalPS4=false\n",argv[1],s.count);
}
