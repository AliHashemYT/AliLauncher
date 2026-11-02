#include "mutation.h"
#include <errno.h>
#include <string.h>
namespace {
constexpr uint64_t guard = UINT64_C(0xd4e70669ba52c138);
int path_error(const char* path) {
    if (!path || !path[0]) return EINVAL;
    for (size_t i = 0; i < PS4JVM_NIO_PATH_BYTES; ++i) if (!path[i]) return 0;
    return ENAMETOOLONG;
}
bool valid_time(const Ps4jvmNativeTimespec& value) {
    return value.nanoseconds >= 0 && value.nanoseconds < INT64_C(1000000000) &&
        value.seconds >= INT64_MIN / 1000 && value.seconds <= (INT64_MAX - 999) / 1000;
}
}
extern "C" int ps4jvm_mut_mkdir(const char* path, uint32_t mode) {
    const int code = path_error(path);
    return code ? code : ps4jvm_mut_kernel_mkdir(path, mode);
}
extern "C" int ps4jvm_mut_rmdir(const char* path) {
    const int code = path_error(path);
    return code ? code : ps4jvm_mut_kernel_rmdir(path);
}
extern "C" int ps4jvm_mut_unlink(const char* path) {
    const int code = path_error(path);
    return code ? code : ps4jvm_mut_kernel_unlink(path);
}
extern "C" int ps4jvm_mut_rename(const char* source, const char* target) {
    int code = path_error(source);
    if (!code) code = path_error(target);
    return code ? code : ps4jvm_mut_kernel_rename(source, target);
}
extern "C" int ps4jvm_mut_chmod(const char* path, uint32_t mode) {
    const int code = path_error(path);
    if (code) return code;
    int result = 0;
    for (unsigned i = 0; i < 4; ++i) {
        result = ps4jvm_mut_kernel_chmod(path, mode);
        if (result != EINTR) break;
    }
    return result;
}
extern "C" int ps4jvm_mut_lstat(const char* path, Ps4jvmNioMetadata* output) {
    if (!output) return EINVAL;
    *output = {};
    const int code = path_error(path);
    if (code) return code;
    struct Guarded { uint64_t before; Ps4jvmNativeStat value; uint64_t after; } raw;
    raw.before = raw.after = guard;
    memset(&raw.value, 0xa5, sizeof(raw.value));
    int result = 0;
    for (unsigned i = 0; i < 4; ++i) {
        result = ps4jvm_mut_kernel_lstat(path, &raw.value);
        if (raw.before != guard || raw.after != guard) return EFAULT;
        if (result != EINTR) break;
    }
    if (result) return result;
    const unsigned type = raw.value.mode & 0170000;
    if (raw.value.bytes < 0 || (type != 0100000 && type != 0040000 && type != 0020000 &&
        type != 0060000 && type != 0010000 && type != 0120000 && type != 0140000) ||
        !valid_time(raw.value.access) || !valid_time(raw.value.modified) || !valid_time(raw.value.changed)) return EPROTO;
    *output = {raw.value.mode, raw.value.device, raw.value.inode, raw.value.rdevice,
        raw.value.uid, raw.value.gid, raw.value.links, raw.value.bytes,
        raw.value.access.seconds, raw.value.access.nanoseconds,
        raw.value.modified.seconds, raw.value.modified.nanoseconds,
        raw.value.changed.seconds, raw.value.changed.nanoseconds};
    return 0;
}
