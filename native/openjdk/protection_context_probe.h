#ifndef PS4JVM_PROTECTION_CONTEXT_PROBE_H
#define PS4JVM_PROTECTION_CONTEXT_PROBE_H
#include "orbis_signal_probe.h"
struct Ps4jvmContextReport {
    Ps4jvmSignalReport signal;
    unsigned context_base_bytes, selectors_match, mapping_canaries_intact, pc_executable_mapping;
    int mapping_code;
    int module_list_code, module_info_code;
    unsigned module_count, module_canaries_intact, control_executable_module, pc_executable_module;
    uint64_t pc_segment_start, pc_segment_end;
    int pc_segment_protection;
    int signal_code, context_code, restoration_code, address_code, module_validation_code;
    int control_mapping_code;
    unsigned control_executable_mapping, control_canaries_intact;
    uint64_t mapping_start, mapping_end, control_start, control_end, module_returned_size;
    int mapping_protection, control_protection;
    unsigned module_failure_handle;
    const char* module_failure_reason;
};
extern "C" int ps4jvm_context_probe(Ps4jvmContextReport*);
#endif
