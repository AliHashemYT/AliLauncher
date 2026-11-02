#ifndef _GNU_SOURCE
#define _GNU_SOURCE 1
#endif
#include "orbis_sync_probe.h"
#include "orbis_clock.hpp"
#include <pthread.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>

namespace {
const uint64_t left_canary = UINT64_C(0xE149ACDF783025B6);
const uint64_t right_canary = UINT64_C(0x42B87936DCEFA501);
struct alignas(void*) ProtectedHandle {
  uint64_t before;
  uintptr_t opaque;
  uint64_t after;
  ProtectedHandle() : before(left_canary), opaque(0), after(right_canary) {}
  bool intact() const { return before == left_canary && after == right_canary; }
  template<class DeclaredType> DeclaredType* view() {
    // SDK types are declaration views only. Native APIs use one pointer-sized
    // handle, as recorded in shadPS4 v0.19.0's threads/pthread.h.
    return reinterpret_cast<DeclaredType*>(&opaque);
  }
};
static_assert(sizeof(uintptr_t) == 8, "Orbis target must use 8-byte pointers");
static_assert(offsetof(ProtectedHandle, opaque) == 8, "Canary must precede native storage");
static_assert(offsetof(ProtectedHandle, after) == 16, "Canary must immediately follow native storage");

struct WakeContext {
  ProtectedHandle* mutex;
  ProtectedHandle* condition;
  Ps4jvmSyncProbeReport* report;
  bool ready;
};
void* wake_worker(void* raw) {
  WakeContext* context = static_cast<WakeContext*>(raw);
  auto* mutex = context->mutex->view<pthread_mutex_t>();
  auto* condition = context->condition->view<pthread_cond_t>();
  context->report->worker_lock_code = pthread_mutex_lock(mutex);
  if (!context->report->worker_lock_code) {
    context->ready = true;
    context->report->worker_signal_code = pthread_cond_signal(condition);
    context->report->worker_unlock_code = pthread_mutex_unlock(mutex);
  }
  return reinterpret_cast<void*>(uintptr_t(0x534A564D));
}
void record(Ps4jvmSyncProbeReport* report, unsigned which, int code) {
  report->case_codes[which] = code;
  ++report->completed_cases;
  report->failed_cases += code != 0;
}
}

const char* ps4jvm_sync_case_name(unsigned which) {
  const char* names[PS4JVM_SYNC_CASES] = {"current thread stack", "recursive mutex",
    "normal mutex", "default condition clock", "condition wake and thread join",
    "pthread TLS", "native object cleanup", "pointer storage canaries"};
  return which < PS4JVM_SYNC_CASES ? names[which] : "unknown";
}

int ps4jvm_sync_probe(Ps4jvmSyncProbeReport* report) {
  if (!report) return EINVAL;
  memset(report, 0, sizeof(*report));
  report->schema = 1;
  report->native_handle_storage_bytes = sizeof(uintptr_t);
  report->sdk_mutexattr_bytes = sizeof(pthread_mutexattr_t);
  report->sdk_condattr_bytes = sizeof(pthread_condattr_t);
  report->sdk_threadattr_bytes = sizeof(pthread_attr_t);
  for (unsigned i = 0; i < PS4JVM_SYNC_CASES; ++i) report->case_codes[i] = ENOSYS;
  report->worker_lock_code = report->worker_signal_code = report->worker_unlock_code = ENOSYS;
  report->timedwait_code = report->join_code = ENOSYS;
  report->native_cond_clock = -1;

  ProtectedHandle thread_attribute, mutex_attribute, recursive_mutex;
  ProtectedHandle normal_mutex, condition_attribute, condition;
  auto* thread_attr = thread_attribute.view<pthread_attr_t>();
  auto* mutex_attr = mutex_attribute.view<pthread_mutexattr_t>();
  auto* recursive = recursive_mutex.view<pthread_mutex_t>();
  auto* normal = normal_mutex.view<pthread_mutex_t>();
  auto* cond_attr = condition_attribute.view<pthread_condattr_t>();
  auto* cond = condition.view<pthread_cond_t>();
  int cleanup_code = 0;

  int code = pthread_attr_init(thread_attr);
  bool thread_attr_initialized = code == 0;
  if (!code && !thread_attribute.intact()) code = EOVERFLOW;
  if (!code) code = pthread_attr_get_np(pthread_self(), thread_attr);
  void* bottom = nullptr;
  size_t bytes = 0;
  if (!code) code = pthread_attr_getstack(thread_attr, &bottom, &bytes);
  const uintptr_t current = reinterpret_cast<uintptr_t>(&thread_attribute);
  const uintptr_t start = reinterpret_cast<uintptr_t>(bottom);
  report->observed_stack_bytes = bytes;
  if (!code && (!bytes || start > UINTPTR_MAX - bytes || current < start || current >= start + bytes)) code = EFAULT;
  record(report, 0, code);

  code = pthread_mutexattr_init(mutex_attr);
  bool mutex_attr_initialized = code == 0;
  if (!code && !mutex_attribute.intact()) code = EOVERFLOW;
  if (!code) code = pthread_mutexattr_settype(mutex_attr, PTHREAD_MUTEX_RECURSIVE);
  int kind = -1;
  if (!code) code = pthread_mutexattr_gettype(mutex_attr, &kind);
  if (!code && kind != PTHREAD_MUTEX_RECURSIVE) code = EINVAL;
  if (!code) code = pthread_mutex_init(recursive, mutex_attr);
  bool recursive_initialized = code == 0;
  bool first_locked = false, second_locked = false;
  if (!code) { code = pthread_mutex_lock(recursive); first_locked = code == 0; }
  if (!code) { code = pthread_mutex_trylock(recursive); second_locked = code == 0; }
  if (second_locked) { const int unlocked = pthread_mutex_unlock(recursive); if (!code) code = unlocked; }
  if (first_locked) { const int unlocked = pthread_mutex_unlock(recursive); if (!code) code = unlocked; }
  record(report, 1, code);

  code = mutex_attr_initialized ? pthread_mutexattr_settype(mutex_attr, PTHREAD_MUTEX_NORMAL) : ENOSYS;
  if (!code) code = pthread_mutexattr_gettype(mutex_attr, &kind);
  if (!code && kind != PTHREAD_MUTEX_NORMAL) code = EINVAL;
  if (!code) code = pthread_mutex_init(normal, mutex_attr);
  bool normal_initialized = code == 0;
  if (!code) code = pthread_mutex_lock(normal);
  if (!code) code = pthread_mutex_unlock(normal);
  record(report, 2, code);

  code = pthread_condattr_init(cond_attr);
  bool cond_attr_initialized = code == 0;
  if (!code && !condition_attribute.intact()) code = EOVERFLOW;
  clockid_t clock = -1;
  if (!code) code = pthread_condattr_getclock(cond_attr, &clock);
  report->native_cond_clock = clock;
  if (!code && clock != 0) code = EINVAL; // Orbis realtime, not a passed-in MUSL ID.
  if (!code) code = pthread_cond_init(cond, cond_attr);
  bool condition_initialized = code == 0;
  record(report, 3, code);

  code = normal_initialized && condition_initialized ? pthread_mutex_lock(normal) : ENOSYS;
  bool main_locked = code == 0;
  WakeContext context = {&normal_mutex, &condition, report, false};
  pthread_t worker = {};
  bool worker_started = false;
  if (!code) { code = pthread_create(&worker, nullptr, wake_worker, &context); worker_started = code == 0; }
  if (!code) {
    struct timespec deadline = {};
    code = ps4jvm_clock_gettime(CLOCK_REALTIME, &deadline) == 0 ? 0 : errno;
    deadline.tv_sec += 2;
    while (!code && !context.ready) {
      report->timedwait_code = pthread_cond_timedwait(cond, normal, &deadline);
      code = report->timedwait_code;
    }
  }
  if (main_locked) { const int unlocked = pthread_mutex_unlock(normal); if (!code) code = unlocked; }
  if (worker_started) {
    void* returned = nullptr;
    report->join_code = pthread_join(worker, &returned);
    if (!code) code = report->join_code;
    if (!code && returned != reinterpret_cast<void*>(uintptr_t(0x534A564D))) code = EIO;
    if (!code) code = report->worker_lock_code ? report->worker_lock_code :
                     report->worker_signal_code ? report->worker_signal_code : report->worker_unlock_code;
  }
  record(report, 4, code);

  pthread_key_t key = {};
  code = pthread_key_create(&key, nullptr);
  if (!code) {
    int marker = 173;
    code = pthread_setspecific(key, &marker);
    if (!code && pthread_getspecific(key) != &marker) code = EIO;
    const int removed = pthread_key_delete(key);
    if (!code) code = removed;
  }
  record(report, 5, code);

  #define DESTROY_IF(flag, call) do { if (flag) { int destroyed = (call); if (!cleanup_code) cleanup_code = destroyed; } } while (0)
  DESTROY_IF(condition_initialized, pthread_cond_destroy(cond));
  DESTROY_IF(cond_attr_initialized, pthread_condattr_destroy(cond_attr));
  DESTROY_IF(normal_initialized, pthread_mutex_destroy(normal));
  DESTROY_IF(recursive_initialized, pthread_mutex_destroy(recursive));
  DESTROY_IF(mutex_attr_initialized, pthread_mutexattr_destroy(mutex_attr));
  DESTROY_IF(thread_attr_initialized, pthread_attr_destroy(thread_attr));
  #undef DESTROY_IF
  record(report, 6, cleanup_code);

  report->canaries_intact = thread_attribute.intact() && mutex_attribute.intact() &&
    recursive_mutex.intact() && normal_mutex.intact() && condition_attribute.intact() && condition.intact();
  record(report, 7, report->canaries_intact ? 0 : EOVERFLOW);
  return report->failed_cases ? EIO : 0;
}
