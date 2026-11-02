#ifndef PS4JAVA_GPU_FAULT_H
#define PS4JAVA_GPU_FAULT_H
#include <stdint.h>
int ps4java_gpu_fault_install(int descriptor,uintptr_t main_anchor,const char* build_id,uint64_t run_id);
#endif
