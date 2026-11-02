#ifndef PS4JAVA_RUNTIME_HOST_H
#define PS4JAVA_RUNTIME_HOST_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Concrete Orbis primitives for the future OpenJDK/Mesa ports; this is not libjvm. */
size_t ps4j_page_size(void);
void* ps4j_reserve(size_t bytes);
int ps4j_protect(void* address, size_t bytes, int read, int write, int execute);
int ps4j_release(void* address, size_t bytes);
int ps4j_monotonic_nanos(uint64_t* value);
int ps4j_wall_millis(uint64_t* value);
int32_t ps4j_load_module(const char* absolute_path);
int ps4j_module_symbol(int32_t module, const char* symbol, void** address);
int ps4j_unload_module(int32_t module);
#ifdef __cplusplus
}
#endif
#endif
