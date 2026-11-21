/* AliLauncher integration by AliHashemYT. The embedded game links orbis-compat POSIX metadata. */
#pragma once
#include <stddef.h>
#include <sys/stat.h>

// Match the linked provider's SDK output, including the final 16-byte birth time.
static_assert(sizeof(struct stat) == 128, "unexpected embedded POSIX stat size");
static_assert(offsetof(struct stat, st_size) == 80, "unexpected embedded POSIX size offset");
static_assert(offsetof(struct stat, st_birthtim) == 112, "unexpected embedded POSIX birth time offset");

static inline int orbis_stat(const char* path, struct stat* result) {
    return ::stat(path, result);
}
static inline int orbis_fstat(int fd, struct stat* result) {
    return ::fstat(fd, result);
}
