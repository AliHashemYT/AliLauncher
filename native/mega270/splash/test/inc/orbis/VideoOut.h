#pragma once
#include <stdint.h>
#include <stddef.h>
typedef int32_t OrbisUserServiceUserId;
typedef struct{char x[64];}OrbisVideoOutBufferAttribute;
typedef struct{int64_t flipArg;int32_t numFlipPending;}OrbisVideoOutFlipStatus;
enum{ORBIS_VIDEO_USER_MAIN=255,ORBIS_VIDEO_OUT_BUS_MAIN=0,ORBIS_VIDEO_OUT_FLIP_VSYNC=1};
void sceVideoOutSetBufferAttribute(void*,uint32_t,uint32_t,uint32_t,uint32_t,uint32_t,uint32_t);
int32_t sceVideoOutSetFlipRate(int32_t,int32_t);
