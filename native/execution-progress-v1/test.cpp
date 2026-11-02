#include "progress.h"
#include <thread>
#include <vector>
#include <atomic>
#include <cassert>
#include <cerrno>
#include <cstdio>
#include <cstring>
int main(){
  std::atomic<unsigned> ready{0};std::atomic<bool> go{false};std::vector<std::thread> workers;
  for(unsigned i=0;i<16;++i)workers.emplace_back([&,i]{
    char name[64];snprintf(name,sizeof name,"Worker_%u\"\\\n",i);
    errno=81;ps4java_exec_progress_register(0x10000+i,100+i,name);assert(errno==81);
    ps4java_exec_progress_register(0x10000+i,100+i,name);++ready;
    while(!go.load())std::this_thread::yield();
    const unsigned char klass[]="world/noise/\"unsafe\n";const unsigned char method[]="sample";
    for(int k=0;k<10000;++k){ps4java_exec_progress_tick(klass,sizeof(klass)-1,method,sizeof(method)-1,k);assert(errno==81);}
  });
  while(ready.load()!=16)std::this_thread::yield();go=true;
  for(unsigned i=0;i<20;++i){fputs("{\"snapshot\":true",stdout);ps4java_exec_progress_json(stdout);puts("}");}
  for(auto& t:workers)t.join();
  fputs("{\"completed\":true",stdout);ps4java_exec_progress_json(stdout);puts("}");
  ps4java_exec_progress_register(0,0,nullptr);ps4java_exec_progress_tick(nullptr,-1,nullptr,-1,-1);
  for(unsigned i=0;i<260;++i){ps4java_exec_progress_register(0x20000+i,500+i,"capacity");ps4java_exec_progress_tick(nullptr,0,nullptr,0,0);}
  fputs("{\"capacityTest\":true",stdout);ps4java_exec_progress_json(stdout);puts("}");
}
