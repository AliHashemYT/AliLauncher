/* Public FreeBSD9 file-lock ABI, independently declared for this adapter.
 * Reference: https://github.com/freebsd/freebsd-src/blob/releng/9.0/sys/sys/fcntl.h
 * SDK fcntl.h has Linux field order and lock-type values; never pass it here.
 */
#ifndef PS4JAVA_NATIVE_FILE_LOCK_H
#define PS4JAVA_NATIVE_FILE_LOCK_H
#include <stdint.h>
#include <stddef.h>
typedef struct Ps4javaNativeFileLock {
    int64_t l_start, l_len;
    int32_t l_pid;
    int16_t l_type, l_whence;
    int32_t l_sysid;
    int32_t reserved;
} Ps4javaNativeFileLock;
#ifdef __cplusplus
static_assert(sizeof(Ps4javaNativeFileLock)==32 && offsetof(Ps4javaNativeFileLock,l_start)==0 &&
    offsetof(Ps4javaNativeFileLock,l_len)==8 && offsetof(Ps4javaNativeFileLock,l_pid)==16 &&
    offsetof(Ps4javaNativeFileLock,l_type)==20 && offsetof(Ps4javaNativeFileLock,l_whence)==22 &&
    offsetof(Ps4javaNativeFileLock,l_sysid)==24 && offsetof(Ps4javaNativeFileLock,reserved)==28,
    "native FreeBSD9 flock ABI");
extern "C" {
#endif
int ps4java_file_lock_native(int fd,int command,const Ps4javaNativeFileLock* lock);
int ps4java_file_force_native(int fd);
#ifdef __cplusplus
}
#endif
#endif
