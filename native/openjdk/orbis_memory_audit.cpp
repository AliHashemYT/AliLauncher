#include "orbis_memory_audit.h"
#include <errno.h>
#include <limits.h>
#include <string.h>

/* The pinned SDK exports these BSD interfaces but supplies Linux mman flags.
 * Declare the ABI without borrowing those constants. The first case tests the
 * bundled MAP_ANON value; the second tests FreeBSD's actual anonymous bit.
 * OpenOrbis/musl's PS4 wrappers forward these calls without flag conversion. */
extern "C" int sysctl(const int*, unsigned, void*, size_t*, const void*, size_t);
extern "C" int getpagesize(void);
extern "C" void* mmap(void*, size_t, int, int, int, int64_t);
extern "C" int mprotect(void*, size_t, int);
extern "C" int munmap(void*, size_t);

namespace {
const uint64_t guard = UINT64_C(0xD52B8914A374CF06);
const size_t maximum_bytes = 32U * 1024U * 1024U;
const int private_flag = 2, fixed_flag = 16;
const int protection_none = 0, protection_rw = 3;
struct GuardedValue { uint64_t before, value, after; };
struct GuardedLength { uint64_t before; size_t value; uint64_t after; };
static_assert(sizeof(size_t) == 8, "Orbis memory audit requires a 64-bit ABI");
static_assert(offsetof(GuardedValue, value) == 8 && offsetof(GuardedValue, after) == 16,
              "Query canaries must immediately surround the bounded output");
static_assert(offsetof(GuardedLength, value) == 8 && offsetof(GuardedLength, after) == 16,
              "Query length canaries must immediately surround size_t");

int saved_error(int native_return, int saved_errno) {
    if (native_return == 0) return 0;
    return saved_errno > 0 ? saved_errno : EIO;
}
int protect(void* address, size_t bytes, int protection) {
    errno = 0;
    const int native_return = mprotect(address, bytes, protection);
    return saved_error(native_return, errno);
}
int release(void* address, size_t bytes) {
    errno = 0;
    const int native_return = munmap(address, bytes);
    return saved_error(native_return, errno);
}
bool valid_page(uint64_t page) {
    return page >= 4096 && page <= 2U * 1024U * 1024U && !(page & (page - 1));
}
void query(int leaf, uint64_t runtime_page, Ps4jvmMemoryQueryCase* result) {
    memset(result, 0, sizeof(*result));
    result->mib[0] = 6; // CTL_HW in FreeBSD 9 sys/sys/sysctl.h.
    result->mib[1] = leaf;
    GuardedValue raw = {guard, 0, guard};
    GuardedLength length = {guard, sizeof(raw.value), guard};
    errno = 0;
    result->native_return = sysctl(result->mib, 2, &raw.value, &length.value, NULL, 0);
    const int call_errno = errno;
    result->canaries_intact = raw.before == guard && raw.after == guard &&
                               length.before == guard && length.after == guard;
    result->call_code = saved_error(result->native_return, call_errno);
    if (!result->canaries_intact) { result->validation_code = EFAULT; return; }
    if (result->call_code) { result->validation_code = result->call_code; return; }
    if (length.value != 4 && length.value != 8) { result->validation_code = EPROTO; return; }
    result->width = static_cast<unsigned>(length.value);
    if (length.value == 4) {
        uint32_t small = 0;
        memcpy(&small, &raw.value, sizeof(small));
        result->value = small;
    } else result->value = raw.value;
    if (leaf == 7) {
        // Require independent runtime page-size agreement before interpreting
        // candidate memory counters as byte totals.
        if (!valid_page(result->value) || result->value != runtime_page)
            result->validation_code = ERANGE;
    } else if (!valid_page(runtime_page) || !result->value || result->value % runtime_page) {
        result->validation_code = ERANGE;
    }
    if (result->validation_code) result->value = 0;
}
uint8_t byte_pattern(size_t offset) {
    return static_cast<uint8_t>((offset * 131U + 17U) ^ (offset >> 12));
}
int mapping_impl(size_t bytes, size_t page, unsigned anon, Ps4jvmMappingAuditCase* result) {
    memset(result, 0, sizeof(*result));
    result->anonymous_flag = anon;
    result->commit_code = result->protect_none_code = result->reset_code = ENOSYS;
    result->recommit_code = result->release_code = ENOSYS;
    errno = 0;
    void* address = mmap(NULL, bytes, protection_none, private_flag | anon, -1, 0);
    result->reserve_code = address == reinterpret_cast<void*>(UINTPTR_MAX) || !address
        ? (errno > 0 ? errno : ENOMEM) : 0;
    if (result->reserve_code) return result->reserve_code;
    result->address = reinterpret_cast<uintptr_t>(address);
    result->reserved_bytes = bytes;
    int code = 0;
    if (result->address % page || result->address > UINTPTR_MAX - bytes) {
        code = EPROTO;
    } else {
        result->commit_code = protect(address, bytes, protection_rw);
        if (result->commit_code) code = result->commit_code;
        else {
            volatile uint8_t* memory = static_cast<volatile uint8_t*>(address);
            for (size_t i = 0; i < bytes; ++i) memory[i] = byte_pattern(i);
            result->written_bytes = bytes;
            for (size_t i = 0; i < bytes; ++i) {
                if (memory[i] != byte_pattern(i)) { code = EIO; break; }
                ++result->verified_bytes;
            }
            result->readback_passed = code == 0;
            if (!code) {
                result->protect_none_code = protect(address, bytes, protection_none);
                if (result->protect_none_code) code = result->protect_none_code;
                else {
                    // Never dereference the PROT_NONE range. The target is the
                    // exact reservation owned by this call, never caller memory.
                    errno = 0;
                    void* reset = mmap(address, bytes, protection_none,
                                       private_flag | fixed_flag | anon, -1, 0);
                    result->reset_code = reset == address ? 0 : (errno > 0 ? errno : EPROTO);
                    if (reset != address && reset && reset != reinterpret_cast<void*>(UINTPTR_MAX))
                        munmap(reset, bytes);
                    if (result->reset_code) code = result->reset_code;
                    else {
                        result->recommit_code = protect(address, bytes, protection_rw);
                        if (result->recommit_code) code = result->recommit_code;
                        else {
                            for (size_t i = 0; i < bytes; ++i) {
                                if (memory[i] != 0) { code = EIO; break; }
                                ++result->reset_verified_bytes;
                            }
                            result->reset_zero_passed = code == 0;
                        }
                    }
                }
            }
        }
    }
    result->release_code = release(address, bytes);
    result->released = result->release_code == 0;
    return code ? code : result->release_code;
}
int mapping(size_t bytes, size_t page, unsigned anon, Ps4jvmMappingAuditCase* result) {
    const int code = mapping_impl(bytes, page, anon, result);
    result->final_code = code;
    return code;
}
}

extern "C" int ps4jvm_audit_numeric_memory(Ps4jvmNumericMemoryAudit* report) {
    if (!report) return EINVAL;
    memset(report, 0, sizeof(*report));
    report->schema = 1;
    const int runtime_page = getpagesize();
    if (runtime_page > 0) report->runtime_page_bytes = static_cast<unsigned>(runtime_page);
    query(7, report->runtime_page_bytes, &report->page);
    query(5, report->runtime_page_bytes, &report->physical);
    query(12, report->runtime_page_bytes, &report->real);
    report->canaries_intact = report->physical.canaries_intact && report->real.canaries_intact &&
                             report->page.canaries_intact;
    if (!report->canaries_intact) return EFAULT;
    if (report->page.validation_code) return report->page.validation_code;
    // Return the physical candidate's status. Preserve other results separately.
    return report->physical.validation_code;
}

extern "C" int ps4jvm_audit_bounded_mapping(size_t bytes, Ps4jvmBoundedMappingAudit* report) {
    if (!report) return EINVAL;
    memset(report, 0, sizeof(*report));
    report->schema = 1;
    report->requested_bytes = bytes;
    const int page_result = getpagesize();
    if (page_result <= 0 || !valid_page(static_cast<unsigned>(page_result))) return EPROTO;
    const size_t page = static_cast<unsigned>(page_result);
    report->page_bytes = page;
    if (!bytes || bytes > maximum_bytes || bytes % page) return EINVAL;
    mapping(bytes, page, 0x20, &report->sdk_flags);
    if (report->sdk_flags.reserved_bytes && !report->sdk_flags.released) return EFAULT;
    return mapping(bytes, page, 0x1000, &report->bsd_flags);
}
