#include "../../native/jni/jvm_runner.h"
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <vector>

static void stage(const char* name, void* context) {
    static_cast<std::vector<const char*>*>(context)->push_back(name);
}
static void JNICALL hooked_exit(jint code) {
    std::printf("{\"scenario\":\"exit-hook\",\"hookCalled\":true,\"javaExitCode\":%d,\"normalDestroyReached\":false}\n",code);
    std::fflush(stdout);
    std::exit(code==43?0:1);
}
int main(int argc, char** argv) {
    if (argc != 4) return 2;
    const char* unicode[] = {"rocket\xf0\x9f\x9a\x80", "\xe4\xb8\xad\xe6\x96\x87", "", "test value"};
    const char* invalid[] = {"\xc0\xaf"};
    Ps4jJvmRequest request{};
    request.class_path = argv[1]; request.heap_mb = 256;
    request.main_class = "RuntimeProbe";
    int expected = PS4J_JVM_OK;
    if (std::strcmp(argv[3], "runtime") == 0) {
        const char* args[] = {"--jni", argv[2]};
        request.argument_count = 2; request.arguments = args;
        Ps4jJvmReport report{};
        const int code = ps4j_jvm_run_main(JNI_CreateJavaVM, &request, &report, nullptr, nullptr);
        std::printf("{\"scenario\":\"runtime\",\"failure\":%d,\"vmCreated\":%d,\"java17\":%d,\"mainCalled\":%d,\"mainReturned\":%d,\"destroyCode\":%d}\n",
                    code, report.vm_created, report.java17_verified, report.main_called, report.main_returned, report.destroy_code);
        return code;
    }
    if (std::strcmp(argv[3], "unicode") == 0) {
        request.main_class = "RunnerArgumentProbe"; request.argument_count = 4; request.arguments = unicode;
    } else if (std::strcmp(argv[3], "missing") == 0) {
        request.main_class = "ClassThatIsNotPresent"; expected = PS4J_JVM_MAIN_NOT_FOUND;
    } else if (std::strcmp(argv[3], "exception") == 0) {
        request.main_class = "RunnerThrowingProbe"; expected = PS4J_JVM_MAIN_EXCEPTION;
    } else if (std::strcmp(argv[3], "invalid-utf8") == 0) {
        request.argument_count = 1; request.arguments = invalid; expected = PS4J_JVM_INVALID_REQUEST;
    } else if (std::strcmp(argv[3], "exit-hook") == 0) {
        request.main_class = "RunnerExitProbe"; request.exit_hook = hooked_exit;
    } else return 2;
    Ps4jJvmReport report{};
    std::vector<const char*> stages;
    const int code = ps4j_jvm_run_main(JNI_CreateJavaVM, &request, &report, stage, &stages);
    if (std::strcmp(argv[3],"exit-hook")==0) return 1;
    std::printf("{\"scenario\":\"%s\",\"failure\":%d,\"expectedFailure\":%d,\"vmCreated\":%d,\"java17\":%d,\"mainCalled\":%d,\"mainReturned\":%d,\"destroyCode\":%d,\"stages\":[",
                argv[3], code, expected, report.vm_created, report.java17_verified, report.main_called, report.main_returned, report.destroy_code);
    for (size_t i = 0; i < stages.size(); i++) std::printf("%s\"%s\"", i ? "," : "", stages[i]);
    std::printf("]}\n");
    if (code != expected) return 1;
    if (expected == PS4J_JVM_INVALID_REQUEST) return report.vm_created ? 1 : 0;
    return !report.vm_created || !report.java17_verified || report.destroy_code != JNI_OK ? 1 : 0;
}
