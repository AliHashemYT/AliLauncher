#include "jni_bootstrap_probe.h"
#include "orbis_vm_config.h"
#include "orbis_module_bridge.h"
#include <jni.h>
#include <errno.h>
#include <stdint.h>

extern "C" int ps4jvm_bootstrap_probe(Ps4jvmBootstrapReport* report) {
    if (!report) return EINVAL;
    *report = {}; report->return_code = -999;
    char name[256]; int32_t module = -1; uintptr_t base = 0;
    report->locate_code = ps4jvm_address_module(reinterpret_cast<void*>(&JNI_CreateJavaVM),
                                               name, sizeof(name), &module, &base);
    if (report->locate_code) return report->locate_code;
    report->module_code = ps4jvm_set_bootstrap_module(module);
    if (report->module_code) return report->module_code;
    // Deliberately absent image: init_2 rejects initialization before the class
    // loader runs. Desktop module fixtures are never promoted to runtime images.
    report->paths_code = ps4jvm_set_runtime_paths("/data/ps4java/runtime-probe",
                                                 "/app0/eboot.bin", "/data/ps4java");
    if (report->paths_code) return report->paths_code;
    JavaVMOption options[] = {
        {const_cast<char*>("-Xms8m"), nullptr}, {const_cast<char*>("-Xmx32m"), nullptr},
        {const_cast<char*>("-XX:MaxRAM=128m"), nullptr}, {const_cast<char*>("-XX:+UseSerialGC"), nullptr},
        {const_cast<char*>("-XX:ThreadPriorityPolicy=0"), nullptr},
        {const_cast<char*>("-XX:ActiveProcessorCount=1"), nullptr},
        {const_cast<char*>("-XX:-UsePerfData"), nullptr}, {const_cast<char*>("-Xrs"), nullptr}
    };
    JavaVMInitArgs args = {}; args.version = JNI_VERSION_1_8;
    args.nOptions = sizeof(options)/sizeof(options[0]); args.options = options;
    JavaVM* vm = nullptr; JNIEnv* env = nullptr;
    report->attempted = 1;
    report->return_code = JNI_CreateJavaVM(&vm, reinterpret_cast<void**>(&env), &args);
    report->vm_present = vm != nullptr; report->env_present = env != nullptr;
    Ps4jvmStartupState state = {}; ps4jvm_get_startup_state(&state);
    report->startup_phase = state.phase; report->memory_code = state.memory_code;
    report->runtime_image_code = state.runtime_image_code;
    // A blocked attempt is a useful diagnostic result, never a Java readiness pass.
    return report->return_code == JNI_ERR && !vm && !env && state.phase >= 1 ? 0 : EPROTO;
}
