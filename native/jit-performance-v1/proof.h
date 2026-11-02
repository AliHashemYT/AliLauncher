#ifndef PS4JAVA_JIT_EXECUTION_PROOF_H
#define PS4JAVA_JIT_EXECUTION_PROOF_H
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#ifdef __cplusplus
extern "C" {
#endif
enum {PS4JAVA_PROOF_KERNELS=3,PS4JAVA_PROOF_MAP_BYTES=16384,PS4JAVA_PROOF_DATA_WORDS=4096};
typedef struct Ps4JavaJitProofOps {
    void* (*map_rw)(size_t,int*);
    int (*protect)(void*,size_t,int);
    int (*query)(void*,void**,void**,int32_t*);
    int (*unmap)(void*,size_t);
    uint64_t (*clock_us)(void);
    int (*guard_begin)(void*,size_t);
    int (*execute)(void*,uint64_t,uint64_t,const uint64_t*,uint64_t*,int*);
    int (*guard_end)(void);
} Ps4JavaJitProofOps;
typedef struct Ps4JavaJitProofReport {
    int code,map_code,rx_code,query_code,restore_rw_code,unmap_code,guard_begin_code,guard_end_code;
    unsigned started,query_canaries,query_contains,code_unchanged,data_canaries,checks,executions,generated_code_executed,fault_signal;
    int observed_protection;
    uint64_t code_bytes,benchmark_iterations,benchmark_repetitions,native_us[3],generated_us[3],native_checksums[3],generated_checksums[3],total_us;
} Ps4JavaJitProofReport;
int ps4java_jit_proof_run(Ps4JavaJitProofReport*,const Ps4JavaJitProofOps*,void(*)(const char*));
void ps4java_jit_proof_json(FILE*,const Ps4JavaJitProofReport*);
uint64_t ps4java_jit_reference(unsigned,uint64_t,uint64_t,const uint64_t*);
int ps4java_jit_execution_run(void(*)(const char*));
void ps4java_jit_execution_json(FILE*);
#ifdef __cplusplus
}
#endif
#endif
