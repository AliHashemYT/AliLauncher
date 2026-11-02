#include "orbis_io.h"
#include "../openjdk/orbis_file_stat.h"
#include <errno.h>
#ifdef PS4JVM_IO_REFERENCE
extern "C" int ioctl(int, unsigned long, ...);
#else
#include <sys/ioctl.h>
#endif
namespace {
constexpr uint64_t guard = UINT64_C(0x472dbce916ac80f3);
// FreeBSD 9: _IOR('f', 127, int), not the SDK's Linux compatibility ioctl value.
// https://github.com/freebsd/freebsd-src/blob/releng/9.0/sys/sys/filio.h
constexpr unsigned long pending_request = 0x40000000UL | (sizeof(int) << 16) | ('f' << 8) | 127;
static_assert(sizeof(int) == 4 && pending_request == 0x4004667fUL, "BSD FIONREAD encoding");
extern "C" int raw_fstat(int, Ps4jvmNativeStat*) __asm__("sceKernelFstat");
struct NativeTimeval { int64_t seconds, micros; };
static_assert(sizeof(NativeTimeval) == 16, "native timeval width");
extern "C" int raw_utimes(const char*, const NativeTimeval*) __asm__("sceKernelUtimes");
int fail(int code) { errno = code; return -1; }
int native_error(int code) {
    const uint32_t value = static_cast<uint32_t>(code);
    return (value & 0xffff0000U) == 0x80020000U && (value & 0xffffU)
        ? static_cast<int>(value & 0xffffU) : EIO;
}
bool valid_time(const Ps4jvmNativeTimespec& time) {
    // Java File timestamps are signed milliseconds. Check before upstream
    // multiplication so a malformed kernel response cannot overflow jlong.
    return time.nanoseconds >= 0 && time.nanoseconds < INT64_C(1000000000) &&
        time.seconds >= INT64_MIN / 1000 && time.seconds <= (INT64_MAX - 999) / 1000;
}
struct GuardedStat { uint64_t before; Ps4jvmNativeStat value; uint64_t after; };
int translate(const GuardedStat& result, int code, Ps4jvmIoStat* output) {
    if (result.before != guard || result.after != guard) return fail(EFAULT);
    if (code) return fail(native_error(code));
    const unsigned type = result.value.mode & 0170000;
    if (result.value.bytes < 0 || (type != 0100000 && type != 0040000 && type != 0020000 &&
        type != 0060000 && type != 0010000 && type != 0120000 && type != 0140000) ||
        !valid_time(result.value.access) || !valid_time(result.value.modified)) return fail(EPROTO);
    output->st_mode = result.value.mode;
    output->st_size = result.value.bytes;
    output->st_atim = {result.value.access.seconds, result.value.access.nanoseconds};
    output->st_mtim = {result.value.modified.seconds, result.value.modified.nanoseconds};
    return 0;
}
}
extern "C" int ps4jvm_io_fstat(int fd, Ps4jvmIoStat* output) {
    if (!output) return fail(EINVAL);
    *output = {};
    GuardedStat result = {guard, {}, guard};
    const int code = raw_fstat(fd, &result.value);
    return translate(result, code, output);
}
extern "C" int ps4jvm_io_stat(const char* path, Ps4jvmIoStat* output) {
    if (!output) return fail(EINVAL);
    *output = {};
    if (!path || !path[0]) return fail(EINVAL);
    GuardedStat result = {guard, {}, guard};
    const int code = ps4jvm_raw_stat(path, &result.value);
    return translate(result, code, output);
}
extern "C" int ps4jvm_io_compare_modified(const char* first, const char* second) {
    Ps4jvmIoStat left = {}, right = {};
    if (ps4jvm_io_stat(first, &left) || ps4jvm_io_stat(second, &right)) return 0;
    if (left.st_mtim.tv_sec != right.st_mtim.tv_sec)
        return left.st_mtim.tv_sec < right.st_mtim.tv_sec ? -1 : 1;
    return left.st_mtim.tv_nsec < right.st_mtim.tv_nsec ? -1 :
        left.st_mtim.tv_nsec > right.st_mtim.tv_nsec ? 1 : 0;
}
extern "C" int ps4jvm_io_set_times(const char* path, int64_t access_seconds, int64_t access_micros,
                                   int64_t modified_seconds, int64_t modified_micros) {
    if (!path || !path[0] || access_micros < 0 || access_micros >= 1000000 ||
        modified_micros < 0 || modified_micros >= 1000000) return fail(EINVAL);
    const NativeTimeval times[2] = {{access_seconds, access_micros}, {modified_seconds, modified_micros}};
    const int code = raw_utimes(path, times);
    return code ? fail(native_error(code)) : 0;
}
extern "C" int ps4jvm_io_pending(int fd, int* output) {
    if (!output) return fail(EINVAL);
    *output = 0;
    struct { uint64_t before; int value; uint32_t padding; uint64_t after; }
        result = {guard, -1, 0x938dac51U, guard};
    const int code = ioctl(fd, pending_request, &result.value);
    if (result.before != guard || result.after != guard || result.padding != 0x938dac51U) return fail(EFAULT);
    if (code < 0) return -1; // Native POSIX ioctl already sets errno.
    if (code || result.value < 0) return fail(EPROTO); // Reject successful unwritten stubs.
    *output = result.value;
    return 0;
}
