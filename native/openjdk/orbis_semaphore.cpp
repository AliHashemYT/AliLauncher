#include "orbis_semaphore.h"
#include <orbis/libkernel.h>
#include <errno.h>
#include <limits.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

namespace {
constexpr uint64_t before_guard = UINT64_C(0x135ce94f86ba027d);
constexpr uint64_t after_guard = UINT64_C(0xec4217b06953fd82);
constexpr uint64_t initialized_cookie = UINT64_C(0x73656d615053344a);
constexpr uint32_t timeout_guard = UINT32_C(0x8b531eca);
constexpr uint32_t fifo_attribute = 1;
// A bounded relative wait lets an absolute realtime deadline observe clock
// changes and never truncates a large deadline to the native uint32_t ABI.
constexpr uint32_t realtime_slice_us = 1000000;

struct SemaphoreStorage {
  uint64_t before;
  uintptr_t handle;
  uint64_t cookie;
  uint64_t after;
};
template<typename T> struct Guarded {
  uint64_t before;
  T value;
  uint64_t after;
};
struct GuardedTimeout {
  uint64_t before;
  OrbisKernelUseconds value;
  uint32_t after;
};

static_assert(sizeof(void*) == 8 && sizeof(OrbisKernelSema) == 8,
              "Pinned SDK semaphore declaration must be pointer-sized");
static_assert(sizeof(SemaphoreStorage) == 32 && sizeof(sem_t) >= sizeof(SemaphoreStorage),
              "SDK sem_t cannot hold guarded adapter storage");
static_assert(sizeof(OrbisKernelUseconds) == 4 && offsetof(GuardedTimeout, value) == 8 &&
              offsetof(GuardedTimeout, after) == 12, "Native timeout output ABI differs");
static_assert(sizeof(OrbisKernelTimeval) == 16 && offsetof(OrbisKernelTimeval, tv_usec) == 8,
              "Native realtime timeval declaration differs");
static_assert(__is_same(decltype(&sceKernelCreateSema),
  int32_t (*)(OrbisKernelSema*, const char*, uint32_t, int32_t, int32_t,
              const OrbisKernelSemaOptParam*)), "SDK create signature differs");
static_assert(__is_same(decltype(&sceKernelDeleteSema),
  int32_t (*)(OrbisKernelSema)), "SDK delete signature differs");
static_assert(__is_same(decltype(&sceKernelSignalSema),
  int32_t (*)(OrbisKernelSema, int)), "SDK signal signature differs");
static_assert(__is_same(decltype(&sceKernelPollSema),
  int32_t (*)(OrbisKernelSema, int)), "SDK poll signature differs");
static_assert(__is_same(decltype(&sceKernelWaitSema),
  int32_t (*)(OrbisKernelSema, int32_t, OrbisKernelUseconds*)),
  "SDK wait signature differs");

int failure(int error) { errno = error; return -1; }

// Native libkernel returns 0x8002xxxx BSD error codes. Do not copy its low
// bits into MUSL/Windows errno: EAGAIN, ETIMEDOUT, ENOSYS, and EOVERFLOW differ.
int translated_error(int32_t result) {
  switch (static_cast<uint32_t>(result)) {
    case ORBIS_KERNEL_ERROR_EPERM: return EPERM;
    case ORBIS_KERNEL_ERROR_ENOENT: return ENOENT;
    case ORBIS_KERNEL_ERROR_ESRCH: return ESRCH;
    case ORBIS_KERNEL_ERROR_EINTR: return EINTR;
    case ORBIS_KERNEL_ERROR_EIO: return EIO;
    case ORBIS_KERNEL_ERROR_ENOMEM: return ENOMEM;
    case ORBIS_KERNEL_ERROR_EACCES: return EACCES;
    case ORBIS_KERNEL_ERROR_EFAULT: return EFAULT;
    case ORBIS_KERNEL_ERROR_EBUSY: return EBUSY;
    case ORBIS_KERNEL_ERROR_EEXIST: return EEXIST;
    case ORBIS_KERNEL_ERROR_EINVAL: return EINVAL;
    case ORBIS_KERNEL_ERROR_ENFILE: return ENFILE;
    case ORBIS_KERNEL_ERROR_EMFILE: return EMFILE;
    case ORBIS_KERNEL_ERROR_ENOSPC: return ENOSPC;
    case ORBIS_KERNEL_ERROR_EAGAIN: return EAGAIN;
    case ORBIS_KERNEL_ERROR_ENOTSUP: return ENOTSUP;
    case ORBIS_KERNEL_ERROR_ETIMEDOUT: return ETIMEDOUT;
    case ORBIS_KERNEL_ERROR_ENOSYS: return ENOSYS;
    case ORBIS_KERNEL_ERROR_EIDRM: return EIDRM;
    case ORBIS_KERNEL_ERROR_EOVERFLOW: return EOVERFLOW;
    case ORBIS_KERNEL_ERROR_ECANCELED: return ECANCELED;
    default: return EIO;
  }
}
int result_to_posix(int32_t result) {
  return result == 0 ? 0 : failure(translated_error(result));
}
template<typename T> bool intact(const Guarded<T>& raw) {
  return raw.before == before_guard && raw.after == after_guard;
}
bool load_handle(sem_t* semaphore, OrbisKernelSema* handle) {
  if (!semaphore) { errno = EINVAL; return false; }
  SemaphoreStorage storage = {};
  // Access POD bytes instead of aliasing the SDK's MUSL sem_t as another type.
  memcpy(&storage, semaphore, sizeof(storage));
  if (storage.before != before_guard || storage.after != after_guard ||
      storage.cookie != initialized_cookie) { errno = EINVAL; return false; }
  *handle = reinterpret_cast<OrbisKernelSema>(storage.handle);
  return true;
}
int realtime(struct timespec* now) {
  Guarded<OrbisKernelTimeval> raw = {before_guard, {}, after_guard};
  const int32_t code = sceKernelGettimeofday(&raw.value);
  if (!intact(raw)) return failure(EFAULT);
  if (code) return result_to_posix(code);
  if (raw.value.tv_sec < 0 || raw.value.tv_usec < 0 || raw.value.tv_usec >= 1000000)
    return failure(EPROTO);
  now->tv_sec = static_cast<time_t>(raw.value.tv_sec);
  now->tv_nsec = static_cast<long>(raw.value.tv_usec * 1000);
  return 0;
}
}

int ps4jvm_orbis_sem_init(sem_t* semaphore, int pshared, unsigned value) {
  if (!semaphore || value > INT32_MAX) return failure(EINVAL);
  if (pshared != 0) return failure(ENOTSUP);
  memset(semaphore, 0, sizeof(*semaphore));
  Guarded<OrbisKernelSema> raw = {before_guard, nullptr, after_guard};
  // Names are native object labels. Give simultaneously live anonymous POSIX
  // objects distinct labels without allocation, sprintf, or another syscall.
  char name[24] = "ps4jvm-";
  const char digits[] = "0123456789abcdef";
  const uintptr_t address = reinterpret_cast<uintptr_t>(semaphore);
  for (unsigned i = 0; i < 16; ++i) name[7 + i] = digits[(address >> (60 - 4 * i)) & 15];
  const int32_t code = sceKernelCreateSema(&raw.value, name, fifo_attribute,
    static_cast<int32_t>(value), INT32_MAX, nullptr);
  if (!intact(raw)) return failure(EFAULT);
  if (code) return result_to_posix(code);
  // SDK declares a pointer; emulator implementations also use small integer
  // tokens. Preserve opaque bits, including zero, without dereferencing them.
  const SemaphoreStorage storage = {before_guard,
    reinterpret_cast<uintptr_t>(raw.value), initialized_cookie, after_guard};
  memcpy(semaphore, &storage, sizeof(storage));
  return 0;
}

int ps4jvm_orbis_sem_destroy(sem_t* semaphore) {
  OrbisKernelSema handle = nullptr;
  if (!load_handle(semaphore, &handle)) return -1;
  const int32_t code = sceKernelDeleteSema(handle);
  if (code) return result_to_posix(code);
  memset(semaphore, 0, sizeof(*semaphore));
  return 0;
}

int ps4jvm_orbis_sem_post(sem_t* semaphore) {
  OrbisKernelSema handle = nullptr;
  if (!load_handle(semaphore, &handle)) return -1;
  const int32_t code = sceKernelSignalSema(handle, 1);
  // The object has been initialized and this adapter always posts one token.
  // Native SignalSema reports EINVAL when count would exceed maxCount.
  if (static_cast<uint32_t>(code) == ORBIS_KERNEL_ERROR_EINVAL) return failure(EOVERFLOW);
  return result_to_posix(code);
}

int ps4jvm_orbis_sem_wait(sem_t* semaphore) {
  OrbisKernelSema handle = nullptr;
  if (!load_handle(semaphore, &handle)) return -1;
  return result_to_posix(sceKernelWaitSema(handle, 1, nullptr));
}

int ps4jvm_orbis_sem_trywait(sem_t* semaphore) {
  OrbisKernelSema handle = nullptr;
  if (!load_handle(semaphore, &handle)) return -1;
  const int32_t code = sceKernelPollSema(handle, 1);
  // Kernel polling uses EBUSY for no token; POSIX uses EAGAIN.
  if (static_cast<uint32_t>(code) == ORBIS_KERNEL_ERROR_EBUSY) return failure(EAGAIN);
  return result_to_posix(code);
}

int ps4jvm_orbis_sem_timedwait(sem_t* semaphore, const struct timespec* deadline) {
  if (!deadline) return failure(EINVAL);
  if (ps4jvm_orbis_sem_trywait(semaphore) == 0) return 0;
  if (errno != EAGAIN) return -1;
  if (deadline->tv_nsec < 0 || deadline->tv_nsec >= 1000000000L) return failure(EINVAL);
  OrbisKernelSema handle = nullptr;
  if (!load_handle(semaphore, &handle)) return -1;
  for (;;) {
    struct timespec now = {};
    if (realtime(&now) != 0) return -1;
    if (deadline->tv_sec < now.tv_sec ||
        (deadline->tv_sec == now.tv_sec && deadline->tv_nsec <= now.tv_nsec))
      return failure(ETIMEDOUT);
    uint32_t micros = realtime_slice_us;
    // Subtract only when seconds differ by at most one. This avoids signed
    // overflow for valid very large absolute deadlines.
    if (deadline->tv_sec == now.tv_sec ||
        (now.tv_sec < INT64_MAX && deadline->tv_sec == now.tv_sec + 1)) {
      const int64_t nanos = (deadline->tv_sec == now.tv_sec ? 0 : INT64_C(1000000000)) +
        static_cast<int64_t>(deadline->tv_nsec) - now.tv_nsec;
      const uint64_t rounded = static_cast<uint64_t>(nanos + 999) / 1000;
      if (rounded < micros) micros = static_cast<uint32_t>(rounded);
    }
    GuardedTimeout timeout = {before_guard, micros, timeout_guard};
    const int32_t code = sceKernelWaitSema(handle, 1, &timeout.value);
    if (timeout.before != before_guard || timeout.after != timeout_guard) return failure(EFAULT);
    if (code == 0) return 0;
    if (static_cast<uint32_t>(code) != ORBIS_KERNEL_ERROR_ETIMEDOUT)
      return result_to_posix(code);
  }
}
