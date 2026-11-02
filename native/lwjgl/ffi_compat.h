/* LWJGL exposes unsupported architecture ABIs as -1. Use the built libffi's
 * actual x86-64 structures, constants and prototypes, rather than its older
 * bundled header. These names have no implementation on an x86-64 Orbis JVM. */
#pragma once
#include <ffi.h>
#define FFI_SYSV (-1)
#define FFI_STDCALL (-1)
#define FFI_THISCALL (-1)
#define FFI_FASTCALL (-1)
#define FFI_MS_CDECL (-1)
#define FFI_PASCAL (-1)
#define FFI_REGISTER (-1)
#define FFI_VFP (-1)
