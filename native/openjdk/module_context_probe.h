#ifndef PS4JVM_MODULE_CONTEXT_PROBE_H
#define PS4JVM_MODULE_CONTEXT_PROBE_H
#include "orbis_signal_probe.h"
struct Ps4jvmContextReport {
    Ps4jvmSignalReport signal;
    unsigned context_base_bytes, selectors_match, mapping_canaries_intact, pc_executable_mapping;
    int mapping_code;
    int module_list_code, module_info_code;
    unsigned module_count, module_canaries_intact, control_executable_module, pc_executable_module;
    uint64_t pc_segment_start, pc_segment_end;
    int pc_segment_protection;
};
extern "C" int ps4jvm_context_probe(Ps4jvmContextReport*);
#endif
