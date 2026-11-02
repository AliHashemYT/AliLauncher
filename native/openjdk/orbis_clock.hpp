#ifndef PS4JAVA_ORBIS_CLOCK_HPP
#define PS4JAVA_ORBIS_CLOCK_HPP
/* CLOCK_* from the SDK's MUSL header are used as internal selectors only.
 * They are never passed to the Orbis clock_gettime import. */
#include "../ps4/runtime_host.h"
#include <orbis/libkernel.h>
#include <errno.h>
#include <limits.h>
#include <time.h>

static inline int ps4jvm_clock_gettime(clockid_t clock, struct timespec* value) {
  if (!value) { errno = EINVAL; return -1; }
  uint64_t seconds = 0, nanos = 0;
  if (clock == CLOCK_MONOTONIC) {
    uint64_t elapsed = 0;
    const int code = ps4j_monotonic_nanos(&elapsed);
    if (code) { errno = code > 0 ? code : EIO; return -1; }
    seconds = elapsed / 1000000000ULL;
    nanos = elapsed % 1000000000ULL;
  } else if (clock == CLOCK_REALTIME) {
    OrbisKernelTimeval wall = {};
    const int code = sceKernelGettimeofday(&wall);
    if (code || wall.tv_sec < 0 || wall.tv_usec < 0 || wall.tv_usec >= 1000000) {
      errno = EIO; return -1;
    }
    seconds = static_cast<uint64_t>(wall.tv_sec);
    nanos = static_cast<uint64_t>(wall.tv_usec) * 1000ULL;
  } else {
    errno = ENOTSUP; return -1;
  }
  if (seconds > INT64_MAX) { errno = EOVERFLOW; return -1; }
  value->tv_sec = static_cast<time_t>(seconds);
  value->tv_nsec = static_cast<long>(nanos);
  return 0;
}
#endif
