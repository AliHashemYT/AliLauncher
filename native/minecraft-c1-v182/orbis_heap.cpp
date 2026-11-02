#include "orbis_heap.h"
#include "direct_heap.h"
#include "runtime_host.h"
#include <orbis/libkernel.h>
#include <sys/mman.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
namespace {
constexpr size_t page=16384,large=256U*1024U*1024U;
int initialization=0,last_native_code=0;uint64_t first_native_failure=0;
struct Audit {int started=0,code=ECANCELED,initial_zero=0,pattern=0,reset=0,trim=0,released=0;size_t bytes=0;} audit;
int result(int32_t code,unsigned operation){
    __atomic_store_n(&last_native_code,code,__ATOMIC_RELAXED);
    if(!code)return 0;
    uint64_t expected=0,encoded=(uint64_t(operation)<<32)|uint32_t(code);
    __atomic_compare_exchange_n(&first_native_failure,&expected,encoded,false,__ATOMIC_RELEASE,__ATOMIC_RELAXED);
    int error=int(uint32_t(code)&0xffffU);
    return (uint32_t(code)&0xffff0000U)==0x80020000U&&error>0?error:EIO;
}
int allocate(size_t bytes,size_t alignment,int64_t* offset){
    off_t physical=-1;int code=result(sceKernelAllocateDirectMemory(0,sceKernelGetDirectMemorySize(),bytes,alignment,ORBIS_KERNEL_WB_ONION,&physical),1);
    if(!code)*offset=physical;return code;
}
int map(void** address,size_t bytes,int64_t physical,size_t alignment){return result(sceKernelMapDirectMemory(address,bytes,ORBIS_KERNEL_PROT_CPU_RW,0,physical,alignment),2);}
int protect(void* address,size_t bytes,int flags){return result(sceKernelMprotect(address,bytes,flags),3);}
int unmap(void* address,size_t bytes){return result(sceKernelMunmap(address,bytes),4);}
int release(int64_t offset,size_t bytes){return result(sceKernelReleaseDirectMemory(offset,bytes),5);}
int ensure(){
    int expected=0;
    if(__atomic_compare_exchange_n(&initialization,&expected,1,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){
        Ps4JavaDirectOps ops={allocate,map,protect,unmap,release};
        int code=ps4j_page_size()==page?ps4java_direct_initialize(&ops):ENOTSUP;
        __atomic_store_n(&initialization,code?-code:2,__ATOMIC_RELEASE);
    }
    int state;while((state=__atomic_load_n(&initialization,__ATOMIC_ACQUIRE))==1)__builtin_ia32_pause();
    return state==2?0:-state;
}
}
extern "C" void* ps4java_game_reserve(size_t bytes){
    if(bytes<large)return ps4j_reserve(bytes);
    int code=ensure();if(code){errno=code;return nullptr;}
    void* result=ps4java_direct_reserve(bytes,&code);if(!result)errno=code;return result;
}
extern "C" void* ps4java_game_attempt_reserve_at(void* address,size_t bytes){
    if(!address||!bytes||bytes%page||uintptr_t(address)%page||uintptr_t(address)>UINTPTR_MAX-bytes){errno=EINVAL;return nullptr;}
    if(bytes<large){
        void* mapped=mmap(address,bytes,PROT_NONE,0x1000|2,-1,0);
        if(mapped==MAP_FAILED)return nullptr;
        if(mapped==address)return mapped;
        int code=munmap(mapped,bytes);errno=code?(errno>0?errno:EIO):EADDRNOTAVAIL;return nullptr;
    }
    // Never replace another mapping, even for a requested HotSpot address.
    int code=ensure();if(code){errno=code;return nullptr;}
    void* allocated=ps4java_direct_reserve_at(bytes,address,&code);if(!allocated)errno=code;return allocated;
}
extern "C" int ps4java_game_protect(void* address,size_t bytes,int read,int write,int execute){
    int code=ps4java_direct_protect(address,bytes,(read?1:0)|(write?2:0)|(execute?4:0));
    return code==PS4JAVA_DIRECT_NOT_OWNED?ps4j_protect(address,bytes,read,write,execute):code;
}
extern "C" int ps4java_game_release(void* address,size_t bytes){
    int code=ps4java_direct_release(address,bytes);return code==PS4JAVA_DIRECT_NOT_OWNED?ps4j_release(address,bytes):code;
}
extern "C" int ps4java_game_uncommit(void* address,size_t bytes){
    int code=ps4java_direct_uncommit(address,bytes);
    if(code!=PS4JAVA_DIRECT_NOT_OWNED)return code;
    // Existing anonymous path, with BSD flags supplied explicitly. Fixed
    // replacement is restricted to the VM-owned reservation supplied by HotSpot.
    errno=0;void* reset=mmap(address,bytes,PROT_NONE,0x1000|2|16,-1,0);
    return reset==address?0:errno>0?errno:EIO;
}
extern "C" int ps4java_game_heap_audit(size_t bytes){
    if(audit.started)return EALREADY;audit.started=1;audit.bytes=bytes;
    if(bytes!=1024ULL*1024ULL*1024ULL&&bytes!=1536ULL*1024ULL*1024ULL&&bytes!=2048ULL*1024ULL*1024ULL)return audit.code=EINVAL;
    int code=ensure();if(code)return audit.code=code;
    void* raw=ps4java_direct_reserve(bytes+page,&code);if(!raw)return audit.code=code;
    unsigned char* memory=static_cast<unsigned char*>(raw);bool prefix=false,suffix=false;
    code=ps4java_direct_protect(raw,bytes+page,3);
    if(!code){
        audit.initial_zero=1;
        for(size_t i=0;i<bytes+page;++i)if(memory[i]){audit.initial_zero=0;code=EPROTO;break;}
    }
    if(!code){
        for(size_t i=0;i<bytes;++i)memory[i]=static_cast<unsigned char>((i*131U+17U)^(i>>12));
        audit.pattern=1;
        for(size_t i=0;i<bytes;++i)if(memory[i]!=static_cast<unsigned char>((i*131U+17U)^(i>>12))){audit.pattern=0;code=EPROTO;break;}
    }
    if(!code)code=ps4java_direct_uncommit(raw,bytes);
    if(!code)code=ps4java_direct_protect(raw,bytes,1);
    if(!code){audit.reset=1;for(size_t i=0;i<bytes;++i)if(memory[i]){audit.reset=0;code=EPROTO;break;}}
    if(!code){code=ps4java_direct_release(memory+bytes,page);suffix=!code;}
    if(!code){code=ps4java_direct_release(memory,page);prefix=!code;}
    if(!code){
        audit.trim=ps4java_direct_protect(memory,page,1)==PS4JAVA_DIRECT_NOT_OWNED&&ps4java_direct_protect(memory+bytes,page,1)==PS4JAVA_DIRECT_NOT_OWNED;
        if(!audit.trim)code=EPROTO;
    }
    int cleanup=ps4java_direct_release(memory+(prefix?page:0),bytes+page-(prefix?page:0)-(suffix?page:0));
    Ps4JavaDirectStats stats={};ps4java_direct_stats(&stats);
    audit.released=!cleanup&&stats.live_regions==0&&stats.held_bytes==0&&stats.quarantined_regions==0;
    audit.code=code?code:cleanup?cleanup:audit.released?0:EPROTO;return audit.code;
}
extern "C" void ps4java_game_heap_json(FILE* file){
    Ps4JavaDirectStats s={};ps4java_direct_stats(&s);
    uint64_t rejected=0,skipped=0;ps4java_direct_address_stats(&rejected,&skipped);
    fprintf(file,",\"heapAddressHintOptimization\":{\"rejectedMappings\":%llu,\"avoidedZeroBytes\":%llu,\"usesFixedOverwrite\":false}",(unsigned long long)rejected,(unsigned long long)skipped);
    uint64_t first=__atomic_load_n(&first_native_failure,__ATOMIC_ACQUIRE);
    fprintf(file,",\"gameDirectHeap\":{\"auditCode\":%d,\"auditBytes\":%llu,\"initialZeroVerified\":%s,\"patternVerified\":%s,\"resetVerified\":%s,\"partialTrimVerified\":%s,\"auditPhysicalReleased\":%s,\"configured\":%s,\"allocations\":%llu,\"maps\":%llu,\"protects\":%llu,\"unmaps\":%llu,\"releases\":%llu,\"heldBytes\":%llu,\"peakHeldBytes\":%llu,\"liveRegions\":%llu,\"quarantinedRegions\":%llu,\"zeroedBytes\":%llu,\"logicalUncommittedBytes\":%llu,\"lastError\":%d,\"lastNativeCode\":%d,\"firstNativeError\":%d,\"firstNativeOperation\":%u,\"jitExecutableHeap\":false}",
        audit.code,(unsigned long long)audit.bytes,audit.initial_zero?"true":"false",audit.pattern?"true":"false",audit.reset?"true":"false",audit.trim?"true":"false",audit.released?"true":"false",s.configured?"true":"false",
        (unsigned long long)s.allocations,(unsigned long long)s.maps,(unsigned long long)s.protects,(unsigned long long)s.unmaps,(unsigned long long)s.releases,(unsigned long long)s.held_bytes,(unsigned long long)s.peak_held_bytes,
        (unsigned long long)s.live_regions,(unsigned long long)s.quarantined_regions,(unsigned long long)s.zeroed_bytes,(unsigned long long)s.uncommitted_bytes,s.last_error,__atomic_load_n(&last_native_code,__ATOMIC_RELAXED),int32_t(first&0xffffffffU),unsigned(first>>32));
}
