/* Mesa's SDK boundary uses the clock functions already verified by the native
 * diagnostics. Linux CLOCK_* numeric constants must never reach Orbis imports. */
#include "runtime_adapter.h"
#include "runtime_host.h"
#include "c11/time.h"
#include <errno.h>
#include <stdint.h>
#include <limits.h>
#include <stdio.h>

/* Native Orbis mutex attributes are opaque pointer handles. The pinned SDK's
 * pthread_mutexattr_t is a four-byte musl value, which cannot hold that handle.
 * These declarations bind the actual kernel imports with their native storage
 * ABI; the mutex's SDK storage is larger than its native pointer handle. */
typedef struct mesa_orbis_mutexattr_object* MesaOrbisMutexattr;
extern int mesa_native_mutexattr_init(MesaOrbisMutexattr*)
    __asm__("pthread_mutexattr_init");
extern int mesa_native_mutexattr_settype(MesaOrbisMutexattr*, int)
    __asm__("pthread_mutexattr_settype");
extern int mesa_native_mutexattr_destroy(MesaOrbisMutexattr*)
    __asm__("pthread_mutexattr_destroy");
extern int mesa_native_mutex_init(pthread_mutex_t*, const MesaOrbisMutexattr*)
    __asm__("pthread_mutex_init");
_Static_assert(sizeof(MesaOrbisMutexattr) == 8, "Expected Orbis x86-64 attribute handle");
_Static_assert(sizeof(pthread_mutex_t) >= sizeof(void*), "Mutex must hold native handle");
_Static_assert(PTHREAD_MUTEX_RECURSIVE == 2, "Native Orbis recursive mutex type");

int mesa_orbis_mutex_init(pthread_mutex_t* mutex, int recursive) {
    if (!mutex) return EINVAL;
    if (!recursive) return mesa_native_mutex_init(mutex, NULL);
    MesaOrbisMutexattr attribute = NULL;
    int code = mesa_native_mutexattr_init(&attribute);
    if (code) return code;
    code = mesa_native_mutexattr_settype(&attribute, PTHREAD_MUTEX_RECURSIVE);
    if (!code) code = mesa_native_mutex_init(mutex, &attribute);
    const int destroy_code = mesa_native_mutexattr_destroy(&attribute);
    if (!code && destroy_code) {
        pthread_mutex_destroy(mutex);
        return destroy_code;
    }
    return code;
}

/* The diagnostic invokes this probe serially. The callback remains installed
 * only during the probe and the selected allocation traces run on its caller. */
static void (*mesa_trace_logger)(const char*);

void mesa_orbis_set_trace_logger(void (*logger)(const char*)) {
    mesa_trace_logger = logger;
}

void mesa_orbis_trace_allocation(const char* event, const void* owner,
                                const void* allocation, size_t bytes) {
    if (!mesa_trace_logger) return;
    const int saved_errno = errno;
    char line[192];
    snprintf(line, sizeof(line), "%s owner=%p allocation=%p bytes=%zu errno=%d",
             event, owner, allocation, bytes, saved_errno);
    mesa_trace_logger(line);
    errno = saved_errno;
}

int mesa_orbis_timespec_get(struct timespec* result, int base) {
    if (!result) return 0;
    uint64_t value = 0;
    if (base == TIME_UTC) {
        if (ps4j_wall_millis(&value) != 0) return 0;
        result->tv_sec = (time_t)(value / 1000);
        result->tv_nsec = (long)((value % 1000) * 1000000);
        return base;
    }
    if (base == TIME_MONOTONIC || base == TIME_MONOTONIC_RAW) {
        if (ps4j_monotonic_nanos(&value) != 0) return 0;
        result->tv_sec = (time_t)(value / 1000000000);
        result->tv_nsec = (long)(value % 1000000000);
        return base;
    }
    /* CPU-time clocks remain unsupported; never substitute wall time. */
    return 0;
}

int mesa_orbis_cond_timedwait(pthread_cond_t* condition, pthread_mutex_t* mutex,
                            const struct timespec* monotonic_deadline) {
    if (!condition || !mutex || !monotonic_deadline || monotonic_deadline->tv_sec < 0 ||
        monotonic_deadline->tv_nsec < 0 || monotonic_deadline->tv_nsec >= 1000000000) return EINVAL;
    if ((uint64_t)monotonic_deadline->tv_sec > UINT64_MAX / 1000000000) return EOVERFLOW;
    const uint64_t seconds = (uint64_t)monotonic_deadline->tv_sec * 1000000000;
    if (UINT64_MAX - seconds < (uint64_t)monotonic_deadline->tv_nsec) return EOVERFLOW;
    uint64_t now_mono = 0, now_wall = 0;
    if (ps4j_monotonic_nanos(&now_mono) != 0 || ps4j_wall_millis(&now_wall) != 0) return EIO;
    const uint64_t deadline = seconds +
        (uint64_t)monotonic_deadline->tv_nsec;
    const uint64_t remaining = deadline > now_mono ? deadline - now_mono : 0;
    if (now_wall > UINT64_MAX / 1000000 || UINT64_MAX - now_wall * 1000000 < remaining) return EOVERFLOW;
    uint64_t wall_deadline = now_wall * 1000000 + remaining;
    // Wall time has millisecond resolution. Round live deadlines upward to
    // avoid returning early; expired deadlines still enter the actual wait so
    // it releases and reacquires the mutex as POSIX requires.
    if (remaining) {
        if (UINT64_MAX - wall_deadline < 1000000) return EOVERFLOW;
        wall_deadline += 1000000;
    }
    const struct timespec absolute_wall = {(time_t)(wall_deadline / 1000000000),
        (long)(wall_deadline % 1000000000)};
    /* POSIX's default condition-variable clock is realtime. No SDK clock ID is
     * passed to the kernel. A wall-clock change during the wait can affect it. */
    return pthread_cond_timedwait(condition, mutex, &absolute_wall);
}
