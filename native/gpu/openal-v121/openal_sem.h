/* Scoped OpenAL adapter routing. No global SDK symbol is interposed.
 * Uses the existing project native kernel implementation, including its errors.
 */
#ifndef PS4JAVA_OPENAL_V121_SEM_H
#define PS4JAVA_OPENAL_V121_SEM_H
#include "orbis_semaphore.h"
#include "openal_trace.h"
static_assert(sizeof(sem_t)==32, "The pinned OpenAL sem_t ABI must stay 32 bytes");
template<typename Function, typename... Arguments>
inline int ps4java_openal_sem_call(const char* operation, const char* error_operation,
    Function function, Arguments... arguments)
{
    const int entry_errno = errno;
    ps4java_openal_mark(operation, 0);
    errno = entry_errno;
    const int result = function(arguments...);
    const int call_errno = errno;
    ps4java_openal_mark(operation, 1, result);
    ps4java_openal_mark(error_operation, 1, call_errno);
    errno = call_errno;
    return result;
}
inline int ps4java_openal_sem_init(sem_t* sem, int shared, unsigned value)
{ return ps4java_openal_sem_call("openal-sem-init", "openal-sem-init-errno", ps4jvm_orbis_sem_init, sem, shared, value); }
inline int ps4java_openal_sem_destroy(sem_t* sem)
{ return ps4java_openal_sem_call("openal-sem-destroy", "openal-sem-destroy-errno", ps4jvm_orbis_sem_destroy, sem); }
inline int ps4java_openal_sem_post(sem_t* sem)
{ return ps4java_openal_sem_call("openal-sem-post", "openal-sem-post-errno", ps4jvm_orbis_sem_post, sem); }
inline int ps4java_openal_sem_wait(sem_t* sem)
{ return ps4java_openal_sem_call("openal-sem-wait", "openal-sem-wait-errno", ps4jvm_orbis_sem_wait, sem); }
inline int ps4java_openal_sem_trywait(sem_t* sem)
{ return ps4java_openal_sem_call("openal-sem-trywait", "openal-sem-trywait-errno", ps4jvm_orbis_sem_trywait, sem); }
#endif
