#include "orbis_pool_probe.h"
#include "../ps4/runtime_host.h"
#include <stdint.h>
// The pinned SDK declares output pointers as scalar values. Keep the corrected
// declarations local; both imports are read-only and use native return codes.
extern "C" uint64_t ps4jvm_direct_capacity() __asm__("sceKernelGetDirectMemorySize");
extern "C" int ps4jvm_direct_available(uint64_t, uint64_t, uint64_t, uint64_t*, uint64_t*)
    __asm__("sceKernelAvailableDirectMemorySize");
extern "C" int ps4jvm_flexible_available(uint64_t*) __asm__("sceKernelAvailableFlexibleMemorySize");
namespace {
const uint64_t guard = UINT64_C(0x17238eb64af57bc9);
struct Output { uint64_t before=guard, value=UINT64_MAX, after=guard; };
bool valid(const Output& output) { return output.before == guard && output.after == guard; }
}
extern "C" int ps4jvm_pool_probe(Ps4jvmPoolReport* report) {
    if (!report) return -22;
    *report = {};
    const uint64_t page = ps4j_page_size();
    report->direct_capacity = ps4jvm_direct_capacity();
    Output address, size, flexible;
    report->direct_code = ps4jvm_direct_available(0, report->direct_capacity, page, &address.value, &size.value);
    report->flexible_code = ps4jvm_flexible_available(&flexible.value);
    report->canaries_intact = valid(address) && valid(size) && valid(flexible);
    if (!report->canaries_intact) return -14;
    if (report->direct_code || report->flexible_code) return 1;
    if (!page || !report->direct_capacity || report->direct_capacity % page ||
        size.value == UINT64_MAX || address.value == UINT64_MAX || flexible.value == UINT64_MAX ||
        address.value > report->direct_capacity || size.value > report->direct_capacity - address.value ||
        size.value % page || address.value % page || flexible.value % page) return 2;
    report->direct_largest_bytes = size.value;
    report->direct_largest_address = address.value;
    report->flexible_available = flexible.value;
    return 0;
}
