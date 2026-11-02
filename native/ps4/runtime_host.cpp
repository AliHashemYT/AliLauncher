#define _GNU_SOURCE 1
#include "runtime_host.h"
#include <orbis/libkernel.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#include <errno.h>
#include <stdint.h>

namespace {
bool valid_region(void* address,size_t bytes) {
    const size_t page=ps4j_page_size();
    return address && bytes && reinterpret_cast<uintptr_t>(address)%page==0 && bytes%page==0;
}
}
extern "C" size_t ps4j_page_size() { return static_cast<size_t>(getpagesize()); }
extern "C" void* ps4j_reserve(size_t bytes) {
    if(!bytes || bytes%ps4j_page_size()!=0) {errno=EINVAL;return nullptr;}
    void* address=mmap(nullptr,bytes,PROT_NONE,MAP_ANON|MAP_PRIVATE,-1,0);
    return address==MAP_FAILED?nullptr:address;
}
extern "C" int ps4j_protect(void* address,size_t bytes,int read,int write,int execute) {
    if(!valid_region(address,bytes))return EINVAL;
    const int flags=(read?PROT_READ:0)|(write?PROT_WRITE:0)|(execute?PROT_EXEC:0);
    return mprotect(address,bytes,flags)==0?0:errno;
}
extern "C" int ps4j_release(void* address,size_t bytes) {
    if(!valid_region(address,bytes))return EINVAL;
    return munmap(address,bytes)==0?0:errno;
}
extern "C" int ps4j_monotonic_nanos(uint64_t* value) {
    if(!value)return EINVAL;
    // Avoid Linux clock-id constants from the bundled MUSL time.h crossing
    // directly into the BSD/Orbis clock_gettime import.
    const uint64_t frequency=sceKernelGetProcessTimeCounterFrequency();
    const uint64_t counter=sceKernelGetProcessTimeCounter();
    if(!frequency)return EIO;
    const uint64_t seconds=counter/frequency, remainder=counter%frequency;
    if(seconds>UINT64_MAX/1000000000ULL || remainder>UINT64_MAX/1000000000ULL)return EOVERFLOW;
    *value=seconds*1000000000ULL+remainder*1000000000ULL/frequency;return 0;
}
extern "C" int ps4j_wall_millis(uint64_t* value) {
    if(!value)return EINVAL; OrbisKernelTimeval now{};
    const int code=sceKernelGettimeofday(&now); if(code)return code;
    if(now.tv_sec<0 || now.tv_usec<0 || now.tv_usec>=1000000)return EIO;
    *value=static_cast<uint64_t>(now.tv_sec)*1000ULL+now.tv_usec/1000;return 0;
}
extern "C" int32_t ps4j_load_module(const char* path) {
    if(!path || path[0]!='/')return -EINVAL;
    // PRX must be built for Orbis. Desktop ELF/.dll libraries cannot be loaded here.
    return static_cast<int32_t>(sceKernelLoadStartModule(path,0,nullptr,0,nullptr,nullptr));
}
extern "C" int ps4j_module_symbol(int32_t module,const char* symbol,void** address) {
    if(module<0 || !symbol || !address)return -EINVAL;
    *address=nullptr;return sceKernelDlsym(module,symbol,address);
}
extern "C" int ps4j_unload_module(int32_t module) {
    if(module<0)return -EINVAL; int32_t result=0;
    return sceKernelStopUnloadModule(module,0,nullptr,0,nullptr,&result);
}
