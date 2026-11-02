#ifndef PS4JVM_NIO_FS_V1_H
#define PS4JVM_NIO_FS_V1_H
#include <stddef.h>
#include <stdint.h>

// All functions return a positive BSD errno on failure, never ambient errno.
// File descriptors are kernel descriptors. Directory handles are opaque tokens
// owned by this adapter, not pointers to SDK libc DIR structures.
enum { PS4JVM_NIO_FS_NAME_BYTES = 256, PS4JVM_NIO_FS_DIRECTORY_LIMIT = 64 };
extern "C" {
int ps4jvm_fs_access(const char*, int);
int ps4jvm_fs_open(const char*, int, int, int*);
int ps4jvm_fs_close(int);
int ps4jvm_fs_read(int, void*, int, int*);
int ps4jvm_fs_write(int, const void*, int, int*);
int ps4jvm_fs_opendir(const char*, uint64_t*);
// success with bytes == 0 means EOF; names exclude their terminating NUL.
int ps4jvm_fs_readdir(uint64_t, char*, size_t, size_t*);
int ps4jvm_fs_closedir(uint64_t);
}
#endif
