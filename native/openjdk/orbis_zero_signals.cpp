#include "orbis_zero_signals.h"
#include "orbis_signal_context.h"
#include <errno.h>
#include <string.h>
#ifndef PS4JVM_ZERO_SIGNALS_REFERENCE
#include "include/orbis_declared_compat.h"
#include <pthread.h>
#include <unistd.h>
#endif

namespace {
const uint64_t canary = UINT64_C(0xe17b9428a860c3fd);
const int signal_numbers[PS4JVM_ZERO_SIGNAL_COUNT] = {11, 13, 10, 4, 8, 25, 31};
const int suspend_signal = 31, set_mask = 3, info_restart = 64 | 2;
const int synchronous_signals[5] = {4, 5, 8, 10, 11};
template<typename T> struct Guarded { uint64_t before; T value; uint64_t after; };
template<typename T> bool intact(const Guarded<T>& value) {
    return value.before == canary && value.after == canary;
}
bool masks_equal(const Ps4jvmZeroSignalMask& a, const Ps4jvmZeroSignalMask& b) {
    for (unsigned i = 0; i < 4; ++i) if (a.bits[i] != b.bits[i]) return false;
    return true;
}
bool actions_equal(const Ps4jvmZeroSignalAction& a, const Ps4jvmZeroSignalAction& b) {
    return a.handler == b.handler && a.flags == b.flags && masks_equal(a.mask, b.mask);
}
volatile int active = 0, delivered = 0, observed_signal = 0, observed_info_signal = 0;
volatile int observed_context_code = EINVAL;
volatile uint64_t observed_pc = 0, observed_sp = 0, observed_fp = 0;
void release_active(bool retained) { __atomic_store_n(&active, retained ? 1 : 0, __ATOMIC_RELEASE); }
void callback(int signal, void* info, void* context) {
    const int preserved_errno = errno;
    Ps4jvmSignalContext decoded = {};
    observed_signal = signal;
    observed_info_signal = info ? *static_cast<const int*>(info) : 0;
    observed_context_code = ps4jvm_read_signal_context(context, PS4JVM_SIGNAL_CONTEXT_PREFIX_BYTES, &decoded);
    observed_pc = decoded.pc; observed_sp = decoded.sp; observed_fp = decoded.fp;
    delivered = delivered + 1;
    errno = preserved_errno;
}
struct NativeOps {
    int (*action)(int, const Ps4jvmZeroSignalAction*, Ps4jvmZeroSignalAction*);
    int (*mask)(int, const Ps4jvmZeroSignalMask*, Ps4jvmZeroSignalMask*);
    int (*send_self)(int);
    void (*pause_micros)(unsigned);
};
int query_action(const NativeOps& ops, int signal, Ps4jvmZeroSignalAction* value,
                 Ps4jvmZeroSignalReport* report) {
    Guarded<Ps4jvmZeroSignalAction> first = {canary, {}, canary}, second = {canary, {}, canary};
    memset(&first.value, 0xa5, sizeof(first.value));
    memset(&second.value, 0x5a, sizeof(second.value));
    const int first_code = ops.action(signal, NULL, &first.value);
    const int second_code = ops.action(signal, NULL, &second.value);
    if (!intact(first) || !intact(second)) { report->canaries_intact = 0; return EFAULT; }
    if (first_code || second_code) return first_code ? first_code : second_code;
    // A zero-returning stub or partial write retains different sentinels.
    // Compare semantic fields only; native trailing struct padding is ignored.
    if (!actions_equal(first.value, second.value)) return ENOSYS;
    *value = first.value;
    return 0;
}
int query_mask(const NativeOps& ops, Ps4jvmZeroSignalMask* value, Ps4jvmZeroSignalReport* report) {
    Guarded<Ps4jvmZeroSignalMask> first = {canary, {}, canary}, second = {canary, {}, canary};
    memset(&first.value, 0xa5, sizeof(first.value));
    memset(&second.value, 0x5a, sizeof(second.value));
    const int first_code = ops.mask(set_mask, NULL, &first.value);
    const int second_code = ops.mask(set_mask, NULL, &second.value);
    if (!intact(first) || !intact(second)) { report->canaries_intact = 0; return EFAULT; }
    if (first_code || second_code) return first_code ? first_code : second_code;
    if (!masks_equal(first.value, second.value)) return ENOSYS;
    *value = first.value;
    return 0;
}
int probe(Ps4jvmZeroSignalReport* report, const NativeOps& ops) {
    if (!report || !ops.action || !ops.mask || !ops.send_self || !ops.pause_micros) return EINVAL;
    *report = {}; report->canaries_intact = 1;
    if (__atomic_exchange_n(&active, 1, __ATOMIC_ACQUIRE)) return EBUSY;
    Ps4jvmZeroSignalAction saved = {};
    for (unsigned i = 0; i < PS4JVM_ZERO_SIGNAL_COUNT; ++i) {
        Ps4jvmZeroSignalAction action = {};
        report->query_codes[i] = query_action(ops, signal_numbers[i], &action, report);
        if (report->query_codes[i]) { release_active(false); return report->query_codes[i]; }
        ++report->queried_signals;
        if (signal_numbers[i] == suspend_signal) saved = action;
    }
    // Never replace a callback owned by another component. SIG_DFL=0 and
    // SIG_IGN=1 can be restored exactly once the controlled signal completes.
    if (reinterpret_cast<uintptr_t>(saved.handler) > 1) { release_active(false); return EBUSY; }
    Ps4jvmZeroSignalMask original = {};
    report->mask_code = query_mask(ops, &original, report);
    if (report->mask_code) { release_active(false); return report->mask_code; }
    Ps4jvmZeroSignalMask blocked = original;
    ps4jvm_zero_sigadd(&blocked, suspend_signal);
    report->mask_code = ops.mask(set_mask, &blocked, NULL);
    if (report->mask_code) { release_active(false); return report->mask_code; }
    Ps4jvmZeroSignalMask observed = {};
    report->mask_code = query_mask(ops, &observed, report);
    report->mask_readback_matches = !report->mask_code && masks_equal(observed, blocked);
    if (!report->mask_readback_matches) {
        report->restore_mask_code = ops.mask(set_mask, &original, NULL);
        release_active(report->restore_mask_code != 0);
        return report->mask_code ? report->mask_code : EPROTO;
    }
    Ps4jvmZeroSignalAction desired = {};
    desired.handler = callback; desired.flags = info_restart; desired.mask = original;
    // Keep synchronous error signals unblocked inside the controlled handler.
    for (unsigned i = 0; i < 5; ++i) ps4jvm_zero_sigdel(&desired.mask, synchronous_signals[i]);
    report->install_code = ops.action(suspend_signal, &desired, NULL);
    if (report->install_code) {
        report->restore_mask_code = ops.mask(set_mask, &original, NULL);
        release_active(report->restore_mask_code != 0);
        return report->install_code;
    }
    report->installed = report->handler_retained = 1;
    Ps4jvmZeroSignalAction confirmed = {};
    report->readback_code = query_action(ops, suspend_signal, &confirmed, report);
    report->action_readback_matches = !report->readback_code && actions_equal(desired, confirmed);
    if (!report->action_readback_matches) {
        report->restore_action_code = ops.action(suspend_signal, &saved, NULL);
        if (!report->restore_action_code) report->handler_retained = 0;
        report->restore_mask_code = ops.mask(set_mask, &original, NULL);
        release_active(report->handler_retained || report->restore_mask_code);
        return report->readback_code ? report->readback_code : EPROTO;
    }
    delivered = observed_signal = observed_info_signal = 0;
    observed_pc = observed_sp = observed_fp = 0; observed_context_code = EINVAL;
    Ps4jvmZeroSignalMask unblocked = original;
    ps4jvm_zero_sigdel(&unblocked, suspend_signal);
    report->mask_code = ops.mask(set_mask, &unblocked, NULL);
    if (report->mask_code) {
        // No send occurred, so restoration is safe.
        report->restore_action_code = ops.action(suspend_signal, &saved, NULL);
        if (!report->restore_action_code) report->handler_retained = 0;
        report->restore_mask_code = ops.mask(set_mask, &original, NULL);
        release_active(report->handler_retained || report->restore_mask_code);
        return report->mask_code;
    }
    report->send_code = ops.send_self(suspend_signal);
    for (unsigned i = 0; !delivered && i < 100 && !report->send_code; ++i) ops.pause_micros(1000);
    report->delivered = delivered; report->delivered_signal = observed_signal;
    report->info_signal = observed_info_signal; report->context_code = observed_context_code;
    report->saved_pc = observed_pc; report->saved_sp = observed_sp; report->saved_fp = observed_fp;
    if (!delivered) {
        // Keep the valid callback and active guard if a pending self-signal
        // could arrive later. Never restore a terminating default on timeout.
        return report->send_code ? report->send_code : ETIMEDOUT;
    }
    report->restore_mask_code = ops.mask(set_mask, &blocked, NULL);
    if (!report->restore_mask_code) {
        report->restore_action_code = ops.action(suspend_signal, &saved, NULL);
        if (!report->restore_action_code) report->handler_retained = 0;
        report->restore_mask_code = ops.mask(set_mask, &original, NULL);
    }
    if (!report->restore_action_code && !report->restore_mask_code && !report->handler_retained) {
        Ps4jvmZeroSignalAction action = {};
        report->restored_code = query_action(ops, suspend_signal, &action, report);
        if (!report->restored_code && !actions_equal(action, saved)) report->restored_code = EPROTO;
        Ps4jvmZeroSignalMask mask = {};
        const int mask_code = query_mask(ops, &mask, report);
        if (!report->restored_code) report->restored_code = mask_code;
        if (!report->restored_code && !masks_equal(mask, original)) report->restored_code = EPROTO;
    }
    release_active(report->handler_retained || report->restore_mask_code || report->restored_code);
    if (report->restore_action_code) return report->restore_action_code;
    if (report->restore_mask_code) return report->restore_mask_code;
    if (report->restored_code) return report->restored_code;
    if (report->send_code) return report->send_code;
    if (report->delivered != 1 || observed_signal != suspend_signal || observed_info_signal != suspend_signal)
        return EPROTO;
    return report->context_code;
}
}
extern "C" int ps4jvm_zero_sigempty(Ps4jvmZeroSignalMask* set) {
    if (!set) { errno = EINVAL; return -1; }
    for (unsigned i = 0; i < 4; ++i) set->bits[i] = 0;
    return 0;
}
extern "C" int ps4jvm_zero_sigfill(Ps4jvmZeroSignalMask* set) {
    if (!set) { errno = EINVAL; return -1; }
    for (unsigned i = 0; i < 4; ++i) set->bits[i] = UINT32_MAX;
    return 0;
}
extern "C" int ps4jvm_zero_sigadd(Ps4jvmZeroSignalMask* set, int signal) {
    if (!set || signal <= 0 || signal > 128) { errno = EINVAL; return -1; }
    set->bits[(signal - 1) / 32] |= uint32_t(1) << ((signal - 1) % 32);
    return 0;
}
extern "C" int ps4jvm_zero_sigdel(Ps4jvmZeroSignalMask* set, int signal) {
    if (!set || signal <= 0 || signal > 128) { errno = EINVAL; return -1; }
    set->bits[(signal - 1) / 32] &= ~(uint32_t(1) << ((signal - 1) % 32));
    return 0;
}
extern "C" int ps4jvm_zero_sigmember(const Ps4jvmZeroSignalMask* set, int signal) {
    if (!set || signal <= 0 || signal > 128) { errno = EINVAL; return -1; }
    return !!(set->bits[(signal - 1) / 32] & (uint32_t(1) << ((signal - 1) % 32)));
}
#ifdef PS4JVM_ZERO_SIGNALS_REFERENCE
extern "C" int ps4jvm_zero_signal_preflight_with_ops(Ps4jvmZeroSignalReport* report, const Ps4jvmZeroSignalOps* ops) {
    if (!ops) return EINVAL;
    return probe(report, {ops->action, ops->mask, ops->send_self, ops->pause_micros});
}
#else
static_assert(sizeof(sigset_t) == sizeof(Ps4jvmZeroSignalMask), "native BSD mask width");
static_assert(sizeof(struct sigaction) == sizeof(Ps4jvmZeroSignalAction) &&
              offsetof(struct sigaction, sa_mask) == offsetof(Ps4jvmZeroSignalAction, mask), "native BSD action layout");
extern "C" int raw_native_action(int, const Ps4jvmZeroSignalAction*, Ps4jvmZeroSignalAction*) __asm__("sigaction");
extern "C" int native_mask(int, const Ps4jvmZeroSignalMask*, Ps4jvmZeroSignalMask*) __asm__("pthread_sigmask");
static int native_action(int signal, const Ps4jvmZeroSignalAction* action, Ps4jvmZeroSignalAction* previous) {
    const int code = raw_native_action(signal, action, previous);
    return code == -1 ? (errno ? errno : EIO) : code;
}
static int native_send(int signal) { return pthread_kill(pthread_self(), signal); }
static void native_pause(unsigned micros) { (void)usleep(micros); }
extern "C" int ps4jvm_zero_signal_preflight(Ps4jvmZeroSignalReport* report) {
    return probe(report, {native_action, native_mask, native_send, native_pause});
}
/* These definitions replace OpenOrbis 0.5.4's Linux-derived static libc
 * implementations when this object is linked into the Zero component. */
extern "C" int sigemptyset(sigset_t* set) {
    if (!set) { errno = EINVAL; return -1; }
    for (unsigned i = 0; i < 4; ++i) set->__bits[i] = 0;
    return 0;
}
extern "C" int sigfillset(sigset_t* set) {
    if (!set) { errno = EINVAL; return -1; }
    for (unsigned i = 0; i < 4; ++i) set->__bits[i] = UINT32_MAX;
    return 0;
}
extern "C" int sigaddset(sigset_t* set, int signal) {
    if (!set || signal <= 0 || signal > 128) { errno = EINVAL; return -1; }
    set->__bits[(signal - 1) / 32] |= uint32_t(1) << ((signal - 1) % 32);
    return 0;
}
extern "C" int sigdelset(sigset_t* set, int signal) {
    if (!set || signal <= 0 || signal > 128) { errno = EINVAL; return -1; }
    set->__bits[(signal - 1) / 32] &= ~(uint32_t(1) << ((signal - 1) % 32));
    return 0;
}
extern "C" int sigismember(const sigset_t* set, int signal) {
    if (!set || signal <= 0 || signal > 128) { errno = EINVAL; return -1; }
    return !!(set->__bits[(signal - 1) / 32] & (uint32_t(1) << ((signal - 1) % 32)));
}
#endif
