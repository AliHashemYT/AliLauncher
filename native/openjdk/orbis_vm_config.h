#ifndef PS4JAVA_ORBIS_VM_CONFIG_H
#define PS4JAVA_ORBIS_VM_CONFIG_H
#ifdef __cplusplus
extern "C" {
#endif
/* Must be called by the embedding launcher before JNI_CreateJavaVM. No desktop
 * dladdr fallback, environment-derived JVM path, or bundled runtime is assumed. */
int ps4jvm_set_runtime_paths(const char* java_home, const char* libjvm_path,
                           const char* temporary_directory);
typedef struct Ps4jvmStartupState { int phase; int memory_code; int runtime_image_code; } Ps4jvmStartupState;
/* 0: init_2 not reached; 1: priority; 2: memory; 3: signal gate; 4: missing image.
 * Read-only diagnostic state, not authorization to bypass any startup gate. */
void ps4jvm_get_startup_state(Ps4jvmStartupState* result);
#ifdef __cplusplus
}
#endif
#endif
