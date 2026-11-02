#ifndef PS4JVM_ORBIS_MEMORY_AUDIT_H
#define PS4JVM_ORBIS_MEMORY_AUDIT_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

typedef struct Ps4jvmMemoryQueryCase {
    int mib[2];
    int native_return, call_code, validation_code;
    unsigned width, canaries_intact;
    uint64_t value;
} Ps4jvmMemoryQueryCase;

typedef struct Ps4jvmNumericMemoryAudit {
    unsigned schema, canaries_intact;
    uint64_t runtime_page_bytes;
    Ps4jvmMemoryQueryCase physical, real, page;
} Ps4jvmNumericMemoryAudit;

typedef struct Ps4jvmMappingAuditCase {
    unsigned anonymous_flag;
    int reserve_code, commit_code, protect_none_code, reset_code;
    int recommit_code, release_code, final_code;
    unsigned readback_passed, reset_zero_passed, released;
    uint64_t reserved_bytes, written_bytes, verified_bytes, reset_verified_bytes;
    uintptr_t address;
} Ps4jvmMappingAuditCase;

typedef struct Ps4jvmBoundedMappingAudit {
    unsigned schema;
    uint64_t page_bytes, requested_bytes;
    Ps4jvmMappingAuditCase sdk_flags, bsd_flags;
} Ps4jvmBoundedMappingAudit;

/* Read-only SDK-exported sysctl calls. Numeric nodes are FreeBSD 9 candidates;
 * a valid result is not assumed to be an Orbis application memory allowance.
 * No unsupported node supplies an estimated or configured physical RAM value. */
int ps4jvm_audit_numeric_memory(Ps4jvmNumericMemoryAudit* report);

/* Probe at most 32 MiB per case, sequentially. Only the owned reservation is
 * replaced during uncommit. No executable mappings or deliberate faults.
 * Successful allocation is a bounded observation, not a future heap guarantee. */
int ps4jvm_audit_bounded_mapping(size_t bytes, Ps4jvmBoundedMappingAudit* report);

#ifdef __cplusplus
}
#endif
#endif
