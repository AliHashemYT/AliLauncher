#pragma once
#include <stddef.h>
#define PROT_NONE 0
#define MAP_FAILED ((void*)-1)
extern "C" void* mmap(void*,size_t,int,int,int,long long);
extern "C" int munmap(void*,size_t);
