#ifndef PS4JAVA_GPU_FAULT_REFERENCE_PLATFORM_H
#define PS4JAVA_GPU_FAULT_REFERENCE_PLATFORM_H
#include <stddef.h>
#include <stdint.h>
/* Injected PC syscall endpoints; no kernel call or GPU result. */
int64_t sceKernelWrite(int,const void*,size_t);
int fault_reference_kill(int,int);
int fault_reference_getpid(void);
int fault_reference_fsync(int);
#define kill fault_reference_kill
#define getpid fault_reference_getpid
#define fsync fault_reference_fsync
#endif
