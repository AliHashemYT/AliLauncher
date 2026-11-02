#ifndef PS4JAVA_JVM_RUNNER_H
#define PS4JAVA_JVM_RUNNER_H
#include <jni.h>
#ifdef __cplusplus
extern "C" {
#endif

typedef jint (JNICALL *Ps4jCreateJavaVm)(JavaVM**, void**, void*);
typedef void (*Ps4jJvmStage)(const char* stage, void* context);
typedef void (JNICALL *Ps4jJvmExit)(jint code);
typedef struct Ps4jJvmRequest {
    const char* class_path;
    const char* java_home;
    const char* main_class; /* JNI internal name, e.g. net/minecraft/client/main/Main */
    int heap_mb;
    int argument_count;
    const char* const* arguments; /* UTF-8. Never copied to logs or reports. */
    Ps4jJvmExit exit_hook; /* On Orbis this is required and must never return. */
} Ps4jJvmRequest;
enum Ps4jJvmFailure {
    PS4J_JVM_OK = 0,
    PS4J_JVM_INVALID_REQUEST = 1,
    PS4J_JVM_ALLOCATION_FAILED = 2,
    PS4J_JVM_CREATE_FAILED = 3,
    PS4J_JVM_JAVA17_REQUIRED = 4,
    PS4J_JVM_MAIN_NOT_FOUND = 5,
    PS4J_JVM_ARGUMENT_FAILED = 6,
    PS4J_JVM_MAIN_EXCEPTION = 7,
    PS4J_JVM_DESTROY_FAILED = 8,
    PS4J_JVM_MODULE_FAILED = 9,
    PS4J_JVM_SYMBOL_FAILED = 10
};
typedef struct Ps4jJvmReport {
    int schema;
    int failure;
    int create_attempted;
    int exit_hook_registered;
    int vm_created;
    int java17_verified;
    int main_called;
    int main_returned;
    int create_code;
    int destroy_code;
    int module_code;
} Ps4jJvmReport;

/* Blocks for the VM lifetime. Caller must save state and hold its profile lock. */
int ps4j_jvm_run_main(Ps4jCreateJavaVm create_vm, const Ps4jJvmRequest* request,
                     Ps4jJvmReport* report, Ps4jJvmStage stage, void* context);
#ifdef __ORBIS__
/* Requires an actual PS4 Java17 PRX; desktop libjvm binaries cannot be used. */
int ps4j_jvm_run_prx(const char* absolute_path, const Ps4jJvmRequest* request,
                    Ps4jJvmReport* report, Ps4jJvmStage stage, void* context);
#endif
#ifdef __cplusplus
}
#endif
#endif
