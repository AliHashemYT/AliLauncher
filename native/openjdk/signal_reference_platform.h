#ifndef PS4JVM_SIGNAL_REFERENCE_PLATFORM_H
#define PS4JVM_SIGNAL_REFERENCE_PLATFORM_H
#include <stdint.h>
#include <stddef.h>
// Injected desktop boundary declarations only. Never used by target builds.
typedef void* pthread_t;
struct pthread_attr_t { uintptr_t storage[7]; };
extern "C" pthread_t pthread_self();
extern "C" int pthread_kill(pthread_t, int);
extern "C" int pthread_attr_init(pthread_attr_t*);
extern "C" int pthread_attr_get_np(pthread_t, pthread_attr_t*);
extern "C" int pthread_attr_getstack(const pthread_attr_t*, void**, size_t*);
extern "C" int pthread_attr_destroy(pthread_attr_t*);
extern "C" int usleep(unsigned);
#endif
