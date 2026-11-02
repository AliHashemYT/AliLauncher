#ifndef PS4JVM_SIGNAL_PROBE_H
#define PS4JVM_SIGNAL_PROBE_H
#include <stdint.h>
struct Ps4jvmSignalReport {
    int query_code, mask_code, install_code, send_code, restore_code;
    unsigned canaries_intact, delivered, info_signal, context_present, context_layout_matches;
    uint64_t context_length, saved_pc, saved_sp;
    unsigned handler_retained;
};
// Only a controlled signal sent to the calling thread. No deliberate faults,
// no suspension of foreign threads, and no changes to saved processor state.
extern "C" int ps4jvm_signal_probe(Ps4jvmSignalReport*);
#endif
