#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cerrno>
#include <cassert>
static int scenario,restores,releases,queries;static void* region;static char output[4096];
extern "C" int ps4java_c1_codecache_preflight(void);
extern "C" size_t ps4j_page_size(){return 16384;}
extern "C" void* ps4j_reserve(size_t n){if(scenario==1){errno=ENOMEM;return nullptr;}region=malloc(n);return region;}
extern "C" int ps4j_protect(void*,size_t,int,int,int exec){if(exec)return scenario==2?EACCES:0;++restores;return scenario==6?EIO:0;}
extern "C" int ps4j_release(void* p,size_t){++releases;free(p);region=nullptr;return scenario==7?EIO:0;}
extern "C" unsigned long long ps4java_gpu_nio_run_id(){return 123;}
extern "C" int32_t sceKernelQueryMemoryProtection(void* p,void** a,void** b,int32_t* mode){
 ++queries;*a=region;*b=(char*)region+16*1024*1024;*mode=7;
 if(scenario==3)return -17;
 if(scenario==4)*b=p;
 if(scenario==5)((uint32_t*)mode)[1]=0;
 return 0;
}
extern "C" FILE* ps4test_fopen(const char*,const char*){return tmpfile();}
extern "C" int ps4test_fclose(FILE* f){rewind(f);size_t n=fread(output,1,sizeof(output)-1,f);output[n]=0;return fclose(f);}
int main(){
 for(scenario=0;scenario<8;++scenario){restores=releases=queries=0;output[0]=0;int code=ps4java_c1_codecache_preflight();assert((scenario==0)==(code==0));assert(restores==(scenario==1?0:1)&&releases==(scenario==1?0:1));assert(region==nullptr);printf("CACHE_CASE %d %d %s",scenario,code,output);}
}
