#include <ffi.h>
#include <stdint.h>
_Static_assert(sizeof(void*) == 8, "Orbis pointer width");
_Static_assert(sizeof(long) == 8, "Orbis System V long width");
_Static_assert(sizeof(size_t) == 8, "Orbis size_t width");
_Static_assert(sizeof(double) == 8, "Orbis double width");
_Static_assert(sizeof(long double) == 16, "Orbis long double width");
_Static_assert(_Alignof(long double) == 16, "Orbis long double alignment");
_Static_assert(sizeof(ffi_arg) == 8, "libffi return storage width");
_Static_assert(FFI_DEFAULT_ABI == FFI_UNIX64, "Orbis uses System V AMD64");
#if !defined(__ELF__) || !defined(__FreeBSD__) || !defined(__x86_64__)
#error This configuration is only for the OpenOrbis ELF target
#endif
