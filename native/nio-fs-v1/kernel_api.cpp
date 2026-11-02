#include "kernel_api.h"
#include <orbis/libkernel.h>
#include <unistd.h>
#include <fcntl.h>
#include <dirent.h>
#include <type_traits>
#include <stddef.h>

// __error is exported by libkernel; OpenOrbis libc's __errno_location forwards
// to that same function. Do not read an unrelated emulated errno variable.
extern "C" int* ps4jvm_fs_kernel_errno() __asm__("__error");
static_assert(std::is_same<decltype(&sceKernelGetdents), int32_t (*)(int32_t, char*, int)>::value,
              "Use the bound SDK getdents declaration, not an inferred prototype");
static_assert(std::is_same<decltype(&access), int (*)(const char*, int)>::value, "POSIX access ABI");
static_assert(std::is_same<decltype(&sceKernelOpen), int32_t (*)(const char*, int32_t, OrbisKernelMode)>::value &&
              sizeof(OrbisKernelMode) == sizeof(uint32_t), "Bound SDK open/mode declaration");
static_assert(O_RDONLY == 0 && O_DIRECTORY == 0x20000 && O_CLOEXEC == 0x100000,
              "BSD directory flags");
// SDK dirent.h defines d_fileno as d_ino after declaring a literal d_fileno
// member. Remove that inconsistent alias to check the actual declared fields.
#undef d_fileno
static_assert(offsetof(struct dirent, d_fileno) == 0 && offsetof(struct dirent, d_reclen) == 4 &&
              offsetof(struct dirent, d_type) == 6 && offsetof(struct dirent, d_namlen) == 7 &&
              offsetof(struct dirent, d_name) == 8 && sizeof(struct dirent) == 264,
              "Public OpenOrbis/FreeBSD directory record layout");
extern "C" int ps4jvm_fs_kernel_open(const char* p, int f, uint32_t m) { return sceKernelOpen(p, f, m); }
extern "C" int ps4jvm_fs_kernel_close(int fd) { return sceKernelClose(fd); }
extern "C" int ps4jvm_fs_kernel_getdents(int fd, char* p, int n) { return sceKernelGetdents(fd, p, n); }
extern "C" size_t ps4jvm_fs_kernel_read(int fd, void* p, size_t n) { return sceKernelRead(fd, p, n); }
extern "C" size_t ps4jvm_fs_kernel_write(int fd, const void* p, size_t n) { return sceKernelWrite(fd, p, n); }
extern "C" int ps4jvm_fs_kernel_access(const char* p, int mode, int* error) {
    int* slot = ps4jvm_fs_kernel_errno();
    if (!slot) { *error = 5; return -1; } // EIO: no usable kernel errno TLS.
    const int previous = *slot;
    *slot = 0;
    const int result = access(p, mode);
    *error = *slot;
    *slot = previous;
    return result;
}
