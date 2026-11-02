/* Bounded module view from the public OpenOrbis interface, not SDK binaries. */
#pragma once
#include <stdint.h>
#include <stddef.h>
typedef struct {uint64_t start;uint32_t bytes;int32_t protection;} GpuModuleSegment;
typedef struct {
    uint64_t size;
    char name[256];
    GpuModuleSegment segments[4];
    uint32_t segmentCount;
    uint8_t fingerprint[20];
} GpuModuleInfo;
_Static_assert(sizeof(GpuModuleInfo)==352 && offsetof(GpuModuleInfo,segmentCount)==328,"Public Orbis module layout");
#ifdef PS4JAVA_GPU_SUBMISSION_REFERENCE
extern int32_t raw_gpu_module_info(uint32_t,GpuModuleInfo*);
#else
extern int32_t raw_gpu_module_info(uint32_t,GpuModuleInfo*) __asm__("sceKernelGetModuleInfo");
#endif
