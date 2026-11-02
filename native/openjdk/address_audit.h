#ifndef PS4JVM_ADDRESS_AUDIT_H
#define PS4JVM_ADDRESS_AUDIT_H
#include <stdint.h>
struct Ps4jvmAddressRange {
    int code, protection;
    uint64_t start, end;
    unsigned canaries_intact, contains_address;
};
struct Ps4jvmModuleAudit {
    uint32_t handle, segment_count;
    int code;
    unsigned canaries_intact, output_changed;
    uint64_t starts[4];
    uint32_t sizes[4];
    int protections[4];
};
struct Ps4jvmAddressAudit {
    Ps4jvmAddressRange pc, control;
    int list_code;
    unsigned count, completed, canaries_intact;
    Ps4jvmModuleAudit modules[256];
};
extern "C" void ps4jvm_address_audit(uint64_t pc, Ps4jvmAddressAudit*);
#endif
