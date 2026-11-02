#ifndef PS4JAVA_ORBIS_SEMAPHORE_H
#define PS4JAVA_ORBIS_SEMAPHORE_H

#include <semaphore.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Private HotSpot boundary only. These are POSIX-style 0/-1 results with
 * compiler-header errno values; no global SDK sem_* symbol is replaced.
 * The sem_t contains adapter state, never a native POSIX semaphore object.
 * Concurrent destruction, reinitialization, and pshared != 0 are unsupported. */
int ps4jvm_orbis_sem_init(sem_t* semaphore, int pshared, unsigned value);
int ps4jvm_orbis_sem_destroy(sem_t* semaphore);
int ps4jvm_orbis_sem_post(sem_t* semaphore);
int ps4jvm_orbis_sem_wait(sem_t* semaphore);
int ps4jvm_orbis_sem_trywait(sem_t* semaphore);
/* Absolute CLOCK_REALTIME deadline, as required by sem_timedwait. */
int ps4jvm_orbis_sem_timedwait(sem_t* semaphore, const struct timespec* deadline);

#ifdef __cplusplus
}
#endif
#endif
