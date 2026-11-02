/* Desktop reference only: LWJGL's MSVC WindowsConfig maps inline to
 * __forceinline, while LLVM-MinGW defines that spelling as extern inline.
 * Preserve the intended forced-inline semantics without adding extern to
 * upstream static inline functions. This header is never used on Orbis. */
#pragma once
/* Parse MinGW's own forced-inline helpers with its original extern-inline
 * spelling before applying the upstream MSVC configuration to LWJGL code. */
#include <windows.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdint.h>
#undef __forceinline
#define __forceinline __inline__ __attribute__((__always_inline__, __gnu_inline__))
