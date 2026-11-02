#ifndef PS4JAVA_ORBIS_ZERO_SIGNALS_H
#define PS4JAVA_ORBIS_ZERO_SIGNALS_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Orbis/BSD mask storage has four 32-bit words, independent of NSIG. */
typedef struct Ps4jvmZeroSignalMask { uint32_t bits[4]; } Ps4jvmZeroSignalMask;
typedef struct Ps4jvmZeroSignalAction {
    void (*handler)(int, void*, void*);
    int32_t flags;
    Ps4jvmZeroSignalMask mask;
} Ps4jvmZeroSignalAction;
enum { PS4JVM_ZERO_SIGNAL_COUNT = 7 };
typedef struct Ps4jvmZeroSignalReport {
    int query_codes[PS4JVM_ZERO_SIGNAL_COUNT];
    unsigned queried_signals, canaries_intact, installed, delivered;
    int mask_code, install_code, readback_code, send_code, context_code;
    int restore_action_code, restore_mask_code, restored_code;
    unsigned handler_retained, action_readback_matches, mask_readback_matches;
    int delivered_signal, info_signal;
    uint64_t saved_pc, saved_sp, saved_fp;
} Ps4jvmZeroSignalReport;
/* Complete storage operations. Accept representable BSD mask positions 1..128;
 * real delivered signal numbers are separately limited to the native ABI. */
int ps4jvm_zero_sigempty(Ps4jvmZeroSignalMask*);
int ps4jvm_zero_sigfill(Ps4jvmZeroSignalMask*);
int ps4jvm_zero_sigadd(Ps4jvmZeroSignalMask*, int);
int ps4jvm_zero_sigdel(Ps4jvmZeroSignalMask*, int);
int ps4jvm_zero_sigmember(const Ps4jvmZeroSignalMask*, int);
/* Checks the exact seven signals needed by initial BSD Zero startup. Queries
 * fault actions without generating faults; temporarily owns only SIGUSR2=31.
 * Runs before HotSpot signal initialization, while other application threads
 * must not install/change actions concurrently. Restores the original action
 * and calling thread's mask after observed delivery. A timed-out signal keeps
 * its callback installed for delayed delivery and blocks another preflight. */
int ps4jvm_zero_signal_preflight(Ps4jvmZeroSignalReport*);
#ifdef PS4JVM_ZERO_SIGNALS_REFERENCE
typedef struct Ps4jvmZeroSignalOps {
    int (*action)(int, const Ps4jvmZeroSignalAction*, Ps4jvmZeroSignalAction*);
    int (*mask)(int, const Ps4jvmZeroSignalMask*, Ps4jvmZeroSignalMask*);
    int (*send_self)(int);
    void (*pause_micros)(unsigned);
} Ps4jvmZeroSignalOps;
/* Desktop injected imports only; no VM-enabling or gate-bypass interface. */
int ps4jvm_zero_signal_preflight_with_ops(Ps4jvmZeroSignalReport*, const Ps4jvmZeroSignalOps*);
#endif
#ifdef __cplusplus
}
#endif
#endif
