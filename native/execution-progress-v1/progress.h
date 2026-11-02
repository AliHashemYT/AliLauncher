#ifndef PS4JAVA_EXECUTION_PROGRESS_H
#define PS4JAVA_EXECUTION_PROGRESS_H
#include <stdint.h>
#include <stdio.h>
#ifdef __cplusplus
extern "C" {
#endif
// Register only from the owning process/thread. No system-wide name lookup.
void ps4java_exec_progress_register(uintptr_t owner,uint32_t tid,const char* name);
// 4096 observed negative branch offsets, not chunks or forward progress.
void ps4java_exec_progress_tick(const unsigned char* klass,int klass_size,
                              const unsigned char* method,int method_size,int bci);
void ps4java_exec_progress_json(FILE* output);
#ifdef __cplusplus
}
#endif
#endif
