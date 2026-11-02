#pragma once
#include <stdint.h>
#include <stddef.h>
#include <sys/types.h>
enum{ORBIS_VIDEO_USER_MAIN=-1,ORBIS_VIDEO_OUT_BUS_MAIN=0,ORBIS_VIDEO_OUT_FLIP_VSYNC=1};
struct OrbisVideoOutBufferAttribute{int width,height,pixelPitch;};
struct OrbisVideoOutFlipStatus{int64_t flipArg;};
extern "C" {
uint64_t sceKernelGetProcessTime();size_t sceKernelGetDirectMemorySize();
int sceKernelAllocateDirectMemory(off_t,off_t,size_t,size_t,int,off_t*);
int sceKernelMapDirectMemory(void**,size_t,int,int,off_t,size_t);
int sceKernelReleaseDirectMemory(off_t,size_t);int sceKernelMunmap(void*,size_t);int sceKernelUsleep(uint32_t);
void sceVideoOutSetBufferAttribute(OrbisVideoOutBufferAttribute*,int,int,int,int,int,int);
int sceVideoOutSetFlipRate(int,int);
}
