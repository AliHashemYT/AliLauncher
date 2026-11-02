#ifndef PS4JAVA_NATIVE_PERFORMANCE_H
#define PS4JAVA_NATIVE_PERFORMANCE_H
#include <stdio.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Call first on the intended VM worker before constructing its JVM arguments.
 * The first guarded query is cached; the helper NEVER changes affinity. */
int ps4java_performance_processor_count(void);
/* Optional name-filtered public thread counters, disabled by default. */
void ps4java_native_performance_enable_thread_detail(int enabled);
/* Both entry points throttle kernel sampling to one attempt per10 seconds.
 * json appends ,"nativePerformance":{...} to an existing object. */
void ps4java_native_performance_sample(uint64_t monotonic_us);
void ps4java_native_performance_json(FILE*);
#ifdef __cplusplus
}
#endif
#endif
