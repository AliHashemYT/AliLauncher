#include "orbis_signal_probe.h"
#ifdef PS4JVM_SIGNAL_REFERENCE
#include "signal_reference_platform.h"
#else
#include <pthread.h>
#include <signal.h>
#include <unistd.h>
#endif
#include <errno.h>
#include <stddef.h>
#include <string.h>

namespace {
// Explicit FreeBSD comparison view, independent of the SDK's Linux constants.
// Runtime read-back must confirm the installed action before any signal is sent.
const int user_signal = 30, block_mask = 1, set_mask = 3, info_flag = 0x40;
const uint64_t guard = UINT64_C(0xf46ac891927b5de3);
struct Mask { uint32_t bits[4]; };
struct Action { void (*handler)(int, void*, void*); int32_t flags; Mask mask; };
static_assert(sizeof(Mask) == 16 && sizeof(Action) == 32 && offsetof(Action, mask) == 12, "BSD comparison action");
struct GuardedAction { uint64_t before; Action value; uint64_t after; };
struct GuardedMask { uint64_t before; Mask value; uint64_t after; };
extern "C" int raw_action(int, const Action*, Action*) __asm__("sigaction");
extern "C" int raw_mask(int, const Mask*, Mask*) __asm__("_sigprocmask");
volatile int calls = 0, delivered_signal = 0, info_signal = 0, context_present = 0;
volatile uint64_t saved_pc = 0, saved_sp = 0, context_length = 0;
// The prefix ends after mc_len; never inspect FP state, modify the context,
// perform logging, allocate, or take a lock inside the handler.
void callback(int signal, void* info, void* context) {
    delivered_signal = signal;
    if (info) info_signal = *static_cast<const int*>(info);
    context_present = context != NULL;
    if (context) {
        const volatile uint64_t* words = static_cast<const volatile uint64_t*>(context);
        saved_pc = words[22]; // 16-byte uc_sigmask + mc_rip offset 160
        saved_sp = words[25]; // 16-byte uc_sigmask + mc_rsp offset 184
        context_length = words[27]; // 16-byte uc_sigmask + mc_len offset 200
    }
    calls = calls + 1;
}
bool intact(const GuardedAction& value) { return value.before == guard && value.after == guard; }
bool intact(const GuardedMask& value) { return value.before == guard && value.after == guard; }
}
extern "C" int ps4jvm_signal_probe(Ps4jvmSignalReport* report) {
    if (!report) return EINVAL;
    *report = {}; report->canaries_intact = 1;
    GuardedAction previous = {guard, {}, guard};
    memset(&previous.value, 0xa5, sizeof(previous.value));
    report->query_code = raw_action(user_signal, NULL, &previous.value);
    if (!intact(previous)) { report->canaries_intact = 0; return EFAULT; }
    if (report->query_code) return ENOSYS;
    // A stub returning zero without writing its output is not an installed API.
    if (reinterpret_cast<uintptr_t>(previous.value.handler) == UINT64_C(0xa5a5a5a5a5a5a5a5)) return ENOSYS;
    if (previous.value.handler != NULL) return EBUSY; // Preserve any owned action.
    GuardedMask original = {guard, {}, guard};
    memset(&original.value, 0xa5, sizeof(original.value));
    report->mask_code = raw_mask(set_mask, NULL, &original.value);
    if (!intact(original)) { report->canaries_intact = 0; return EFAULT; }
    if (report->mask_code || original.value.bits[0] == 0xa5a5a5a5) return ENOSYS;
    Mask blocked = original.value;
    blocked.bits[0] |= uint32_t(1) << (user_signal - 1);
    if (raw_mask(set_mask, &blocked, NULL)) return EIO;
    Action action = {}; action.handler = callback; action.flags = info_flag;
    report->install_code = raw_action(user_signal, &action, NULL);
    if (report->install_code) {
        report->restore_code = raw_mask(set_mask, &original.value, NULL);
        return EIO;
    }
    report->handler_retained = 1;
    GuardedAction confirmed = {guard, {}, guard};
    report->query_code = raw_action(user_signal, NULL, &confirmed.value);
    if (!intact(confirmed)) report->canaries_intact = 0;
    if (report->query_code || !report->canaries_intact || confirmed.value.handler != callback ||
        !(confirmed.value.flags & info_flag)) {
        // Nothing has been sent. It is safe to restore the prior action/mask.
        report->restore_code = raw_action(user_signal, &previous.value, NULL);
        if (!report->restore_code) report->handler_retained = 0;
        const int mask = raw_mask(set_mask, &original.value, NULL);
        if (!report->restore_code) report->restore_code = mask;
        return EPROTO;
    }
    calls = 0; delivered_signal = 0; info_signal = 0; context_present = 0;
    saved_pc = saved_sp = context_length = 0;
    Mask unblocked = original.value; unblocked.bits[0] &= ~(uint32_t(1) << (user_signal - 1));
    if (raw_mask(set_mask, &unblocked, NULL)) return EIO; // Keep handler installed, no pending signal.
    report->send_code = pthread_kill(pthread_self(), user_signal);
    for (int i=0; !calls && i<100 && !report->send_code; ++i) usleep(1000);
    report->delivered = calls;
    report->info_signal = info_signal;
    report->context_present = context_present;
    report->context_length = context_length;
    report->saved_pc = saved_pc; report->saved_sp = saved_sp;
    // On timeout, retain the valid callback to catch delayed delivery. Never
    // restore SIG_DFL while the controlled signal could still be pending.
    if (!calls) return report->send_code ? EIO : ETIMEDOUT;
    pthread_attr_t attr;
    void* stack = NULL; size_t stack_bytes = 0;
    int stack_code = pthread_attr_init(&attr);
    if (!stack_code) {
        stack_code = pthread_attr_get_np(pthread_self(), &attr);
        if (!stack_code) stack_code = pthread_attr_getstack(&attr, &stack, &stack_bytes);
        pthread_attr_destroy(&attr);
    }
    report->context_layout_matches = !stack_code && context_present && context_length == 800 && saved_pc &&
        saved_sp >= reinterpret_cast<uintptr_t>(stack) && saved_sp - reinterpret_cast<uintptr_t>(stack) < stack_bytes;
    // The controlled self-signal has completed; restore both original states.
    report->restore_code = raw_mask(set_mask, &blocked, NULL);
    if (!report->restore_code) report->restore_code = raw_action(user_signal, &previous.value, NULL);
    if (!report->restore_code) {
        report->handler_retained = 0;
        report->restore_code = raw_mask(set_mask, &original.value, NULL);
    }
    return delivered_signal == user_signal && info_signal == user_signal && calls == 1 &&
           report->context_layout_matches && !report->restore_code ? 0 : EPROTO;
}
