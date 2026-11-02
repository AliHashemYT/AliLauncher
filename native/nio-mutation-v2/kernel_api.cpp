#include "mutation.h"
#include <atomic>
#include <errno.h>
#include <string.h>
#include <type_traits>
struct MutationModuleSegment { uint64_t start; uint32_t bytes; int32_t protection; };
struct MutationModuleInfo {
    uint64_t size; char name[256]; MutationModuleSegment segments[4];
    uint32_t segment_count; uint8_t fingerprint[20];
};
static_assert(sizeof(MutationModuleInfo)==352 && offsetof(MutationModuleInfo,segment_count)==328,"Public module ABI used by the existing GPU resolver");
#ifdef PS4JVM_MUTATION_REFERENCE
extern "C" {
int sceKernelMkdir(const char*, uint32_t);
int sceKernelChmod(const char*, uint32_t);
int sceKernelRmdir(const char*);
int sceKernelUnlink(const char*);
int sceKernelRename(const char*, const char*);
int* ps4jvm_mut_errno();
int sceKernelGetModuleList(uint32_t*,size_t,size_t*);
int sceKernelDlsym(int32_t,const char*,void**);
int sceKernelQueryMemoryProtection(void*,void**,void**,int32_t*);
int ps4jvm_mut_module_info(uint32_t,MutationModuleInfo*);
}
#else
#include <orbis/libkernel.h>
extern "C" int* ps4jvm_mut_errno() __asm__("__error");
extern "C" int ps4jvm_mut_module_info(uint32_t,MutationModuleInfo*) __asm__("sceKernelGetModuleInfo");
static_assert(std::is_same<decltype(&sceKernelMkdir), int (*)(const char*, OrbisKernelMode)>::value &&
              std::is_same<decltype(&sceKernelChmod), int (*)(const char*, OrbisKernelMode)>::value &&
              sizeof(OrbisKernelMode)==4,"Pinned OpenOrbis mode declarations");
#endif
static_assert(std::is_same<decltype(&sceKernelRename), int (*)(const char*, const char*)>::value &&
              std::is_same<decltype(&sceKernelRmdir), int (*)(const char*)>::value &&
              std::is_same<decltype(&sceKernelUnlink), int (*)(const char*)>::value,"Pinned mutation ABI");
static_assert(sizeof(Ps4jvmNativeStat)==120 && offsetof(Ps4jvmNativeStat,mode)==8 &&
              offsetof(Ps4jvmNativeStat,access)==24 && offsetof(Ps4jvmNativeStat,bytes)==72 &&
              offsetof(Ps4jvmNativeStat,changed)==56,"Explicit kernel stat ABI");
namespace {
using Lstat=int(*)(const char*,Ps4jvmNativeStat*);
std::atomic<Lstat> kernel_lstat{nullptr};
constexpr uint64_t guard=UINT64_C(0x438a65f2790cde17);
int decode(int result) {
    if(!result)return 0;
    const uint32_t raw=static_cast<uint32_t>(result);const unsigned error=raw&0xffffU;
    return (raw&0xffff0000U)==0x80020000U && error && error<=4095 ? static_cast<int>(error) : EIO;
}
bool contains(const MutationModuleInfo& info,void* entry) {
    const auto address=reinterpret_cast<uintptr_t>(entry);
    for(unsigned i=0;i<info.segment_count;++i) {
        const auto& s=info.segments[i];
        if(address>=s.start && address-s.start<s.bytes && (s.protection&4))return true;
    }
    return false;
}
int resolve(Lstat* output) {
    *output=kernel_lstat.load(std::memory_order_acquire);
    if(*output)return 0;
    // Do not call the process's lstat interposition: it writes the SDK libc
    // struct, whereas this adapter needs raw120-byte Orbis data and no-follow.
    struct List { uint64_t before; uint32_t handles[256]; uint64_t after; } list{guard,{},guard};
    struct Count { uint64_t before; size_t value; uint64_t after; } count{guard,SIZE_MAX,guard};
    int code=sceKernelGetModuleList(list.handles,256,&count.value);
    if(list.before!=guard || list.after!=guard || count.before!=guard || count.after!=guard)return EFAULT;
    if(code)return decode(code);
    if(!count.value)return ENOSYS;
    if(count.value>256)return EOVERFLOW;
    for(size_t i=0;i<count.value;++i) {
        if(list.handles[i]>INT32_MAX)return EPROTO;
        for(size_t j=0;j<i;++j)if(list.handles[j]==list.handles[i])return EPROTO;
    }
    Lstat selected=nullptr;
    for(size_t i=0;i<count.value;++i) {
        const auto handle=static_cast<int32_t>(list.handles[i]);void* anchor=nullptr;
        if(sceKernelDlsym(handle,"sceKernelStat",&anchor) || anchor!=reinterpret_cast<void*>(&ps4jvm_raw_stat))continue;
        struct Info { uint64_t before; MutationModuleInfo value; uint64_t after; } info{guard,{},guard};
        info.value.size=sizeof(info.value);code=ps4jvm_mut_module_info(list.handles[i],&info.value);
        if(info.before!=guard || info.after!=guard)return EFAULT;
        if(code)return decode(code);
        if((info.value.size && info.value.size!=sizeof(info.value)) || !memchr(info.value.name,0,sizeof(info.value.name)) ||
            !info.value.name[0] || !info.value.segment_count || info.value.segment_count>4)return EPROTO;
        for(unsigned n=0;n<info.value.segment_count;++n) {
            const auto& s=info.value.segments[n];
            if(s.start<16384 || !s.bytes || s.start>UINT64_MAX-s.bytes)return EPROTO;
        }
        if(!contains(info.value,anchor))return EFAULT;
        void* entry=nullptr;code=sceKernelDlsym(handle,"lstat",&entry);
        if(code)return decode(code);
        if(!entry || !contains(info.value,entry))return EFAULT;
        struct Mapping { uint64_t before; void* begin; void* end; int32_t protection; uint32_t pad; uint64_t after; }
            mapping{guard,nullptr,nullptr,0,0x6719db23U,guard};
        code=sceKernelQueryMemoryProtection(entry,&mapping.begin,&mapping.end,&mapping.protection);
        if(mapping.before!=guard || mapping.after!=guard || mapping.pad!=0x6719db23U)return EFAULT;
        if(code)return decode(code);
        const auto address=reinterpret_cast<uintptr_t>(entry),begin=reinterpret_cast<uintptr_t>(mapping.begin),end=reinterpret_cast<uintptr_t>(mapping.end);
        if(!(mapping.protection&4) || address<16384 || begin>=end || address<begin || address>=end)return EFAULT;
        if(selected)return EEXIST;
        selected=reinterpret_cast<Lstat>(entry);
    }
    if(!selected)return ENOSYS;
    // libkernel is already loaded for the process lifetime. Never unload it.
    kernel_lstat.store(selected,std::memory_order_release);*output=selected;return 0;
}
}
#ifdef PS4JVM_MUTATION_REFERENCE
extern "C" void ps4jvm_mut_reference_reset() { kernel_lstat.store(nullptr); }
#endif
extern "C" int ps4jvm_mut_kernel_mkdir(const char* p,uint32_t m) { return decode(sceKernelMkdir(p,m)); }
extern "C" int ps4jvm_mut_kernel_chmod(const char* p,uint32_t m) { return decode(sceKernelChmod(p,m)); }
extern "C" int ps4jvm_mut_kernel_rmdir(const char* p) { return decode(sceKernelRmdir(p)); }
extern "C" int ps4jvm_mut_kernel_unlink(const char* p) { return decode(sceKernelUnlink(p)); }
extern "C" int ps4jvm_mut_kernel_rename(const char* a,const char* b) { return decode(sceKernelRename(a,b)); }
extern "C" int ps4jvm_mut_kernel_lstat(const char* p,Ps4jvmNativeStat* value) {
    int* slot=ps4jvm_mut_errno();if(!slot)return EIO;
    const int saved=*slot;Lstat fn=nullptr;const int resolution=resolve(&fn);
    if(resolution) { *slot=saved;return resolution; }
    *slot=0;const int result=fn(p,value);const int error=*slot;*slot=saved;
    if(!result)return 0;
    return result==-1 && error>0 && error<=4095 ? error : EIO;
}
