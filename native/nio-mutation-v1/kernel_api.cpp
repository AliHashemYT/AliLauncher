#include "mutation.h"
#include <errno.h>
#include <type_traits>
#ifdef PS4JVM_MUTATION_REFERENCE
extern "C" {
int sceKernelMkdir(const char*, uint32_t);
int sceKernelChmod(const char*, uint32_t);
int sceKernelRmdir(const char*);
int sceKernelUnlink(const char*);
int sceKernelRename(const char*, const char*);
int ps4jvm_mut_raw_lstat(const char*, Ps4jvmNativeStat*);
int* ps4jvm_mut_errno();
}
#else
#include <orbis/libkernel.h>
// Resolve this to libkernel's POSIX lstat. The strict link must omit exactly
// SDK libc's lstat.lo, whose fstatat wrapper uses incompatible Linux flags.
// Never pass the SDK libc struct stat to this firmware entrypoint.
extern "C" int ps4jvm_mut_raw_lstat(const char*, Ps4jvmNativeStat*) __asm__("lstat");
extern "C" int* ps4jvm_mut_errno() __asm__("__error");
static_assert(std::is_same<decltype(&sceKernelMkdir), int (*)(const char*, OrbisKernelMode)>::value &&
              std::is_same<decltype(&sceKernelChmod), int (*)(const char*, OrbisKernelMode)>::value &&
              sizeof(OrbisKernelMode) == sizeof(uint32_t), "Pinned OpenOrbis mode declarations");
#endif
static_assert(std::is_same<decltype(&sceKernelRename), int (*)(const char*, const char*)>::value &&
              std::is_same<decltype(&sceKernelRmdir), int (*)(const char*)>::value &&
              std::is_same<decltype(&sceKernelUnlink), int (*)(const char*)>::value, "Pinned OpenOrbis mutation ABI");
static_assert(sizeof(Ps4jvmNativeStat) == 120 && offsetof(Ps4jvmNativeStat, mode) == 8 &&
              offsetof(Ps4jvmNativeStat, access) == 24 && offsetof(Ps4jvmNativeStat, bytes) == 72 &&
              offsetof(Ps4jvmNativeStat, changed) == 56, "Explicit Orbis stat ABI");
namespace {
int decode(int result) {
    if (!result) return 0;
    const uint32_t raw = static_cast<uint32_t>(result);
    const unsigned error = raw & 0xffffU;
    return (raw & 0xffff0000U) == 0x80020000U && error && error <= 4095 ? static_cast<int>(error) : EIO;
}
}
extern "C" int ps4jvm_mut_kernel_mkdir(const char* path, uint32_t mode) { return decode(sceKernelMkdir(path, mode)); }
extern "C" int ps4jvm_mut_kernel_chmod(const char* path, uint32_t mode) { return decode(sceKernelChmod(path, mode)); }
extern "C" int ps4jvm_mut_kernel_rmdir(const char* path) { return decode(sceKernelRmdir(path)); }
extern "C" int ps4jvm_mut_kernel_unlink(const char* path) { return decode(sceKernelUnlink(path)); }
extern "C" int ps4jvm_mut_kernel_rename(const char* source, const char* target) { return decode(sceKernelRename(source, target)); }
extern "C" int ps4jvm_mut_kernel_lstat(const char* path, Ps4jvmNativeStat* output) {
    int* slot = ps4jvm_mut_errno();
    if (!slot) return EIO;
    const int saved = *slot;
    *slot = 0;
    const int result = ps4jvm_mut_raw_lstat(path, output);
    const int error = *slot;
    *slot = saved;
    if (!result) return 0;
    return result == -1 && error > 0 && error <= 4095 ? error : EIO;
}
