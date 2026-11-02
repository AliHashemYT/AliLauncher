#ifndef PS4JVM_LIBNIO_ORBIS_METADATA_H
#define PS4JVM_LIBNIO_ORBIS_METADATA_H
#include <stddef.h>
#include <stdint.h>
// Translated Java fields. Never pass this storage to a kernel syscall.
struct Ps4jvmNioMetadata {
    uint32_t mode, device, inode, rdevice, uid, gid;
    uint16_t links;
    int64_t bytes;
    int64_t access_seconds, access_nanoseconds;
    int64_t modified_seconds, modified_nanoseconds;
    int64_t changed_seconds, changed_nanoseconds;
};
enum { PS4JVM_NIO_PATH_BYTES = 4096 };
extern "C" {
// Return positive BSD errno values; do not depend on ambient libc errno.
int ps4jvm_nio_read_metadata(const char*, Ps4jvmNioMetadata*);
int ps4jvm_nio_current_directory(char*, size_t, size_t*);
const char* ps4jvm_nio_error_message(int);
}
#endif
