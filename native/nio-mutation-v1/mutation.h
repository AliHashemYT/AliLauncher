#ifndef PS4JAVA_NIO_MUTATION_V1_H
#define PS4JAVA_NIO_MUTATION_V1_H
#include "../libnio/orbis_metadata.h"
#include "../openjdk/orbis_file_stat.h"
extern "C" {
// Kernel seam returns zero or a positive BSD errno. No ambient errno escapes.
int ps4jvm_mut_kernel_mkdir(const char*, uint32_t);
int ps4jvm_mut_kernel_rmdir(const char*);
int ps4jvm_mut_kernel_unlink(const char*);
int ps4jvm_mut_kernel_rename(const char*, const char*);
int ps4jvm_mut_kernel_chmod(const char*, uint32_t);
int ps4jvm_mut_kernel_lstat(const char*, Ps4jvmNativeStat*);
int ps4jvm_mut_mkdir(const char*, uint32_t);
int ps4jvm_mut_rmdir(const char*);
int ps4jvm_mut_unlink(const char*);
int ps4jvm_mut_rename(const char*, const char*);
int ps4jvm_mut_chmod(const char*, uint32_t);
int ps4jvm_mut_lstat(const char*, Ps4jvmNioMetadata*);
}
#endif
