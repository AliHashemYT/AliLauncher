#include "orbis_signal_context.h"
#include <errno.h>
#include <string.h>

extern "C" int ps4jvm_read_signal_context(const void* context, size_t readable_bytes,
                                          Ps4jvmSignalContext* result) {
    if (!result) return EINVAL;
    const uintptr_t begin = reinterpret_cast<uintptr_t>(context);
    const uintptr_t output = reinterpret_cast<uintptr_t>(result);
    // Reject overlapping output before clearing it: the saved context is read-only.
    if (begin && (begin > UINTPTR_MAX - PS4JVM_SIGNAL_CONTEXT_PREFIX_BYTES ||
        output > UINTPTR_MAX - sizeof(*result) ||
        (output < begin + PS4JVM_SIGNAL_CONTEXT_PREFIX_BYTES && begin < output + sizeof(*result))))
        return EINVAL;
    memset(result, 0, sizeof(*result));
    if (begin < 16384 || begin % alignof(uint64_t) ||
        readable_bytes < PS4JVM_SIGNAL_CONTEXT_PREFIX_BYTES) return EINVAL;
    // Console-controlled signals showed a 64-byte prefix, then the amd64
    // register order. Only read through mc_len; do not assume an FP layout.
    const volatile uint64_t* words = static_cast<const volatile uint64_t*>(context);
    const uint64_t cs = words[29], ss = words[32], length = words[33];
    const uint64_t pc = words[28], sp = words[31], fp = words[17];
    if (cs != 0x43 || ss != 0x3b || length != 1152 || pc < 16384 || sp < 16384 ||
        (fp && fp < 16384)) return EPROTO;
    result->pc = pc; result->sp = sp; result->fp = fp;
    result->flags = words[30]; result->length = length; result->prefix_bytes = 64;
    return 0;
}
