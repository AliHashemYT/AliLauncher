#include "direct_heap.h"
#include <windows.h>
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <thread>
#include <vector>
namespace {
constexpr size_t page=16384,align=2U*1024U*1024U;
struct Physical {int used;int64_t offset;size_t bytes,logical;void* raw;void* address;};
Physical physical[32]={};int64_t cursor=0;const char* mode;
unsigned alloc_calls,map_calls,protect_calls,unmap_calls,free_calls,checks;
void check(bool value){assert(value);++checks;}
bool is(const char* name){return !strcmp(mode,name);}
Physical* find(int64_t offset){for(auto& r:physical)if(r.used&&r.offset==offset)return &r;return nullptr;}
int allocate(size_t bytes,size_t alignment,int64_t* offset){
    ++alloc_calls;if(is("allocate-failure"))return ENOMEM;
    Physical* r=nullptr;for(auto& row:physical)if(!row.used){r=&row;break;}assert(r);
    r->used=1;r->bytes=bytes;r->offset=cursor;cursor+=bytes+alignment;
    if(is("bad-offset"))r->offset=3;
    if(is("overflow-offset"))r->offset=INT64_MAX&~int64_t(align-1);
    *offset=r->offset;return 0;
}
int map(void** address,size_t bytes,int64_t offset,size_t alignment){
    ++map_calls;Physical* r=find(offset);assert(r);
    if(is("map-failure")||is("map-and-free-failure"))return EIO;
    if(is("overlap")&&map_calls==2){*address=physical[0].address;return 0;}
    void* raw=VirtualAlloc(nullptr,bytes+alignment+2*page,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);assert(raw);
    auto start=(uintptr_t(raw)+page+alignment-1)&~(uintptr_t(alignment)-1);
    r->raw=raw;r->address=reinterpret_cast<void*>(start);r->logical=bytes;
    DWORD old;assert(VirtualProtect(reinterpret_cast<void*>(start-page),page,PAGE_NOACCESS,&old));
    assert(VirtualProtect(reinterpret_cast<void*>(start+bytes),page,PAGE_NOACCESS,&old));
    *address=is("misaligned-map")?reinterpret_cast<void*>(start+page):r->address;return 0;
}
int protect(void* address,size_t bytes,int flags){
    ++protect_calls;
    if((is("protect-failure")||is("protect-and-unmap-failure"))&&protect_calls==1)return EACCES;
    if(is("reset-failure")&&protect_calls==3)return EACCES;
    DWORD old;return VirtualProtect(address,bytes,flags==0?PAGE_NOACCESS:flags==1?PAGE_READONLY:PAGE_READWRITE,&old)?0:EIO;
}
int unmap(void* address,size_t bytes){
    ++unmap_calls;if((is("unmap-failure")&&unmap_calls==1)||is("protect-and-unmap-failure"))return EIO;
    return VirtualFree(address,bytes,MEM_DECOMMIT)?0:EIO;
}
int release(int64_t offset,size_t bytes){
    ++free_calls;if(is("free-failure")||is("map-and-free-failure"))return EIO;
    Physical* r=find(offset);assert(r&&r->bytes==bytes);
    if(r->raw)assert(VirtualFree(r->raw,0,MEM_RELEASE));memset(r,0,sizeof(*r));return 0;
}
Ps4JavaDirectStats snapshot(){Ps4JavaDirectStats s={};ps4java_direct_stats(&s);return s;}
}
int main(int argc,char** argv){
    assert(argc==2);mode=argv[1];Ps4JavaDirectOps ops={allocate,map,protect,unmap,release};
    check(ps4java_direct_initialize(nullptr)==EINVAL);check(ps4java_direct_initialize(&ops)==0);check(ps4java_direct_initialize(&ops)==EBUSY);
    int error=0;
    if(is("two-gib")){
        const size_t bytes=2064ULL*1024*1024;auto p=static_cast<unsigned char*>(ps4java_direct_reserve(bytes,&error));check(p&&error==0);check(snapshot().held_bytes==bytes);
        check(!ps4java_direct_protect(p,bytes,3));for(size_t i=0;i<bytes;i++) {check(p[i]==0);p[i]=static_cast<unsigned char>((i>>12)^i);}
        for(size_t i=0;i<bytes;i++)if(p[i]!=static_cast<unsigned char>((i>>12)^i))abort();
        int code=0;check(!ps4java_direct_reserve(256ULL*1024*1024,&code)&&code==ENOMEM);
        check(!ps4java_direct_uncommit(p,4*page));check(!ps4java_direct_protect(p,4*page,1));for(size_t i=0;i<4*page;i++)check(p[i]==0);
        check(!ps4java_direct_release(p,page));check(ps4java_direct_protect(p,page,1)==PS4JAVA_DIRECT_NOT_OWNED);check(!ps4java_direct_release(p+page,bytes-page));check(snapshot().held_bytes==0);
    }else if(is("hint-reject")){
        void* p=ps4java_direct_reserve_at(256ULL*1024*1024,reinterpret_cast<void*>(uintptr_t(page)),&error);check(!p&&error==EADDRNOTAVAIL);auto st=snapshot();check(st.live_regions==0&&st.held_bytes==0&&st.zeroed_bytes==0);uint64_t count=0,skip=0;ps4java_direct_address_stats(&count,&skip);check(count==1&&skip==256ULL*1024*1024&&free_calls==1);
    }else if(is("happy")){
        check(!ps4java_direct_reserve(0,&error)&&error==EINVAL);
        check(!ps4java_direct_reserve(page+1,&error)&&error==EINVAL);
        check(!ps4java_direct_reserve(2112ULL*1024*1024+page,&error)&&error==EINVAL);
        const size_t bytes=1024ULL*1024*1024+page;
        auto p=static_cast<unsigned char*>(ps4java_direct_reserve(bytes,&error));check(p&&error==0);
        MEMORY_BASIC_INFORMATION info={};check(VirtualQuery(p,&info,sizeof(info))&&info.Protect==PAGE_NOACCESS);
        check(ps4java_direct_protect(p,bytes,3)==0);
        bool zero=true;for(size_t i=0;i<bytes;++i)if(p[i]){zero=false;break;}check(zero);
        for(size_t i=0;i<bytes;++i)p[i]=static_cast<unsigned char>((i*131+17)^(i>>12));
        bool matched=true;for(size_t i=0;i<bytes;++i)if(p[i]!=static_cast<unsigned char>((i*131+17)^(i>>12))){matched=false;break;}check(matched);
        check(ps4java_direct_uncommit(p,4*page)==0);check(ps4java_direct_protect(p,4*page,1)==0);
        zero=true;for(size_t i=0;i<4*page;++i)if(p[i]){zero=false;break;}check(zero);
        check(p[4*page]==static_cast<unsigned char>((4*page*131+17)^((4*page)>>12)));
        check(ps4java_direct_release(p,page)==0);unsigned before=unmap_calls;
        check(ps4java_direct_release(p,page)==PS4JAVA_DIRECT_NOT_OWNED&&unmap_calls==before);
        check(ps4java_direct_protect(p,page,1)==PS4JAVA_DIRECT_NOT_OWNED);
        check(ps4java_direct_protect(p,2*page,1)==EINVAL);
        check(ps4java_direct_release(p,2*page)==EINVAL);
        check(ps4java_direct_release(p+bytes-page,page)==0);
        check(ps4java_direct_release(p+page,bytes-2*page)==0);
        auto s=snapshot();check(s.held_bytes==0&&s.live_regions==0&&s.quarantined_regions==0&&free_calls==1);
        std::vector<std::thread> threads;
        for(int t=0;t<4;++t)threads.emplace_back([](){for(int n=0;n<200;++n){int e=0;void* a=ps4java_direct_reserve(4*page,&e);assert(a&&!e);assert(!ps4java_direct_protect(a,4*page,3));memset(a,0x5a,4*page);assert(!ps4java_direct_uncommit(a,4*page));assert(!ps4java_direct_protect(a,4*page,1));assert(static_cast<unsigned char*>(a)[0]==0);assert(!ps4java_direct_release(a,4*page));}});
        for(auto& t:threads)t.join();s=snapshot();check(s.live_regions==0&&s.held_bytes==0&&s.quarantined_regions==0&&s.allocations==801&&s.releases==801);
        check(ps4java_direct_protect(reinterpret_cast<void*>(uintptr_t(0x12340000)),page,1)==PS4JAVA_DIRECT_NOT_OWNED);
    }else if(is("allocate-failure")||is("map-failure")||is("protect-failure")){
        check(!ps4java_direct_reserve(4*page,&error)&&error>0);auto s=snapshot();check(!s.live_regions&&!s.held_bytes&&!s.quarantined_regions);
        check(free_calls==(is("allocate-failure")?0U:1U));
    }else if(is("bad-offset")||is("overflow-offset")||is("misaligned-map")||is("map-and-free-failure")||is("protect-and-unmap-failure")){
        check(!ps4java_direct_reserve(4*page,&error)&&error>0);auto s=snapshot();check(s.live_regions==1&&s.held_bytes==align&&s.quarantined_regions==1);
        if(is("bad-offset")||is("overflow-offset"))check(map_calls==0&&free_calls==0);
        if(is("misaligned-map"))check(protect_calls==0&&unmap_calls==0&&free_calls==0);
        if(is("protect-and-unmap-failure"))check(free_calls==0);
    }else if(is("overlap")){
        void* first=ps4java_direct_reserve(4*page,&error);check(first&&error==0);
        check(!ps4java_direct_reserve(4*page,&error)&&error==EPROTO);check(unmap_calls==0&&free_calls==0);
        auto s=snapshot();check(s.live_regions==2&&s.quarantined_regions==1);
        check(ps4java_direct_release(first,4*page)==0);s=snapshot();check(s.live_regions==1&&s.quarantined_regions==1);
    }else if(is("unmap-failure")){
        void* p=ps4java_direct_reserve(4*page,&error);check(p&&error==0);check(ps4java_direct_release(p,4*page)==EIO&&free_calls==0);
        auto s=snapshot();check(s.live_regions==1&&s.held_bytes==align);check(ps4java_direct_release(p,4*page)==0);s=snapshot();check(s.live_regions==0&&s.held_bytes==0);
    }else if(is("free-failure")){
        void* p=ps4java_direct_reserve(4*page,&error);check(p&&error==0);check(ps4java_direct_release(p,4*page)==EIO);auto s=snapshot();check(s.live_regions==1&&s.quarantined_regions==1&&s.held_bytes==align);
    }else if(is("reset-failure")){
        void* p=ps4java_direct_reserve(4*page,&error);check(p&&error==0);check(ps4java_direct_protect(p,4*page,3)==0);
        check(ps4java_direct_uncommit(p,4*page)==EACCES);check(snapshot().uncommitted_bytes==0);check(ps4java_direct_release(p,4*page)==0);
    }else assert(false);
    printf("DIRECT_HEAP_REFERENCE case=%s checks=%u nativeHardware=false\n",mode,checks);
}
