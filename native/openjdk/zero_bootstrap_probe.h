#ifndef PS4JAVA_ZERO_BOOTSTRAP_PROBE_H
#define PS4JAVA_ZERO_BOOTSTRAP_PROBE_H
#include <stdint.h>
#include <stdio.h>
typedef struct Ps4jvmZeroBootstrapReport {
    int code, image_code, jar_code, class_code, builtin_code, locate_code, module_code, configuration_code;
    int attempted, create_returned, create_code, vm_present, env_present, java_executed;
    int destroy_attempted, destroy_returned;
    int arithmetic_code, callback_code, thread_code, file_code, destroy_code;
    int arithmetic_result, callback_calls, thread_bytes, file_bytes, exception_stage;
    int64_t callback_result;
    uint64_t image_bytes, jar_bytes, class_bytes;
    char image_sha256[65], jar_sha256[65], class_sha256[65];
    int gc_attempted, gc_returned, gc_code, gc_result;
    int gc_collection_proven, gc_reference_dequeued, gc_referent_cleared, gc_strong_sentinel_preserved;
    int stress_attempted, stress_returned, stress_code;
    int stress_callback_calls, stress_callback_thread_mask, stress_callback_errors, stress_synchronization_proven;
    int64_t stress_result;
    int zip_attempted, zip_returned, zip_code, zip_result;
} Ps4jvmZeroBootstrapReport;
#ifdef __cplusplus
extern "C" {
#endif
int ps4jvm_zero_bootstrap_probe(Ps4jvmZeroBootstrapReport*, void (*stage)(const char*));
void ps4jvm_zero_bootstrap_json(FILE*,const Ps4jvmZeroBootstrapReport*);
#ifdef __cplusplus
}
#endif
#endif
