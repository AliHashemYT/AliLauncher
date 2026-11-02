#include "signal_reference_platform.h"
#include "orbis_signal_probe.h"
#include <errno.h>
#include <assert.h>
#include <string.h>
struct Mask { uint32_t bits[4]; };
struct Action { void (*handler)(int, void*, void*); int32_t flags; Mask mask; };
static Action action;
static Mask mask;
static int mode, sends, installs, queries, sleeps;
static uint64_t context[30];
extern "C" int sigaction(int signal, const Action* next, Action* previous) {
    assert(signal == 30);
    if (previous) {
        ++queries;
        if (mode == 1) return 0; // Unwritten successful stub output.
        *previous = action;
        if (mode == 2) reinterpret_cast<uint64_t*>(previous)[4] = 0; // Adjacent canary.
        if (mode == 6 && action.handler) previous->handler = NULL; // Read-back mismatch.
    }
    if (next) {
        if (mode == 5 && next->handler) return -1;
        action = *next;
        if (next->handler) ++installs;
    }
    return 0;
}
extern "C" int _sigprocmask(int how, const Mask* next, Mask* previous) {
    assert(how == 3);
    if (previous && mode != 4) *previous = mask;
    if (next) mask = *next;
    return 0;
}
extern "C" pthread_t pthread_self() { return reinterpret_cast<void*>(uintptr_t(1)); }
extern "C" int pthread_kill(pthread_t thread, int signal) {
    assert(thread == pthread_self() && signal == 30 && action.handler && (action.flags & 0x40));
    assert(!(mask.bits[0] & (uint32_t(1) << 29)));
    ++sends;
    if (mode == 8) return EINVAL;
    if (mode == 7) return 0;
    memset(context, 0, sizeof(context));
    context[22] = reinterpret_cast<uintptr_t>(&pthread_kill);
    context[25] = reinterpret_cast<uintptr_t>(&context[10]);
    context[27] = mode == 9 ? 712 : 800;
    int info = 30;
    action.handler(30, &info, context);
    return 0;
}
extern "C" int usleep(unsigned) { ++sleeps; return 0; }
extern "C" int pthread_attr_init(pthread_attr_t* attr) { memset(attr, 0, sizeof(*attr)); return 0; }
extern "C" int pthread_attr_get_np(pthread_t thread, pthread_attr_t*) { assert(thread == pthread_self()); return 0; }
extern "C" int pthread_attr_getstack(const pthread_attr_t*, void** start, size_t* bytes) { *start=context; *bytes=sizeof(context); return 0; }
extern "C" int pthread_attr_destroy(pthread_attr_t*) { return 0; }
static void owned_action(int, void*, void*) {}
int main() {
    assert(ps4jvm_signal_probe(NULL) == EINVAL);
    for (mode=0; mode<=9; ++mode) {
        action = {}; mask = {}; sends=installs=queries=sleeps=0;
        if (mode == 3) action.handler = owned_action;
        Ps4jvmSignalReport report = {};
        const int result = ps4jvm_signal_probe(&report);
        if (!mode) assert(!result && report.delivered == 1 && report.context_layout_matches && !report.handler_retained);
        else if (mode == 1 || mode == 4) assert(result == ENOSYS && !sends && !installs);
        else if (mode == 2) assert(result == EFAULT && !report.canaries_intact && !sends);
        else if (mode == 3) assert(result == EBUSY && action.handler == owned_action && !installs);
        else if (mode == 5) assert(result == EIO && !sends && !action.handler && mask.bits[0] == 0);
        else if (mode == 6) assert(result == EPROTO && !sends && !action.handler && mask.bits[0] == 0);
        else if (mode == 7) assert(result == ETIMEDOUT && report.handler_retained && action.handler && sleeps == 100);
        else if (mode == 8) assert(result == EIO && report.handler_retained && action.handler && !sleeps);
        else if (mode == 9) assert(result == EPROTO && report.delivered == 1 && !report.context_layout_matches && !report.handler_retained);
        if (!mode || mode == 9) assert(!action.handler && mask.bits[0] == 0);
    }
}
