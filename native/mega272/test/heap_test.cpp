// AliLauncher, created and maintained by AliHashemYT. 2.72: which PS4 memory pool each Java request gets.
#include "orbis_heap.h"
#include "direct_heap.h"
#include "orbis/libkernel.h"
#include "sys/mman.h"
#include "runtime_host.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do{if(!(x)){printf("FAILED line %d: %s\n",__LINE__,#x);exit(1);}++checks;}while(0)
static int checks,anonymous,direct_maps,protects,anonymous_protects;static bool refuse;static size_t held;
static off_t next_physical=0;
static const size_t M=1<<20;
size_t sceKernelGetDirectMemorySize(){return size_t(4608)*M;}
int32_t sceKernelAllocateDirectMemory(off_t,size_t,size_t n,size_t,int,off_t* p){if(refuse)return int32_t(0x80020023);*p=next_physical;next_physical+=off_t(64*M);held+=n;return 0;}
int32_t sceKernelMapDirectMemory(void** a,size_t n,int,int,off_t,size_t align){*a=_aligned_malloc(n,align);++direct_maps;return *a?0:int32_t(0x8002000c);}
int32_t sceKernelMprotect(const void*,size_t,int){++protects;return 0;}
int32_t sceKernelMunmap(void*,size_t){return 0;}
int32_t sceKernelReleaseDirectMemory(off_t,size_t n){held-=n;return 0;}
extern "C" void* mmap(void* a,size_t,int,int,int,long long){++anonymous;return a;}
extern "C" int munmap(void*,size_t){return 0;}
extern "C" size_t ps4j_page_size(){return 16384;}
extern "C" void* ps4j_reserve(size_t){++anonymous;return (void*)(uintptr_t(0x700000000)+size_t(anonymous)*256*M);}
extern "C" int ps4j_protect(void*,size_t,int,int,int){++anonymous_protects;return 0;}
extern "C" int ps4j_release(void*,size_t){return 0;}
static bool is_direct(size_t n,void** out){int a=anonymous,d=direct_maps;*out=ps4java_game_reserve(n);CHECK(*out);CHECK((anonymous-a)+(direct_maps-d)==1);return direct_maps>d;}
int main(){
    void* p;const size_t low=size_t(ALI_CLASS_FROM_MIB)*M,high=size_t(ALI_CLASS_BELOW_MIB)*M;const bool java25=ALI_CLASS_BELOW_MIB==96;
    CHECK(!is_direct(3*M,&p));CHECK(!is_direct(low-16384,&p));
    CHECK(!is_direct(high,&p));CHECK(ps4java_game_protect(p,65536,1,1,1)==0);CHECK(anonymous_protects==1); // code cache: anonymous, executable
    CHECK(!is_direct(high+4*M,&p));
    // The alignment retry: a padded block whose two ends go back.
    const size_t node=java25?64*M:32*M,pad=java25?16*M:4*M;
    CHECK(is_direct(node+pad,&p));char* c=static_cast<char*>(p);
    CHECK(ps4java_game_release(c,2*M)==0);CHECK(ps4java_game_release(c+2*M+node,pad-2*M)==0);
    CHECK(ps4java_game_protect(c+2*M,65536,1,1,0)==0);for(int i=0;i<65536;++i)CHECK(!c[2*M+i]);
    memset(c+2*M,7,65536);CHECK(ps4java_game_uncommit(c+2*M,65536)==0);CHECK(c[2*M]==0&&c[2*M+65535]==0);
    CHECK(anonymous_protects==1);
    CHECK(ps4java_game_release(c+2*M,node)==0);CHECK(held==0);
    // All class memory Java may ask for fits next to the heap.
    const size_t heap=(java25?1536:2048)*M,limit=(java25?224:128)*M;void* h;held=0;int code=0;
    h=ps4java_direct_reserve(heap,&code);CHECK(h);
    for(size_t sum=0;sum<limit;sum+=node)CHECK(is_direct(node+pad,&p));
    refuse=true;CHECK(!is_direct(node,&p)); // no direct memory left: as in 2.71
    Ps4JavaDirectStats s={};ps4java_direct_stats(&s);CHECK(s.quarantined_regions==0);
    printf("HEAP272_PASSED %d checks\n",checks);
}
