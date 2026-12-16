#pragma once
#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>
enum{ORBIS_KERNEL_WB_ONION=0,ORBIS_KERNEL_PROT_CPU_RW=3};
size_t sceKernelGetDirectMemorySize();
int32_t sceKernelAllocateDirectMemory(off_t,size_t,size_t,size_t,int,off_t*);
int32_t sceKernelMapDirectMemory(void**,size_t,int,int,off_t,size_t);
int32_t sceKernelMprotect(const void*,size_t,int);
int32_t sceKernelMunmap(void*,size_t);
int32_t sceKernelReleaseDirectMemory(off_t,size_t);
