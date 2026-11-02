#ifndef PS4JAVA_ORBIS_SYNC_PROBE_H
#define PS4JAVA_ORBIS_SYNC_PROBE_H
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
#define PS4JVM_SYNC_CASES 8
typedef struct Ps4jvmSyncProbeReport {
  unsigned schema;
  unsigned completed_cases;
  unsigned failed_cases;
  unsigned canaries_intact;
  size_t native_handle_storage_bytes;
  size_t sdk_mutexattr_bytes;
  size_t sdk_condattr_bytes;
  size_t sdk_threadattr_bytes;
  int case_codes[PS4JVM_SYNC_CASES];
  int worker_lock_code;
  int worker_signal_code;
  int worker_unlock_code;
  int timedwait_code;
  int join_code;
  int native_cond_clock;
  size_t observed_stack_bytes;
} Ps4jvmSyncProbeReport;
/* Runs real target imports. Never installs a handler or deliberately faults. */
int ps4jvm_sync_probe(Ps4jvmSyncProbeReport* result);
const char* ps4jvm_sync_case_name(unsigned index);
#ifdef __cplusplus
}
#endif
#endif
