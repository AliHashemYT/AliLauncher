#include "java_runner.h"
extern "C" jint JNICALL ps4jvm_lwjgl_core_onload(JavaVM*, void*);
extern "C" void JNICALL ps4jvm_lwjgl_core_onunload(JavaVM*, void*);
static_assert(__is_same(decltype(&ps4jvm_lwjgl_core_onload), jint (JNICALL *)(JavaVM*, void*)), "OnLoad ABI");
static_assert(__is_same(decltype(&ps4jvm_lwjgl_core_onunload), void (JNICALL *)(JavaVM*, void*)), "OnUnload ABI");
Ps4LwjglHookReport ps4jvm_lwjgl_hook_report={};
static void (*hook_trace)(const char*);
extern "C" void ps4jvm_lwjgl_set_trace(void (*trace)(const char*)) { hook_trace=trace; }
extern "C" JNIEXPORT jint JNICALL JNI_OnLoad_lwjgl(JavaVM* vm, void* reserved) {
    ++ps4jvm_lwjgl_hook_report.load_calls;
    if(hook_trace)hook_trace("LWJGL actual native OnLoad begin");
    JNIEnv* env=nullptr;
    ps4jvm_lwjgl_hook_report.env_code=vm?vm->GetEnv(reinterpret_cast<void**>(&env),JNI_VERSION_1_8):JNI_ERR;
    ps4jvm_lwjgl_hook_report.env_valid=env!=nullptr;
    if(ps4jvm_lwjgl_hook_report.env_code!=JNI_OK||!env)return JNI_ERR;
    jint code=ps4jvm_lwjgl_core_onload(vm,reserved);
    ps4jvm_lwjgl_hook_report.load_returned=1;ps4jvm_lwjgl_hook_report.upstream_code=code;
    // Built-in JNI libraries require JNI 1.8. GetEnv above verifies the actual
    // VM supports it; upstream LWJGL uses the compatible JNI 1.6 subset.
    // Preserve the real initializer result separately and never promote failure.
    code=code==JNI_VERSION_1_6?JNI_VERSION_1_8:JNI_ERR;
    ps4jvm_lwjgl_hook_report.load_code=code;
    if(hook_trace)hook_trace("LWJGL actual native OnLoad returned");
    return code;
}
extern "C" JNIEXPORT void JNICALL JNI_OnUnload_lwjgl(JavaVM* vm, void* reserved) {
    ++ps4jvm_lwjgl_hook_report.unload_calls;
    ps4jvm_lwjgl_core_onunload(vm,reserved);
}
