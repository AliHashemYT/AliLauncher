#pragma once
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
enum {
    PS4J_LWJGL_INVALID_PATH = -2001,
    PS4J_LWJGL_INVALID_HANDLE = -2002,
    PS4J_LWJGL_REGISTRY_FULL = -2003,
    PS4J_LWJGL_INVALID_SYMBOL = -2004
};
/* These APIs accept Orbis module handles, never Unix dlopen pointers. Paths must
 * be absolute .sprx/.prx paths. Callers must stop use of every function pointer
 * and unregister callbacks before close; a JVM-used module should be retained
 * until application exit. Module operations are serialized internally. */
int32_t ps4j_lwjgl_module_open(const char *path, int32_t *module_result);
int ps4j_lwjgl_module_symbol(int32_t module, const char *symbol, void **address);
int ps4j_lwjgl_module_close(int32_t module);
/* Returns required UTF-8 size including NUL, or zero for an unknown handle.
 * Writes only when the complete path fits. handle 0 (process) is unsupported. */
size_t ps4j_lwjgl_module_path(int32_t module, char *buffer, size_t capacity);
#ifdef __cplusplus
}
#endif
