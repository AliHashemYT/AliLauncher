#ifndef PS4JAVA_ORBIS_MODULE_BRIDGE_H
#define PS4JAVA_ORBIS_MODULE_BRIDGE_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* These are project-owned opaque tokens, never dlopen handles or raw ELFs. */
void* ps4jvm_module_open(const char* absolute_prx_path);
int ps4jvm_module_lookup(void* token, const char* symbol, void** address);
int ps4jvm_module_close(void* token);
/* The embedding launcher supplies the actual loaded libjvm Orbis module ID.
 * It remains owned by the launcher and cannot be unloaded through this bridge. */
int ps4jvm_set_bootstrap_module(int32_t module);
void* ps4jvm_bootstrap_module(void);
int ps4jvm_address_module(const void* address, char* name, size_t name_bytes,
                         int32_t* module, uintptr_t* module_base);
int ps4jvm_address_is_bootstrap(const void* address);
#ifdef __cplusplus
}
#endif
#endif
