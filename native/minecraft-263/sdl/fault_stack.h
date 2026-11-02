#pragma once
#include <stdint.h>
#include <stddef.h>
#include "orbis_signal_context.h"
#ifdef __cplusplus
extern "C" {
#endif
void ali_sdl_fault_stack_configure(int,uintptr_t,size_t);
void ali_sdl_fault_stack(const Ps4jvmSignalContext*);
size_t ali_sdl_collect_frames(const Ps4jvmSignalContext*,uintptr_t,size_t,uintptr_t*,size_t);
#ifdef __cplusplus
}
#endif
