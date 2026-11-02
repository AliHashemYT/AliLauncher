#ifndef PS4JVM_ORBIS_MEMORY_H
#define PS4JVM_ORBIS_MEMORY_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct Ps4jvmMemoryReport {
    unsigned schema;
    int physical_code, free_code, cache_code, inactive_code;
    unsigned physical_width, canaries_intact;
    uint64_t page_bytes, physical_bytes, available_bytes;
    uint64_t free_pages, cache_pages, inactive_pages;
    const char* physical_node;
} Ps4jvmMemoryReport;
/* Real read-only sysctl imports. Unsupported nodes never produce estimated RAM.
 * System memory counters do not establish the application's heap allowance. */
int ps4jvm_physical_memory(uint64_t* bytes);
int ps4jvm_query_memory(Ps4jvmMemoryReport* report);
#ifdef __cplusplus
}
#endif
#endif
