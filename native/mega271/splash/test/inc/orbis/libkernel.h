#pragma once
#include <stdint.h>
#include <stddef.h>
uint64_t sceKernelGetProcessTime(void);int32_t sceKernelUsleep(uint32_t);size_t sceKernelGetDirectMemorySize(void);
int32_t sceKernelAllocateDirectMemory(long long,long long,size_t,size_t,int,long long*);int32_t sceKernelMapDirectMemory(void**,size_t,int,int,long long,size_t);
int32_t sceKernelMunmap(void*,size_t);int32_t sceKernelReleaseDirectMemory(long long,size_t);
