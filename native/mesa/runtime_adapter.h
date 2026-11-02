#ifndef PS4JAVA_MESA_RUNTIME_ADAPTER_H
#define PS4JAVA_MESA_RUNTIME_ADAPTER_H
#include <pthread.h>
#include <stddef.h>
#include <time.h>
#ifdef __cplusplus
extern "C" {
#endif
int mesa_orbis_timespec_get(struct timespec* result, int base);
int mesa_orbis_cond_timedwait(pthread_cond_t* condition, pthread_mutex_t* mutex,
                            const struct timespec* monotonic_deadline);
int mesa_orbis_mutex_init(pthread_mutex_t* mutex, int recursive);
void mesa_orbis_set_trace_logger(void (*logger)(const char*));
void mesa_orbis_trace_allocation(const char* event, const void* owner,
                                const void* allocation, size_t bytes);
#ifdef __cplusplus
}
#endif
#endif
