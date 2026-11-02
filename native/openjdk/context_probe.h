#ifndef PS4JVM_CONTEXT_PROBE_H
#define PS4JVM_CONTEXT_PROBE_H
#include "orbis_signal_probe.h"
struct Ps4jvmContextReport {
    Ps4jvmSignalReport signal;
    unsigned context_base_bytes, selectors_match, mapping_canaries_intact, pc_executable_mapping;
    int mapping_code;
};
extern "C" int ps4jvm_context_probe(Ps4jvmContextReport*);
#endif
