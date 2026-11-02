#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <assert.h>
extern void ps4java_permission_probe(void);
extern void ps4java_permission_json(FILE*);
static _Alignas(8192) unsigned char memory[16384];static int mode,protect_calls,release_calls,queries;
void* mmap(void* a,size_t bytes,int p,int f,int fd,int64_t off){assert(!a&&bytes==16384&&p==3&&f==0x1002&&fd==-1&&off==0);if(mode==1){errno=ENOMEM;return (void*)(uintptr_t)UINTPTR_MAX;}return memory;}
int mprotect(void* a,size_t bytes,int p){assert(a==memory&&bytes==16384);++protect_calls;assert(p==(protect_calls==1?5:3));if(mode==2&&p==5){errno=EACCES;return -1;}return 0;}
int munmap(void* a,size_t bytes){assert(a==memory&&bytes==16384);++release_calls;return 0;}
int sceKernelQueryMemoryProtection(void* p,void** start,void** end,int32_t* protection){assert(p==memory);++queries;*start=memory;*end=memory+sizeof(memory);*protection=5;if(mode==3)start[3]=(void*)(uintptr_t)9;return 0;}
int main(int argc,char**argv){assert(argc==2);mode=atoi(argv[1]);errno=75;ps4java_permission_probe();assert(errno==75);assert(release_calls==(mode==1?0:1));assert(protect_calls==(mode==1?0:2));assert(queries==((mode==1||mode==2)?0:1));fputs("{\"reference\":true",stdout);ps4java_permission_json(stdout);puts("}");return 0;}
