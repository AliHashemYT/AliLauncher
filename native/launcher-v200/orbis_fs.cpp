#include "orbis_fs.h"
#include "kernel_api.h"
#include <atomic>
#include <errno.h>
#include <string.h>
#include <limits.h>

namespace {
constexpr size_t path_bytes = 4096, directory_bytes = 8192;
constexpr uint64_t guard = UINT64_C(0x6ea9bf4037c18d25);
constexpr int directory_flags = 0x20000 | 0x100000; // checked against SDK in kernel_api.cpp
struct Directory {
    uint64_t generation;
    int fd;
    bool used, eof;
    int failed;
    size_t cursor, count;
    uint64_t before;
    unsigned char data[directory_bytes];
    uint64_t after;
};
Directory directories[PS4JVM_NIO_FS_DIRECTORY_LIMIT]{};
std::atomic_flag directory_lock = ATOMIC_FLAG_INIT;
struct Lock {
    Lock() { while (directory_lock.test_and_set(std::memory_order_acquire)) {} }
    ~Lock() { directory_lock.clear(std::memory_order_release); }
};
int path_error(const char* path) {
    if (!path) return EFAULT;
    if (!path[0]) return ENOENT;
    return memchr(path, 0, path_bytes) ? 0 : ENAMETOOLONG;
}
int kernel_error(uint32_t code) {
    return (code & 0xffff0000U) == 0x80020000U && (code & 0xffffU)
        ? static_cast<int>(code & 0xffffU) : EIO;
}
Directory* lookup(uint64_t token) {
    const uint64_t index = token & 255U, generation = token >> 8;
    if (!index || index > PS4JVM_NIO_FS_DIRECTORY_LIMIT || !generation) return nullptr;
    Directory& d = directories[index - 1];
    return d.used && d.generation == generation ? &d : nullptr;
}
// Read fields with memcpy: kernel records are packed to four-byte boundaries.
uint16_t u16(const unsigned char* p) { uint16_t v; memcpy(&v, p, sizeof(v)); return v; }
uint32_t u32(const unsigned char* p) { uint32_t v; memcpy(&v, p, sizeof(v)); return v; }
int validate(const unsigned char* data, size_t bytes) {
    for (size_t at = 0; at < bytes;) {
        if (bytes - at < 8) return EPROTO;
        const unsigned char* record = data + at;
        const size_t length = u16(record + 4), names = record[7];
        if (length < 8 || (length & 3) || length > bytes - at) return EPROTO;
        if (u32(record)) {
            if (!names || names + 9 > length || record[8 + names] != 0) return EPROTO;
            for (size_t i = 0; i < names; ++i)
                if (!record[8 + i] || record[8 + i] == '/') return EPROTO;
        }
        at += length;
    }
    return 0;
}
int transfer(bool write, int fd, void* data, int bytes, int* done) {
    if (!done) return EINVAL;
    *done = 0;
    if (fd < 0) return EBADF;
    if (bytes < 0) return EINVAL;
    if (!data && bytes) return EFAULT;
    size_t result = 0;
    for (unsigned attempt = 0; attempt < 4; ++attempt) {
        result = write ? ps4jvm_fs_kernel_write(fd, data, static_cast<size_t>(bytes))
                       : ps4jvm_fs_kernel_read(fd, data, static_cast<size_t>(bytes));
        if (result <= static_cast<size_t>(bytes)) { *done = static_cast<int>(result); return 0; }
        // SDK declares size_t. Accept only a zero- or sign-extended encoded
        // kernel error; an out-of-range positive count is a protocol error.
        const uint32_t low = static_cast<uint32_t>(result);
        if (result != static_cast<size_t>(low) &&
            result != static_cast<size_t>(static_cast<int64_t>(static_cast<int32_t>(low)))) return EPROTO;
        if ((low & 0xffff0000U) != 0x80020000U || !(low & 0xffffU)) return EPROTO;
        const int error = kernel_error(low);
        if (error != EINTR || attempt == 3) return error;
    }
    return EIO;
}
}
extern "C" int ps4jvm_fs_access(const char* path, int mode) {
    const int error = path_error(path);
    if (error) return error;
    if (mode < 0 || (mode & ~7)) return EINVAL;
    for (unsigned attempt = 0; attempt < 4; ++attempt) {
        int supplied_errno = 0;
        const int result = ps4jvm_fs_kernel_access(path, mode, &supplied_errno);
        if (!result) return 0;
        if (result != -1 || supplied_errno <= 0 || supplied_errno > 0xffff) return EIO;
        if (supplied_errno != EINTR || attempt == 3) return supplied_errno;
    }
    return EIO;
}
extern "C" int ps4jvm_fs_open(const char* path, int flags, int mode, int* fd) {
    if (!fd) return EINVAL;
    *fd = -1;
    const int error = path_error(path);
    if (error) return error;
    // Java Files.copy passes stat.mode, including S_IFREG. Only permission bits
    // are creation permissions; preserve flags (especially O_EXCL/O_NOFOLLOW).
    if (mode < 0 || (mode & ~0177777)) return EINVAL;
    mode &= 07777;
    for (unsigned attempt = 0; attempt < 4; ++attempt) {
        const int result = ps4jvm_fs_kernel_open(path, flags, static_cast<uint32_t>(mode));
        if (result >= 0) { *fd = result; return 0; }
        const int code = kernel_error(static_cast<uint32_t>(result));
        if (code != EINTR || attempt == 3) return code;
    }
    return EIO;
}
extern "C" int ps4jvm_fs_close(int fd) {
    if (fd < 0) return EBADF;
    // Never retry close: an interrupted close must not close a reused fd.
    const int result = ps4jvm_fs_kernel_close(fd);
    return !result ? 0 : kernel_error(static_cast<uint32_t>(result));
}
extern "C" int ps4jvm_fs_read(int fd, void* data, int bytes, int* done) {
    return transfer(false, fd, data, bytes, done);
}
extern "C" int ps4jvm_fs_write(int fd, const void* data, int bytes, int* done) {
    return transfer(true, fd, const_cast<void*>(data), bytes, done);
}
extern "C" int ps4jvm_fs_opendir(const char* path, uint64_t* token) {
    if (!token) return EINVAL;
    *token = 0;
    const int error = path_error(path);
    if (error) return error;
    Lock lock;
    // Reserve a slot before opening; capacity failure cannot leak a descriptor.
    for (size_t i = 0; i < PS4JVM_NIO_FS_DIRECTORY_LIMIT; ++i) {
        Directory& d = directories[i];
        if (d.used || d.generation == (UINT64_MAX >> 8)) continue;
        int fd = -1;
        const int code = ps4jvm_fs_open(path, directory_flags, 0, &fd);
        if (code) return code;
        ++d.generation;
        d.fd = fd; d.used = true; d.eof = false; d.failed = 0; d.cursor = d.count = 0;
        d.before = d.after = guard;
        *token = (d.generation << 8) | (i + 1);
        return 0;
    }
    return EMFILE;
}
extern "C" int ps4jvm_fs_readdir(uint64_t token, char* output, size_t capacity, size_t* bytes) {
    if (bytes) *bytes = 0;
    if (!output || !bytes || capacity < PS4JVM_NIO_FS_NAME_BYTES) return EINVAL;
    output[0] = 0;
    Lock lock;
    Directory* d = lookup(token);
    if (!d) return EBADF;
    if (d->failed) return d->failed;
    // Bounded progress even if a broken source returns only deleted records.
    for (unsigned batch = 0; batch < 64; ++batch) {
        while (d->cursor < d->count) {
            const unsigned char* record = d->data + d->cursor;
            d->cursor += u16(record + 4); // entire batch was validated first
            if (!u32(record)) continue;
            *bytes = record[7];
            memcpy(output, record + 8, *bytes + 1);
            return 0;
        }
        if (d->eof) return 0;
        d->cursor = d->count = 0;
        int result = 0;
        for (unsigned attempt = 0; attempt < 4; ++attempt) {
            result = ps4jvm_fs_kernel_getdents(d->fd, reinterpret_cast<char*>(d->data), directory_bytes);
            if (d->before != guard || d->after != guard) { d->failed = EFAULT; return EFAULT; }
            if (result >= 0 || kernel_error(static_cast<uint32_t>(result)) != EINTR) break;
        }
        if (result < 0) return kernel_error(static_cast<uint32_t>(result));
        if (!result) { d->eof = true; return 0; }
        if (static_cast<size_t>(result) > directory_bytes) { d->failed = EPROTO; return EPROTO; }
        const int code = validate(d->data, static_cast<size_t>(result));
        if (code) { d->failed = code; return code; }
        d->count = static_cast<size_t>(result);
    }
    return EAGAIN;
}
extern "C" int ps4jvm_fs_closedir(uint64_t token) {
    Lock lock;
    Directory* d = lookup(token);
    if (!d) return EBADF;
    const int fd = d->fd;
    d->used = false; d->fd = -1; d->cursor = d->count = 0;
    // Invalidate even on error; retaining/retrying could close a reused fd.
    return ps4jvm_fs_close(fd);
}
