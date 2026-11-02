#include <jni.h>
#include <ffi.h>
#include <stddef.h>
#include <stdint.h>
_Static_assert(sizeof(void *) == 8, "Orbis pointer ABI");
_Static_assert(sizeof(long) == 8, "Orbis LP64");
_Static_assert(sizeof(jlong) == 8 && sizeof(jint) == 4, "JNI integer ABI");
_Static_assert(sizeof(ffi_arg) == 8, "libffi x86-64 argument ABI");
_Static_assert(FFI_DEFAULT_ABI == FFI_UNIX64, "libffi native calling convention");
_Static_assert(sizeof(ffi_cif) == 32, "libffi CIF layout");
_Static_assert(offsetof(ffi_cif, nargs) == 4 && offsetof(ffi_cif, arg_types) == 8,
               "libffi CIF offsets consumed by LWJGL");
