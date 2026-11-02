#ifndef PS4JAVA_ORBIS_OS_BRIDGE_H
#define PS4JAVA_ORBIS_OS_BRIDGE_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct Ps4jvmStackBounds {
    void *bottom;
    size_t bytes;
    uintptr_t current_address;
    int attr_init_code;
    int attr_snapshot_code;
    int attr_stack_code;
    int attr_destroy_code;
} Ps4jvmStackBounds;
/* Mirrors the upstream BSD Zero current_stack_region requirements. */
int ps4jvm_current_stack_bounds(Ps4jvmStackBounds *result);
/* No generated code or deliberate faults: reserve, RW, NONE, RW, release. */
int ps4jvm_heap_mapping_probe(size_t pages);
#ifdef __cplusplus
}
#endif
#endif
