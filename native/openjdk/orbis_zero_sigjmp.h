#ifndef PS4JAVA_ORBIS_ZERO_SIGJMP_H
#define PS4JAVA_ORBIS_ZERO_SIGJMP_H
#include <stdint.h>
/* The owned jump pair uses the same first eight words as the SDK's musl
 * System V setjmp: RBX, RBP, R12..R15, post-return RSP, caller RIP. No native
 * sigsetjmp buffer layout is assumed or mixed with this layout. */
#if defined(PS4JVM_ZERO_JUMP_REFERENCE) && defined(_WIN32)
#define PS4JVM_ZERO_SYSV __attribute__((sysv_abi))
#else
#define PS4JVM_ZERO_SYSV
#endif
#ifdef __cplusplus
extern "C" {
#endif
typedef struct Ps4jvmZeroJumpBuffer {
    uint64_t registers[8];
    uint64_t save_mask;
    uint32_t mask[4];
    uint64_t mask_error;
} Ps4jvmZeroJumpBuffer;
typedef struct Ps4jvmZeroJumpReport {
    int save_code, change_code, restored_query_code, cleanup_code;
    unsigned cases_completed, resumed_value, mask_restored, canaries_intact;
    uint64_t pair_mask_error;
} Ps4jvmZeroJumpReport;
/* A mask-query failure returns nonzero before any protected read, so Zero
 * SafeFetch follows its failure path rather than reading with an unsaved mask.
 * This is a port-specific fail-closed boundary, recorded in mask_error. */
int PS4JVM_ZERO_SYSV ps4jvm_zero_sigsetjmp(Ps4jvmZeroJumpBuffer*, int) __attribute__((returns_twice));
void PS4JVM_ZERO_SYSV ps4jvm_zero_siglongjmp(Ps4jvmZeroJumpBuffer*, int) __attribute__((noreturn));
int ps4jvm_zero_jump_probe(Ps4jvmZeroJumpReport*);
#ifdef __cplusplus
}
#endif
#endif
