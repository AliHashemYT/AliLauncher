#ifndef PS4JAVA_ORBIS_SIGNAL_CONTEXT_H
#define PS4JAVA_ORBIS_SIGNAL_CONTEXT_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
enum { PS4JVM_SIGNAL_CONTEXT_PREFIX_BYTES = 272 };
typedef struct Ps4jvmSignalContext {
    uint64_t pc, sp, fp, flags, length;
    uint32_t prefix_bytes;
} Ps4jvmSignalContext;
/* Decode only the bounded prefix observed on firmware 11.00. No allocation,
 * logging, syscall, FP-state access or saved-context writes. The kernel owns
 * input storage; the output must be separate from the input prefix. */
int ps4jvm_read_signal_context(const void* context, size_t readable_bytes,
                               Ps4jvmSignalContext* result);
#ifdef __cplusplus
}
#endif
#endif
