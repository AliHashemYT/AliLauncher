#include "jvm_runner.h"
#include "../ps4/runtime_host.h"
#include <cstring>

extern "C" int ps4j_jvm_run_prx(const char* path, const Ps4jJvmRequest* request,
                               Ps4jJvmReport* report, Ps4jJvmStage stage, void* context) {
    if (!report) return PS4J_JVM_INVALID_REQUEST;
    std::memset(report, 0, sizeof(*report)); report->schema = 1;
    if (!request || !request->exit_hook) return report->failure = PS4J_JVM_INVALID_REQUEST;
    if (stage) stage("jvm.module-load", context);
    const int32_t module = ps4j_load_module(path);
    report->module_code = module;
    if (module < 0) return report->failure = PS4J_JVM_MODULE_FAILED;
    void* address = nullptr;
    if (stage) stage("jvm.module-symbol", context);
    const int code = ps4j_module_symbol(module, "JNI_CreateJavaVM", &address);
    if (code != 0 || !address) {
        report->module_code = code;
        ps4j_unload_module(module);
        return report->failure = PS4J_JVM_SYMBOL_FAILED;
    }
    const int result = ps4j_jvm_run_main(reinterpret_cast<Ps4jCreateJavaVm>(address), request, report, stage, context);
    report->module_code = module;
    /* HotSpot retains process-wide signal/TLS state: keep a used JVM loaded until app exit. */
    if (!report->create_attempted) ps4j_unload_module(module);
    return result;
}
