#include "orbis_zero_sigjmp.h"
#include "orbis_zero_signals.h"
#include <errno.h>
#include <stddef.h>
#include <string.h>
#ifndef PS4JVM_ZERO_JUMP_REFERENCE
#include "include/orbis_declared_compat.h"
#include <setjmp.h>
#endif
static_assert(sizeof(Ps4jvmZeroJumpBuffer) == 96 && offsetof(Ps4jvmZeroJumpBuffer, save_mask) == 64 &&
    offsetof(Ps4jvmZeroJumpBuffer, mask) == 72 && offsetof(Ps4jvmZeroJumpBuffer, mask_error) == 88,
    "owned System V jump offsets");
#ifndef PS4JVM_ZERO_JUMP_REFERENCE
static_assert(sizeof(sigjmp_buf) >= sizeof(Ps4jvmZeroJumpBuffer), "SDK signal jump storage fits owned pair");
#endif
extern "C" int zero_jump_native_mask(int, const Ps4jvmZeroSignalMask*, Ps4jvmZeroSignalMask*) __asm__("pthread_sigmask");
namespace {
const uint64_t canary = UINT64_C(0x2a17940bce618de3);
struct GuardedMask { uint64_t before; Ps4jvmZeroSignalMask value; uint64_t after; };
bool equal(const Ps4jvmZeroSignalMask& first, const Ps4jvmZeroSignalMask& second) {
    for (unsigned i = 0; i < 4; ++i) if (first.bits[i] != second.bits[i]) return false;
    return true;
}
int query(Ps4jvmZeroSignalMask* mask) {
    GuardedMask first = {canary, {}, canary}, second = {canary, {}, canary};
    memset(&first.value, 0xa5, sizeof(first.value));
    memset(&second.value, 0x5a, sizeof(second.value));
    const int a = zero_jump_native_mask(3, NULL, &first.value);
    const int b = zero_jump_native_mask(3, NULL, &second.value);
    if (first.before != canary || first.after != canary || second.before != canary || second.after != canary)
        return EFAULT;
    if (a || b) return a ? a : b;
    if (!equal(first.value, second.value)) return ENOSYS;
    *mask = first.value;
    return 0;
}
}
extern "C" int PS4JVM_ZERO_SYSV ps4jvm_zero_jump_save_mask(Ps4jvmZeroJumpBuffer* buffer) {
    Ps4jvmZeroSignalMask original = {};
    const int code = query(&original);
    buffer->mask_error = static_cast<unsigned>(code);
    if (code) return code;
    for (unsigned i = 0; i < 4; ++i) buffer->mask[i] = original.bits[i];
    buffer->save_mask = 1;
    return 0;
}
extern "C" void PS4JVM_ZERO_SYSV ps4jvm_zero_jump_restore_mask(Ps4jvmZeroJumpBuffer* buffer) {
    if (!buffer->save_mask) return;
    Ps4jvmZeroSignalMask original = {};
    for (unsigned i = 0; i < 4; ++i) original.bits[i] = buffer->mask[i];
    // As in POSIX libc longjmp, restoration is attempted before returning to
    // the saved point. The native no-fault probe verifies this operation and
    // records any failure; it never labels a failed restoration as success.
    buffer->mask_error = static_cast<unsigned>(zero_jump_native_mask(3, &original, NULL));
}
extern "C" int ps4jvm_zero_jump_probe(Ps4jvmZeroJumpReport* report) {
    if (!report) return EINVAL;
    *report = {}; report->canaries_intact = 1;
    Ps4jvmZeroSignalMask original = {};
    report->save_code = query(&original);
    if (report->save_code) return report->save_code;
    struct { uint64_t before; Ps4jvmZeroJumpBuffer value; uint64_t after; }
        guarded = {canary, {}, canary};
    // Only a mask change and direct jump are performed. No memory fault or
    // signal is generated, and no kernel saved-context storage is touched.
    const int resumed = ps4jvm_zero_sigsetjmp(&guarded.value, 1);
    if (resumed == 0) {
        Ps4jvmZeroSignalMask blocked = original;
        ps4jvm_zero_sigadd(&blocked, 30);
        report->change_code = zero_jump_native_mask(3, &blocked, NULL);
        if (report->change_code) {
            report->cleanup_code = zero_jump_native_mask(3, &original, NULL);
            return report->change_code;
        }
        ps4jvm_zero_siglongjmp(&guarded.value, 7);
    }
    report->resumed_value = static_cast<unsigned>(resumed);
    report->pair_mask_error = guarded.value.mask_error;
    report->canaries_intact = guarded.before == canary && guarded.after == canary;
    Ps4jvmZeroSignalMask after = {};
    report->restored_query_code = query(&after);
    report->mask_restored = !report->restored_query_code && equal(original, after);
    report->cleanup_code = zero_jump_native_mask(3, &original, NULL);
    if (!report->canaries_intact) return EFAULT;
    if (guarded.value.mask_error) return static_cast<int>(guarded.value.mask_error);
    if (report->restored_query_code) return report->restored_query_code;
    if (report->cleanup_code) return report->cleanup_code;
    if (resumed != 7 || !report->mask_restored) return EPROTO;
    ++report->cases_completed;
    // POSIX requires a requested longjmp value of zero to resume as one.
    const int zero_value = ps4jvm_zero_sigsetjmp(&guarded.value, 0);
    if (zero_value == 0) ps4jvm_zero_siglongjmp(&guarded.value, 0);
    if (zero_value != 1 || guarded.value.mask_error || guarded.value.save_mask ||
        guarded.before != canary || guarded.after != canary) return EPROTO;
    ++report->cases_completed;
    return 0;
}
