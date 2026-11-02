/* Desktop boundary tests for the actual query adapter. The injected counters
 * are fixtures, not measurements or evidence of an Orbis memory allowance. */
#include "orbis_memory.h"
#include <assert.h>
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
static int mode;
extern "C" size_t ps4j_page_size() { return 16384; }
extern "C" int sysctlbyname(const char* name, void* output, size_t* bytes, const void* input, size_t input_bytes) {
    assert(input == NULL && input_bytes == 0 && *bytes == 8);
    if (mode == 1) { errno = ENOENT; return -1; }
    if (mode == 2 && !strcmp(name, "hw.physmem64")) { errno = ENOENT; return -1; }
    if (mode == 3) { *bytes = 3; return 0; }
    if (mode == 4) { static_cast<uint64_t*>(output)[1] = 0; return 0; }
    if (mode == 5 && !strcmp(name, "vm.stats.vm.v_free_count")) { errno = EPERM; return -1; }
    if (mode == 6 && (!strcmp(name, "vm.stats.vm.v_cache_count") || !strcmp(name, "vm.stats.vm.v_inactive_count"))) {
        errno = ENOENT; return -1;
    }
    uint64_t value = !strncmp(name, "hw.", 3) ? UINT64_C(2147483648) :
        !strcmp(name, "vm.stats.vm.v_free_count") ? 1000 : 100;
    if (mode == 7 && !strcmp(name, "vm.stats.vm.v_free_count")) value = UINT64_MAX;
    if (mode == 8 && !strncmp(name, "hw.", 3)) value = 0;
    if (mode == 2) { uint32_t small = static_cast<uint32_t>(value); memcpy(output, &small, 4); *bytes = 4; }
    else { memcpy(output, &value, 8); *bytes = 8; }
    return 0;
}
int main() {
    Ps4jvmMemoryReport report = {};
    assert(ps4jvm_query_memory(NULL) == EINVAL);
    assert(ps4jvm_physical_memory(NULL) == EINVAL);
    mode = 0; assert(ps4jvm_query_memory(&report) == 0);
    assert(report.canaries_intact && report.physical_width == 8 && report.available_bytes == UINT64_C(1200) * 16384);
    mode = 1; assert(ps4jvm_query_memory(&report) == ENOENT && report.physical_bytes == 0 && report.available_bytes == 0);
    mode = 2; assert(ps4jvm_query_memory(&report) == 0 && report.physical_width == 4);
    assert(!strcmp(report.physical_node, "hw.physmem"));
    mode = 3; assert(ps4jvm_query_memory(&report) == EPROTO && report.available_bytes == 0);
    mode = 4; assert(ps4jvm_query_memory(&report) == EFAULT && !report.canaries_intact);
    mode = 5; assert(ps4jvm_query_memory(&report) == EPERM && report.available_bytes == 0);
    mode = 6; assert(ps4jvm_query_memory(&report) == 0 && report.available_bytes == UINT64_C(1000) * 16384);
    mode = 7; assert(ps4jvm_query_memory(&report) == ERANGE && report.available_bytes == 0);
    mode = 8; assert(ps4jvm_query_memory(&report) == ERANGE && report.physical_bytes == 0);
    return 0;
}
