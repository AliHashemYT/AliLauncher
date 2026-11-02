#include "file_identity.h"
#include "../openjdk/orbis_file_stat.h"
#include <errno.h>
#include <string.h>
extern "C" int ps4java_key_raw_fstat(int,Ps4jvmNativeStat*) __asm__("sceKernelFstat");
namespace {
constexpr uint64_t guard=UINT64_C(0xc27a8490d16e53bf);
int fail(int e){errno=e;return -1;}
int native_error(int code){const uint32_t value=static_cast<uint32_t>(code);return (value&0xffff0000U)==0x80020000U && (value&0xffffU)?static_cast<int>(value&0xffffU):EIO;}
bool valid_time(const Ps4jvmNativeTimespec& value){return value.nanoseconds>=0 && value.nanoseconds<INT64_C(1000000000);}
}
extern "C" int ps4java_file_key_metadata(int fd,Ps4javaFileIdentity* output){
    if(!output)return fail(EINVAL);*output={};
    struct {uint64_t before;Ps4jvmNativeStat value;uint64_t after;} result;
    result.before=result.after=guard;memset(&result.value,0xa5,sizeof(result.value));
    const int code=ps4java_key_raw_fstat(fd,&result.value);
    if(result.before!=guard || result.after!=guard)return fail(EFAULT);
    if(code)return fail(native_error(code));
    const unsigned kind=result.value.mode&0170000;
    if((kind!=0100000 && kind!=0040000 && kind!=0020000 && kind!=0060000 && kind!=0010000 && kind!=0120000 && kind!=0140000) ||
       result.value.bytes<0 || !valid_time(result.value.access) || !valid_time(result.value.modified) || !valid_time(result.value.changed))return fail(EPROTO);
    output->st_dev=result.value.device;output->st_ino=result.value.inode;return 0;
}
