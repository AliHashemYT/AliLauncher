// AliLauncher by AliHashemYT. 2.69: every choice on the New Game page, made by the real store code in a PC folder.
#include "store.h"
#include <filesystem>
#include <fstream>
#include <sstream>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
namespace fs=std::filesystem;
#define CHECK(x) do {if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);exit(1);}}while(0)
int main(int c,char**v){
 CHECK(c==3);const std::string app=v[1],root=v[2];LcStore s{};CHECK(!lc_init(&s,root.c_str())&&!s.count);
 struct K{int kind;const char*mc,*loader,*preset,*marker;};
 const K all[]={{8,"26.4","vanilla","vanilla","port25-instance.ini"},{9,"26.3","vanilla","vanilla","port263-instance.ini"},{1,"1.20.1","fabric","modpack","preset-orbiscraft-1.20.1.ini"},{2,"1.20.1","fabric","modpack","preset-fo-5.2.8.ini"},{0,"1.20.1","vanilla","vanilla",nullptr},
  {7,"1.8.9","forge","optimized","preset-legacy189.ini"},{3,"1.8.9","vanilla","vanilla",nullptr},{5,"1.8.9","vanilla","optimized",nullptr},{4,"1.8.9","forge","vanilla",nullptr},{6,"1.8.9","forge","custom",nullptr}};
 LcInstance o{};{std::ofstream(app+"/game25/versions.ini",std::ios::binary)<<"26.5\n";CHECK(lc_create_template(&s,"x",8,&o)&&s.error[0]&&!s.count);std::ofstream(app+"/game25/versions.ini",std::ios::binary)<<"26.4\n";}
 static int progressed;auto progress=[](uint64_t,uint64_t){progressed++;};int made=0;
 for(const auto&k:all){const std::string name="Game "+std::to_string(k.kind);s.error[0]=0;const int e=lc_create_template(&s,name.c_str(),k.kind,&o,progress);if(e)fprintf(stderr,"kind %d error %d %s\n",k.kind,e,s.error);CHECK(!e);CHECK(s.count==++made);
  const LcInstance*i=nullptr;for(int n=0;n<s.count;n++)if(!strcmp(s.items[n].id,o.id))i=&s.items[n];CHECK(i&&name==i->name&&!strcmp(i->minecraft,k.mc)&&!strcmp(i->loader,k.loader)&&!strcmp(i->preset,k.preset)&&(k.kind==0||!strcmp(i->gameMode,"auto")));
  const fs::path dir=fs::path(root)/"instances"/o.id;CHECK(fs::is_directory(dir/"game/saves")&&fs::is_empty(dir/"game/saves"));if(k.marker)CHECK(fs::is_regular_file(dir/k.marker));
  if(k.kind==1||k.kind==2)CHECK(fs::is_regular_file(dir/"game/mods/sodium.jar"));
  if(k.kind==9){std::ifstream f(dir/k.marker);std::stringstream b;b<<f.rdbuf();CHECK(b.str()=="schema=1\nminecraft=26.3\nnativeJava=25\nfreshProfile=true\n");CHECK(!lc_launch_supported(i));CHECK(lc_version(&s,i,"26.4","vanilla",""));}
  if(k.kind==8)CHECK(lc_launch_supported(i));}
 CHECK(progressed>0&&lc_create_template(&s,"x",10,&o)&&lc_create_template(&s,"x",-1,&o)&&lc_create_template(&s,"bad/name",9,&o)&&s.count==made);
 for(auto&p:fs::directory_iterator(fs::path(root)/"instances"))CHECK(p.path().extension()!=".staging");
 // Nothing is ever recreated: delete everything, open again, still empty.
 while(s.count)CHECK(!lc_trash(&s,&s.items[0]));LcStore again{};CHECK(!lc_init(&again,root.c_str())&&!again.count);
 printf("{\"kinds\":%d,\"emptyStaysEmpty\":true}\n",made);
}
