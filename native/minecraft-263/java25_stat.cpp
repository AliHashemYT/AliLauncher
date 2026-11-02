// AliLauncher by AliHashemYT. Translate metadata; never pass SDK stat to Orbis.
#include "orbis_file_stat.h"
#include <sys/stat.h>
#include <errno.h>
#include <string.h>
#include <initializer_list>
extern "C" int ali25_raw_fstat(int,Ps4jvmNativeStat*) __asm__("sceKernelFstat");
namespace {
constexpr uint64_t guard=UINT64_C(0xfadf18234477deaf);
struct Guarded { uint64_t before; Ps4jvmNativeStat value; uint64_t after; };
int translate(const Guarded& g,int code,struct stat* out){
    if(!out){errno=EINVAL;return -1;}
    if(g.before!=guard||g.after!=guard){errno=EFAULT;return -1;}
    if(code){errno=(uint32_t(code)&0xffff0000U)==0x80020000U?int(uint32_t(code)&0xffffU):EIO;return -1;}
    const auto& s=g.value;
    for(const auto* t:{&s.access,&s.modified,&s.changed,&s.birth})
        if(t->nanoseconds<0||t->nanoseconds>=1000000000){errno=EPROTO;return -1;}
    if(s.bytes<0){errno=EPROTO;return -1;}
    memset(out,0,sizeof(*out));
    out->st_dev=s.device;out->st_ino=s.inode;out->st_mode=s.mode;out->st_nlink=s.links;
    out->st_uid=s.uid;out->st_gid=s.gid;out->st_rdev=s.rdevice;out->st_size=s.bytes;
    out->st_blocks=s.blocks;out->st_blksize=s.block_size;out->st_flags=s.flags;out->st_gen=s.generation;
    out->st_atim={s.access.seconds,s.access.nanoseconds};out->st_mtim={s.modified.seconds,s.modified.nanoseconds};
    out->st_ctim={s.changed.seconds,s.changed.nanoseconds};out->st_birthtim={s.birth.seconds,s.birth.nanoseconds};
    return 0;
}
}
extern "C" int __wrap_stat(const char* path,struct stat* out){
    if(!path||!out){errno=EINVAL;return -1;}Guarded g={guard,{},guard};
    int code=ps4jvm_raw_stat(path,&g.value);return translate(g,code,out);
}
extern "C" int __wrap_fstat(int fd,struct stat* out){
    if(!out){errno=EINVAL;return -1;}Guarded g={guard,{},guard};
    int code=ali25_raw_fstat(fd,&g.value);return translate(g,code,out);
}
extern "C" int __wrap_lstat(const char*,struct stat*){
    // No verified native lstat entrypoint. A symlink operation must fail honestly.
    errno=ENOTSUP;return -1;
}
