#ifndef PS4JAVA_JNI_BOOTSTRAP_PROBE_H
#define PS4JAVA_JNI_BOOTSTRAP_PROBE_H
typedef struct Ps4jvmBootstrapReport {
    int locate_code, module_code, paths_code, attempted, return_code;
    int vm_present, env_present, startup_phase, memory_code, runtime_image_code;
} Ps4jvmBootstrapReport;
#ifdef __cplusplus
extern "C" {
#endif
/* Single real invocation of the closed initialization boundary. No runtime
 * image is supplied, and no flags weaken the production initialization gate. */
int ps4jvm_bootstrap_probe(Ps4jvmBootstrapReport* report);
#ifdef __cplusplus
}
#endif
#endif
