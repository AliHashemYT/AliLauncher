#include "direct_heap.h"
#include <errno.h>
#include <stdint.h>
#include <string.h>

namespace {
constexpr size_t page=16384,alignment=2U*1024U*1024U;
// 2 GiB Java maximum plus HotSpot alignment padding; this bounds only the Java adapter, never the GPU.
constexpr size_t maximum=2112ULL*1024ULL*1024ULL,budget=2112ULL*1024ULL*1024ULL;
constexpr size_t pages=maximum/page,words=(pages+63)/64;
constexpr unsigned slots=8;
struct Region {void* base;size_t bytes,physical_bytes,remaining;int64_t physical;int used,quarantined;uint64_t live[words];};
Region regions[slots]={};
Ps4JavaDirectOps ops={};Ps4JavaDirectStats stats={};int locked;uint64_t address_rejects,avoided_zero_bytes;
void acquire(){while(__atomic_exchange_n(&locked,1,__ATOMIC_ACQUIRE))__builtin_ia32_pause();}
void unlock(){__atomic_store_n(&locked,0,__ATOMIC_RELEASE);}
struct Guard {Guard(){acquire();}~Guard(){unlock();}};
int failure(int code){stats.last_error=code>0?code:EIO;return stats.last_error;}
bool valid(void* address,size_t bytes){return address&&bytes&&bytes%page==0&&uintptr_t(address)%page==0&&uintptr_t(address)<=UINTPTR_MAX-bytes;}
bool overlaps(uintptr_t a,size_t an,uintptr_t b,size_t bn){return a<b+bn&&b<a+an;}
bool bit(const Region& r,size_t n){return (r.live[n/64]>>(n%64))&1U;}
void clear(Region& r,size_t n){r.live[n/64]&=~(UINT64_C(1)<<(n%64));}
// Ownership follows live mapped pages, not the original reservation extent.
// HotSpot trims alignment padding, then may reuse it for an anonymous card
// table or another direct region. A fully released hole is no longer ours.
bool live_overlap(const Region& r,uintptr_t address,size_t bytes){
    if(!r.used||!r.base||!overlaps(address,bytes,uintptr_t(r.base),r.bytes))return false;
    uintptr_t start=address>uintptr_t(r.base)?address:uintptr_t(r.base);
    uintptr_t end=address+bytes<uintptr_t(r.base)+r.bytes?address+bytes:uintptr_t(r.base)+r.bytes;
    size_t first=(start-uintptr_t(r.base))/page,last=(end-uintptr_t(r.base))/page;
    for(size_t i=first;i<last;++i)if(bit(r,i))return true;
    return false;
}
// 0 means outside every live direct mapping; -1 is a mixed/invalid span.
int find(void* address,size_t bytes,Region** out){
    if(!valid(address,bytes))return -1;
    const uintptr_t a=uintptr_t(address);
    for(auto& r:regions){
        if(!live_overlap(r,a,bytes))continue;
        if(r.quarantined||a<uintptr_t(r.base)||bytes>r.bytes-(a-uintptr_t(r.base)))return -1;
        size_t first=(a-uintptr_t(r.base))/page;
        for(size_t i=first;i<first+bytes/page;++i)if(!bit(r,i))return -1;
        *out=&r;return 1;
    }
    return 0;
}
void quarantine(Region& r){if(!r.quarantined){r.quarantined=1;++stats.quarantined_regions;}}
int free_physical(Region& r){
    ++stats.releases;int code=ops.release(r.physical,r.physical_bytes);
    if(code){quarantine(r);return failure(code);}
    stats.held_bytes-=r.physical_bytes;--stats.live_regions;
    if(r.quarantined)--stats.quarantined_regions;
    memset(&r,0,sizeof(r));return 0;
}
int cleanup(Region& r,int original){
    if(r.base&&r.remaining){
        ++stats.unmaps;int code=ops.unmap(r.base,r.bytes);
        if(code){quarantine(r);return failure(original);}
        r.remaining=0;
    }
    int code=free_physical(r);return failure(original?original:code);
}
}
extern "C" int ps4java_direct_initialize(const Ps4JavaDirectOps* value){
    Guard guard;
    if(stats.configured)return EBUSY;
    if(!value||!value->allocate||!value->map||!value->protect||!value->unmap||!value->release)return EINVAL;
    ops=*value;stats.configured=1;return 0;
}
extern "C" void* ps4java_direct_reserve_at(size_t bytes,void* expected,int* error){
    if(!error)return nullptr;*error=0;Guard guard;
    if(!stats.configured){*error=failure(ENOSYS);return nullptr;}
    if(!bytes||bytes%page||bytes>maximum){*error=failure(EINVAL);return nullptr;}
    size_t physical_bytes=(bytes+alignment-1)&~(alignment-1);
    if(physical_bytes>budget-stats.held_bytes){*error=failure(ENOMEM);return nullptr;}
    Region* region=nullptr;for(auto& r:regions)if(!r.used){region=&r;break;}
    if(!region){*error=failure(ENOSPC);return nullptr;}
    Region& r=*region;int64_t physical=-1;++stats.allocations;
    int code=ops.allocate(physical_bytes,alignment,&physical);
    if(code){*error=failure(code);return nullptr;}
    // A malformed successful allocation is retained, never released through
    // an unverified offset. No mapping/zeroing is attempted.
    r.used=1;r.physical=physical;r.physical_bytes=physical_bytes;r.bytes=bytes;
    stats.held_bytes+=physical_bytes;++stats.live_regions;
    if(stats.held_bytes>stats.peak_held_bytes)stats.peak_held_bytes=stats.held_bytes;
    if(physical<0||uint64_t(physical)%alignment||uint64_t(physical)>uint64_t(INT64_MAX)-physical_bytes){quarantine(r);*error=failure(EPROTO);return nullptr;}
    void* base=nullptr;++stats.maps;code=ops.map(&base,bytes,physical,alignment);
    if(code){*error=cleanup(r,code);return nullptr;}
    bool invalid=!valid(base,bytes)||uintptr_t(base)%alignment;
    for(auto& other:regions)if(&other!=&r&&other.used&&other.base&&valid(base,bytes)&&live_overlap(other,uintptr_t(base),bytes))invalid=true;
    if(invalid){quarantine(r);*error=failure(EPROTO);return nullptr;}
    r.base=base;r.remaining=bytes;
    for(size_t i=0;i<bytes/page;++i)r.live[i/64]|=UINT64_C(1)<<(i%64);
    // A failed fixed-address hint must not zero gigabytes that will immediately be released.
    // The valid private mapping is tracked before cleanup; no MAP_FIXED or replacement is used.
    if(expected&&base!=expected){++address_rejects;avoided_zero_bytes+=bytes;*error=cleanup(r,EADDRNOTAVAIL);return nullptr;}
    // Direct memory is not assumed zero-filled. The fresh private mapping is
    // RW here; zero it before returning a PROT_NONE Java reservation.
    memset(base,0,bytes);stats.zeroed_bytes+=bytes;
    ++stats.protects;code=ops.protect(base,bytes,0);
    if(code){*error=cleanup(r,code);return nullptr;}
    stats.last_error=0;return base;
}
extern "C" void* ps4java_direct_reserve(size_t bytes,int* error){return ps4java_direct_reserve_at(bytes,nullptr,error);}
extern "C" void ps4java_direct_address_stats(uint64_t* rejected,uint64_t* skipped){Guard guard;if(rejected)*rejected=address_rejects;if(skipped)*skipped=avoided_zero_bytes;}
extern "C" int ps4java_direct_protect(void* address,size_t bytes,int protection){
    Guard guard;Region* r=nullptr;int owned=find(address,bytes,&r);
    if(!owned)return PS4JAVA_DIRECT_NOT_OWNED;
    if(owned<0||protection<0||(protection&~3))return failure(EINVAL);
    ++stats.protects;int code=ops.protect(address,bytes,protection);
    return code?failure(code):0;
}
extern "C" int ps4java_direct_uncommit(void* address,size_t bytes){
    Guard guard;Region* r=nullptr;int owned=find(address,bytes,&r);
    if(!owned)return PS4JAVA_DIRECT_NOT_OWNED;
    if(owned<0)return failure(EINVAL);
    ++stats.protects;int code=ops.protect(address,bytes,3);if(code)return failure(code);
    memset(address,0,bytes);stats.zeroed_bytes+=bytes;
    ++stats.protects;code=ops.protect(address,bytes,0);if(code)return failure(code);
    stats.uncommitted_bytes+=bytes;return 0;
}
extern "C" int ps4java_direct_release(void* address,size_t bytes){
    Guard guard;Region* r=nullptr;int owned=find(address,bytes,&r);
    if(!owned)return PS4JAVA_DIRECT_NOT_OWNED;
    if(owned<0)return failure(EINVAL);
    ++stats.unmaps;int code=ops.unmap(address,bytes);if(code)return failure(code);
    size_t first=(uintptr_t(address)-uintptr_t(r->base))/page;
    for(size_t i=first;i<first+bytes/page;++i)clear(*r,i);
    r->remaining-=bytes;
    if(!r->remaining)return free_physical(*r);
    return 0;
}
extern "C" void ps4java_direct_stats(Ps4JavaDirectStats* result){if(result){Guard guard;*result=stats;}}
