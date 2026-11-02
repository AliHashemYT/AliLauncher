#include "orbis_memory.h"
#include "../ps4/runtime_host.h"
#include <errno.h>
#include <stddef.h>
#include <string.h>

/* The pinned SDK exports this BSD libc interface but lacks sys/sysctl.h.
 * Match FreeBSD's five-argument read-only interface; no raw syscall numbers. */
extern "C" int sysctlbyname(const char*, void*, size_t*, const void*, size_t);
namespace {
const uint64_t guard = UINT64_C(0x96B327AC1048EF5D);
struct Counter { uint64_t before, value, after; };
static_assert(offsetof(Counter, value) == 8 && offsetof(Counter, after) == 16,
              "Native query output must have adjacent canaries");
int counter(const char* name, uint64_t* value, unsigned* width, bool* intact) {
    Counter raw = {guard, 0, guard};
    size_t bytes = sizeof(raw.value);
    errno = 0;
    const int result = sysctlbyname(name, &raw.value, &bytes, NULL, 0);
    const int saved_errno = errno;
    *intact = *intact && raw.before == guard && raw.after == guard;
    if (!*intact) return EFAULT;
    if (result) return saved_errno > 0 ? saved_errno : EIO;
    if (bytes == 4) {
        uint32_t small = 0;
        memcpy(&small, &raw.value, sizeof(small));
        *value = small;
    } else if (bytes == 8) *value = raw.value;
    else return EPROTO;
    *width = static_cast<unsigned>(bytes);
    return 0;
}
bool absent(int code) { return code == ENOENT || code == ENOTSUP || code == ENOSYS; }
int physical(uint64_t* bytes, unsigned* width, const char** node, bool* intact) {
    *bytes = 0; *width = 0; *node = "hw.physmem64";
    int code = counter(*node, bytes, width, intact);
    if (absent(code)) {
        *node = "hw.physmem";
        code = counter(*node, bytes, width, intact);
    }
    const size_t page = ps4j_page_size();
    if (!code && (!page || !*bytes || *bytes % page)) code = ERANGE;
    if (code) *bytes = 0;
    return code;
}
}
extern "C" int ps4jvm_physical_memory(uint64_t* bytes) {
    if (!bytes) return EINVAL;
    unsigned width = 0; const char* node = NULL; bool intact = true;
    return physical(bytes, &width, &node, &intact);
}
extern "C" int ps4jvm_query_memory(Ps4jvmMemoryReport* report) {
    if (!report) return EINVAL;
    memset(report, 0, sizeof(*report));
    report->schema = 1; report->page_bytes = ps4j_page_size();
    report->free_code = report->cache_code = report->inactive_code = ENOSYS;
    bool intact = true;
    report->physical_code = physical(&report->physical_bytes, &report->physical_width,
                                     &report->physical_node, &intact);
    report->canaries_intact = intact;
    if (report->physical_code) return report->physical_code;
    unsigned width = 0;
    report->free_code = counter("vm.stats.vm.v_free_count", &report->free_pages, &width, &intact);
    report->cache_code = counter("vm.stats.vm.v_cache_count", &report->cache_pages, &width, &intact);
    report->inactive_code = counter("vm.stats.vm.v_inactive_count", &report->inactive_pages, &width, &intact);
    report->canaries_intact = intact;
    if (!intact) return EFAULT;
    if (report->free_code) return report->free_code;
    if (report->cache_code && !absent(report->cache_code)) return report->cache_code;
    if (report->inactive_code && !absent(report->inactive_code)) return report->inactive_code;
    // Cache/inactive nodes can be absent on a kernel variant. Never invent them.
    if (report->cache_code) report->cache_pages = 0;
    if (report->inactive_code) report->inactive_pages = 0;
    const uint64_t pages = report->physical_bytes / report->page_bytes;
    if (report->free_pages > pages || report->cache_pages > pages - report->free_pages ||
        report->inactive_pages > pages - report->free_pages - report->cache_pages) return ERANGE;
    report->available_bytes = (report->free_pages + report->cache_pages + report->inactive_pages) * report->page_bytes;
    return 0;
}
