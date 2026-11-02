#pragma once
/* Public MIT OrbisGL mouse layout reference, commit
 * 3f871971ffdc4c32d9b6739269d780f62830ce44. Complete license is alongside this
 * file in ORBisGL-LICENSE.txt. Project declarations use explicit padding and a
 * one-byte connection flag. The public shadPS4 prototype independently confirms
 * that sceMouseClose takes the handle. No emulator implementation is copied. */
#include <stdint.h>
#include <stddef.h>
typedef struct {uint8_t behavior_flag,reserved[7];} Ps4JavaMouseOpenParam;
typedef struct {
    uint64_t timestamp;uint8_t connected,padding[3];uint32_t buttons;
    int32_t dx,dy,wheel,tilt;uint8_t reserved[8];
} Ps4JavaNativeMouseData;
#ifdef __cplusplus
extern "C" {
static_assert(sizeof(Ps4JavaNativeMouseData)==40 && offsetof(Ps4JavaNativeMouseData,buttons)==12,"mouse ABI");
#else
_Static_assert(sizeof(Ps4JavaNativeMouseData)==40 && offsetof(Ps4JavaNativeMouseData,buttons)==12,"mouse ABI");
#endif
int32_t sceMouseInit(void);
int32_t sceMouseOpen(int32_t,int32_t,int32_t,const Ps4JavaMouseOpenParam*);
int32_t sceMouseClose(int32_t);
int32_t sceMouseRead(int32_t,Ps4JavaNativeMouseData*,int32_t);
#ifdef __cplusplus
}
#endif
