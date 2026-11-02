#ifndef PS4JVM_NIO_FS_KERNEL_API_V1_H
#define PS4JVM_NIO_FS_KERNEL_API_V1_H
#include <stddef.h>
#include <stdint.h>
// Keep this seam explicit: desktop tests inject kernel responses. The target
// unit calls the public OpenOrbis declarations and libkernel's POSIX errno TLS.
extern "C" {
int ps4jvm_fs_kernel_open(const char*, int, uint32_t);
int ps4jvm_fs_kernel_close(int);
int ps4jvm_fs_kernel_getdents(int, char*, int);
size_t ps4jvm_fs_kernel_read(int, void*, size_t);
size_t ps4jvm_fs_kernel_write(int, const void*, size_t);
int ps4jvm_fs_kernel_access(const char*, int, int*);
}
#endif
