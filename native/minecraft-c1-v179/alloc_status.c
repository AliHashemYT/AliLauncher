/* Global allocator interposition is excluded from normal gameplay. */
#include <stdio.h>
void ps4java_native_alloc_json(FILE* f){
 fputs(",\"nativeAllocations\":{\"enabled\":false,\"measurementsAvailable\":false,\"reason\":\"global_hooks_removed_after_static_libc_realloc_malloc_reentrancy_deadlock\",\"scope\":\"not_zero_allocations_or_a_measured_native_heap_limit\"}",f);
}
