#include "progress.h"
extern void __real_ps4java_native_performance_json(FILE*);
void __wrap_ps4java_native_performance_json(FILE* output) {
  __real_ps4java_native_performance_json(output);
  ps4java_exec_progress_json(output);
}
