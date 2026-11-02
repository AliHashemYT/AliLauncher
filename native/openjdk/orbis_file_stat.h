#ifndef PS4JVM_ORBIS_FILE_STAT_H
#define PS4JVM_ORBIS_FILE_STAT_H
#include <stdint.h>
#include <stddef.h>
// Explicit native ABI view. The pinned SDK's mode_t makes struct stat differ
// from the Orbis layout documented by shadPS4's kernel implementation.
// Console compatibility still requires the same file probe on hardware.
struct Ps4jvmNativeTimespec { int64_t seconds, nanoseconds; };
struct Ps4jvmNativeStat {
    uint32_t device, inode;
    uint16_t mode, links;
    uint32_t uid, gid, rdevice;
    Ps4jvmNativeTimespec access, modified, changed;
    int64_t bytes, blocks;
    uint32_t block_size, flags, generation;
    int32_t spare;
    Ps4jvmNativeTimespec birth;
};
static_assert(sizeof(Ps4jvmNativeStat) == 120, "native stat width");
static_assert(offsetof(Ps4jvmNativeStat, mode) == 8, "native mode offset");
static_assert(offsetof(Ps4jvmNativeStat, access) == 24, "native time offset");
static_assert(offsetof(Ps4jvmNativeStat, bytes) == 72, "native size offset");
extern "C" int ps4jvm_raw_stat(const char*, Ps4jvmNativeStat*) __asm__("sceKernelStat");
// Returns native errors unchanged. Successful calls also validate canaries and
// regular-file identity; no guessed size and no libc struct reinterpretation.
static inline int ps4jvm_regular_file_size(const char* path, int64_t* bytes) {
    if (!path || !bytes) return -22;
    struct Guarded {
        uint64_t before;
        Ps4jvmNativeStat value;
        uint64_t after;
    } stat = {UINT64_C(0x16b592fc8ac34e7d), {}, UINT64_C(0x16b592fc8ac34e7d)};
    *bytes = -1;
    const int code = ps4jvm_raw_stat(path, &stat.value);
    if (code) return code;
    if (stat.before != UINT64_C(0x16b592fc8ac34e7d) ||
        stat.after != UINT64_C(0x16b592fc8ac34e7d)) return -14;
    if ((stat.value.mode & 0170000) != 0100000 || stat.value.bytes < 0) return -22;
    *bytes = stat.value.bytes;
    return 0;
}
#endif
