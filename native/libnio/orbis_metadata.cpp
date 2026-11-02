#include "orbis_metadata.h"
#include "../openjdk/orbis_file_stat.h"
#include <errno.h>
#include <string.h>
#ifdef PS4JVM_NIO_REFERENCE
// Same prototype as the bound SDK unistd.h; supplied by the injected fixture.
extern "C" char* getcwd(char*, size_t);
#else
#include <unistd.h>
#endif
#include <type_traits>
static_assert(std::is_same<decltype(&getcwd), char* (*)(char*, size_t)>::value, "SDK cwd declaration");
static_assert(sizeof(Ps4jvmNativeStat) == 120 && offsetof(Ps4jvmNativeStat, device) == 0 &&
              offsetof(Ps4jvmNativeStat, inode) == 4 && offsetof(Ps4jvmNativeStat, links) == 10 &&
              offsetof(Ps4jvmNativeStat, uid) == 12 && offsetof(Ps4jvmNativeStat, gid) == 16 &&
              offsetof(Ps4jvmNativeStat, rdevice) == 20 && offsetof(Ps4jvmNativeStat, changed) == 56,
              "Explicit native field offsets, not SDK libc struct stat");
namespace {
constexpr uint64_t guard = UINT64_C(0x803abe293a1bd6f7);
int kernel_error(int code) {
    // Same typed error policy as native/libjava/orbis_io.cpp.
    const uint32_t value = static_cast<uint32_t>(code);
    return (value & 0xffff0000U) == 0x80020000U && (value & 0xffffU)
        ? static_cast<int>(value & 0xffffU) : EIO;
}
bool valid_time(const Ps4jvmNativeTimespec& time) {
    return time.nanoseconds >= 0 && time.nanoseconds < INT64_C(1000000000) &&
           time.seconds >= INT64_MIN / 1000 && time.seconds <= (INT64_MAX - 999) / 1000;
}
int path_length(const char* path, size_t* length) {
    if (!path || !path[0]) return EINVAL;
    for (size_t i = 0; i < PS4JVM_NIO_PATH_BYTES; ++i) {
        if (!path[i]) { *length = i; return 0; }
    }
    return ENAMETOOLONG;
}
}
extern "C" int ps4jvm_nio_read_metadata(const char* path, Ps4jvmNioMetadata* output) {
    if (!output) return EINVAL;
    *output = {};
    size_t length = 0;
    const int path_code = path_length(path, &length);
    if (path_code) return path_code;
    // Poison detects incomplete time/size/type responses, before publishing.
    struct Guarded { uint64_t before; Ps4jvmNativeStat value; uint64_t after; } result;
    result.before = result.after = guard;
    memset(&result.value, 0xa5, sizeof(result.value));
    int code = 0;
    // Bound interruption retries; a continuously interrupted call cannot loop forever.
    for (unsigned attempt = 0; attempt < 4; ++attempt) {
        code = ps4jvm_raw_stat(path, &result.value);
        if (result.before != guard || result.after != guard) return EFAULT;
        if (!code || kernel_error(code) != EINTR) break;
    }
    if (code) return kernel_error(code);
    const unsigned type = result.value.mode & 0170000;
    if (result.value.bytes < 0 || (type != 0100000 && type != 0040000 && type != 0020000 &&
        type != 0060000 && type != 0010000 && type != 0120000 && type != 0140000) ||
        !valid_time(result.value.access) || !valid_time(result.value.modified) ||
        !valid_time(result.value.changed)) return EPROTO;
    *output = {result.value.mode, result.value.device, result.value.inode, result.value.rdevice,
               result.value.uid, result.value.gid, result.value.links, result.value.bytes,
               result.value.access.seconds, result.value.access.nanoseconds,
               result.value.modified.seconds, result.value.modified.nanoseconds,
               result.value.changed.seconds, result.value.changed.nanoseconds};
    return 0;
}
extern "C" int ps4jvm_nio_current_directory(char* output, size_t capacity, size_t* bytes) {
    if (bytes) *bytes = 0;
    if (!output || !capacity || !bytes) return EINVAL;
    output[0] = 0;
    struct Guarded { uint64_t before; char value[PS4JVM_NIO_PATH_BYTES]; uint64_t after; } result;
    result.before = result.after = guard;
    memset(result.value, 0xa5, sizeof(result.value));
    char* returned = getcwd(result.value, sizeof(result.value));
    if (result.before != guard || result.after != guard) return EFAULT;
    // The bound OpenOrbis libc.a implements getcwd as an ENOSYS stub.
    // Never fabricate a working directory or infer native libc errno ownership.
    if (!returned) return ENOSYS;
    if (returned != result.value || result.value[0] != '/') return EPROTO;
    size_t length = 0;
    const int code = path_length(result.value, &length);
    if (code) return code;
    if (length + 1 > capacity) return ERANGE;
    memcpy(output, result.value, length + 1);
    *bytes = length;
    return 0;
}
extern "C" const char* ps4jvm_nio_error_message(int error) {
    // Stable messages keyed by the supplied BSD errno, never ambient errno.
    switch (error) {
        case 0: return "Success";
        case EPERM: return "Operation not permitted";
        case ENOENT: return "No such file or directory";
        case EINTR: return "Interrupted system call";
        case EIO: return "Input/output error";
        case EBADF: return "Bad file descriptor";
        case EACCES: return "Permission denied";
        case EFAULT: return "Bad address";
        case EEXIST: return "File exists";
        case ENOTDIR: return "Not a directory";
        case EISDIR: return "Is a directory";
        case EINVAL: return "Invalid argument";
        case ENOSPC: return "No space left on device";
        case EROFS: return "Read-only file system";
        case ERANGE: return "Result too large";
        case EAGAIN: return "Resource temporarily unavailable";
        case ENAMETOOLONG: return "File name too long";
        case ELOOP: return "Too many levels of symbolic links";
        case ENOSYS: return "Function not implemented";
        case EPROTO: return "Protocol error";
        default: return "Unknown error";
    }
}
