#ifndef PS4JVM_LIBJAVA_ORBIS_IO_H
#define PS4JVM_LIBJAVA_ORBIS_IO_H
#include <stdint.h>
// Translated fields used by OpenJDK. Never pass this structure to a syscall.
typedef struct Ps4jvmIoTimespec { int64_t tv_sec, tv_nsec; } Ps4jvmIoTimespec;
typedef struct Ps4jvmIoStat {
    uint32_t st_mode;
    int64_t st_size;
    Ps4jvmIoTimespec st_atim, st_mtim;
} Ps4jvmIoStat;
#ifdef __cplusplus
extern "C" {
#endif
int ps4jvm_io_fstat(int fd, Ps4jvmIoStat* output);
int ps4jvm_io_stat(const char* path, Ps4jvmIoStat* output);
int ps4jvm_io_set_times(const char* path, int64_t access_seconds, int64_t access_micros,
                      int64_t modified_seconds, int64_t modified_micros);
// OpenJDK's comparison API returns equality when either metadata read fails.
int ps4jvm_io_compare_modified(const char* first, const char* second);
int ps4jvm_io_pending(int fd, int* output);
#ifdef __cplusplus
}
#endif
#endif
