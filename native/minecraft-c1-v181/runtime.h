#pragma once
#include <stdint.h>
#include <stdio.h>
#ifdef __cplusplus
extern "C" {
#endif
int ps4java_runtime_load(void);
int ps4java_runtime_overlay(void);
int ps4java_developer_mode(void);
int ps4java_runtime_heap_mib(void);
int ps4java_runtime_initial_heap_mib(void);
int ps4java_runtime_cpu(void);
int ps4java_runtime_width(void);
int ps4java_runtime_height(void);
uint64_t ps4java_runtime_mapping_audit_bytes(void);
void ps4java_runtime_json(FILE*);
void ps4java_thread_budget_json(FILE*);
void ps4java_gpu_budget_json(FILE*);
void ps4java_startup_marker(const char*);
int ps4java_shutdown_install(void);
int ps4java_shutdown_signal(void);
#ifdef __cplusplus
}
#endif
