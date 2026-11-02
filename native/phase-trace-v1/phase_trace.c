#include <stdint.h>
#include <limits.h>

/* Diagnostic observer only. Functional checkpoints never match this prefix. */
static uint64_t phase_trace_counts[4096];

int ps4java_phase_trace_keep(const char *stage) {
    static const char prefix[] = "Zero VM phase ";
    if (!stage) return 1;
    unsigned i = 0;
    for (; i < sizeof(prefix) - 1; ++i)
        if (stage[i] != prefix[i]) return 1;
    if (stage[i] < '0' || stage[i] > '9') return 1;
    if (stage[i] == '0' && stage[i + 1] >= '0' && stage[i + 1] <= '9') return 1;
    unsigned phase = 0;
    do {
        phase = phase * 10 + (unsigned)(stage[i++] - '0');
        if (phase >= 4096) return 1;
    } while (stage[i] >= '0' && stage[i] <= '9');
    if (stage[i] != '\0') return 1;
    uint64_t previous = __atomic_load_n(&phase_trace_counts[phase], __ATOMIC_RELAXED);
    for (;;) {
        /* Saturation stays visible instead of wrapping and hiding diagnostics. */
        if (previous == UINT64_MAX) return 1;
        uint64_t next = previous + 1;
        if (__atomic_compare_exchange_n(&phase_trace_counts[phase], &previous, next,
                                        1, __ATOMIC_RELAXED, __ATOMIC_RELAXED))
            return next <= 4 || (next & (next - 1)) == 0;
    }
}
