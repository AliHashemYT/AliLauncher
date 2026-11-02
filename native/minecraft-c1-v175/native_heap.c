/* Public OpenOrbis libc heap contract; bounded native arena, separate from Java direct heap. */
#include <stddef.h>
#include <stdio.h>
__attribute__((visibility("default"))) size_t sceLibcHeapSize=256ULL*1024*1024;
__attribute__((visibility("default"))) unsigned sceLibcHeapExtendedAlloc=1;
void ps4java_native_heap_json(FILE* f){fprintf(f,",\"nativeHeapPolicy\":{\"requestedArenaBytes\":268435456,\"extendedAllocationRequested\":true,\"exportsVerifiedInElf\":true,\"actualLibcLimitVerified\":false}");}
