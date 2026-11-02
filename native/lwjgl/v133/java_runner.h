#pragma once
#include <jni.h>
#include <stddef.h>
#include <stdint.h>
struct Ps4LwjglHookReport { int load_calls, env_code, env_valid, load_returned, load_code, unload_calls, upstream_code; };
struct Ps4LwjglJavaReport {
    int code, stage, exception_stage, input_verified, frame_pushed, frame_popped, exception_cleared;
    int call_attempted, call_returned, result;
    uint64_t jar_bytes;
    char jar_sha256[65], exception_type[128];
};
extern Ps4LwjglHookReport ps4jvm_lwjgl_hook_report;
extern "C" void ps4jvm_lwjgl_set_trace(void (*)(const char*));
extern "C" int ps4jvm_lwjgl_java(JNIEnv*, const char*, uint64_t, const char*, Ps4LwjglJavaReport*, void (*)(const char*));
extern "C" int ps4jvm_lwjgl_java_format(const Ps4LwjglJavaReport*, const Ps4LwjglHookReport*, int, char*, size_t);
