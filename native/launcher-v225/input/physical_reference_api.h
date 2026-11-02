#pragma once
#include <stdint.h>
enum { ORBIS_SYSMODULE_MOUSE=0x00000007 };
extern "C" {
int32_t sceKeyboardInit();
int32_t sceKeyboardOpen(int32_t,int32_t,int32_t,void*);
int32_t sceKeyboardClose(int32_t);
int32_t sceSysmoduleLoadModule(uint16_t);
uint64_t sceKernelGetProcessTime();
}
