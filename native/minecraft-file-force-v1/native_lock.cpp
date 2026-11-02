#include "native_lock.h"
#include <errno.h>
#include <string.h>
// POSIX imports operate on the actual native ABI. No SDK flock or Linux flags.
extern "C" int ps4java_raw_fcntl(int,int,...) __asm__("fcntl");
extern "C" int ps4java_raw_fsync(int) __asm__("fsync");
namespace {
constexpr uint64_t canary=UINT64_C(0xe8f315c7a9462db0);
int fail(int error){errno=error;return -1;}
}
extern "C" int ps4java_file_force_native(int fd){
    const int code=ps4java_raw_fsync(fd);
    return code==0 || code==-1 ? code:fail(EPROTO);
}
extern "C" int ps4java_file_lock_native(int fd,int command,const Ps4javaNativeFileLock* value){
    if(!value || (command!=12 && command!=13) || value->l_start<0 || value->l_len<0 ||
       (value->l_len && value->l_start>INT64_MAX-value->l_len) || value->l_pid ||
       value->l_whence || value->l_sysid || value->reserved ||
       (value->l_type!=1 && value->l_type!=2 && value->l_type!=3))return fail(EINVAL);
    struct {uint64_t before;Ps4javaNativeFileLock value;uint64_t after;} guarded={canary,*value,canary};
    const int code=ps4java_raw_fcntl(fd,command,&guarded.value);
    const int error=errno;
    if(guarded.before!=canary || guarded.after!=canary)return fail(EFAULT);
    if(code!=0 && code!=-1)return fail(EPROTO);
    errno=error;return code;
}
