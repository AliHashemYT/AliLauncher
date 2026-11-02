#include <assert.h>
#include <stdlib.h>
#include "memory_census.cpp"
static int mode,release_error,allocation_error,race;static uint64_t cursor=32ULL*1024*1024;
extern "C" size_t sceKernelGetDirectMemorySize(void){return 128ULL*1024*1024;}
extern "C" int sceKernelAvailableDirectMemorySize(uint64_t a,uint64_t b,uint64_t page,uint64_t* at,uint64_t* size){
 assert(page==16384);if(mode==1){size[1]=0;return 0;}if(mode==2){*at=b;*size=page;return 0;}
 uint64_t ranges[][2]={{16ULL*1024*1024,32ULL*1024*1024},{64ULL*1024*1024,96ULL*1024*1024}},best=0,pos=0;
 for(auto& r:ranges){uint64_t start=a>r[0]?a:r[0],end=b<r[1]?b:r[1];if(end>start&&end-start>best){best=end-start;pos=start;}}
 if(!best)return int32_t(0x8002000cU);*at=pos;*size=best;return 0;
}
extern "C" int32_t __real_sceKernelAllocateDirectMemory(int64_t,int64_t,size_t n,size_t,int32_t,int64_t* out){errno=EBUSY;if(allocation_error)return allocation_error;*out=cursor;cursor+=n;return 0;}
extern "C" int32_t __real_sceKernelReleaseDirectMemory(int64_t at,size_t n){errno=EBUSY;if(race){race=0;uint64_t previous=cursor;cursor=at;int64_t out;assert(!__wrap_sceKernelAllocateDirectMemory(0,0,n,16384,0,&out));cursor=previous;}return release_error;}
extern "C" int32_t __real_sceKernelMapDirectMemory(void** p,size_t,int32_t,int32_t,int64_t,size_t){errno=EBUSY;*p=reinterpret_cast<void*>(uintptr_t(*p)?uintptr_t(*p):0x1000000);return 0;}
extern "C" int32_t __real_sceKernelMunmap(void*,size_t){errno=EBUSY;return 0;}
extern "C" void ps4java_direct_stats(Ps4JavaDirectStats* s){memset(s,0,sizeof(*s));}
int main(){
 Census c=census();assert(c.complete&&c.guards&&c.free==48ULL*1024*1024&&c.largest==32ULL*1024*1024&&c.spans==2);
 mode=1;c=census();assert(!c.complete&&!c.guards&&c.code==EFAULT);mode=2;c=census();assert(!c.complete&&c.code==EPROTO);mode=0;
 int64_t physical=-1;const size_t n=8*1024*1024;assert(!__wrap_sceKernelAllocateDirectMemory(0,0,n,16384,0,&physical)&&errno==EBUSY&&live==n);void* p=0;assert(!__wrap_sceKernelMapDirectMemory(&p,n,0x33,0,physical,16384));void* alias=reinterpret_cast<void*>(0x2000000);assert(!__wrap_sceKernelMapDirectMemory(&alias,n,0x33,0,physical,16384));void* list[]={p,p};ps4java_memory_scanout(1,list,2);
 FILE* f=fopen("census.json","wb");assert(f);fputs("{\"reference\":true",f);ps4java_memory_census_json(f);fputs("}",f);fclose(f);
 release_error=int32_t(0x8002000cU);assert(__wrap_sceKernelReleaseDirectMemory(physical,n)==release_error&&live==n);release_error=0;assert(!__wrap_sceKernelReleaseDirectMemory(physical+2*1024*1024,2*1024*1024)&&live==6*1024*1024);
 assert(!__wrap_sceKernelReleaseDirectMemory(physical,2*1024*1024)&&live==4*1024*1024);assert(!__wrap_sceKernelReleaseDirectMemory(physical+4*1024*1024,4*1024*1024)&&live==0);
 assert(!__wrap_sceKernelMunmap(p,n)&&!__wrap_sceKernelMunmap(alias,n));ps4java_memory_scanout_close(1);
 assert(!__wrap_sceKernelAllocateDirectMemory(0,0,n,16384,0,&physical));race=1;assert(!__wrap_sceKernelReleaseDirectMemory(physical,n)&&live==n);assert(!__wrap_sceKernelReleaseDirectMemory(physical,n)&&live==0);
 allocation_error=int32_t(0x8002000cU);assert(__wrap_sceKernelAllocateDirectMemory(0,0,n,16384,0,&physical)==allocation_error&&live==0&&failure_count==2);
 puts("CENSUS_REFERENCE_PASS free_spans_canaries_invalid_ranges_alias_dedup_scanout_partial_free_failed_free_race_errno");
}
