#ifndef PS4JAVA_NIO_METADATA_RUNNER_H
#define PS4JAVA_NIO_METADATA_RUNNER_H
#include <jni.h>
#include <stddef.h>
#include <stdint.h>

// Runs within the caller's existing VM. The caller owns VM destruction.
struct Ps4NioJavaReport {
    int code, stage, exception_stage, attempted, returned, result;
    int input_verified, frame_pushed, frame_popped, exception_cleared;
    uint64_t class_bytes;
    char class_sha256[65];
};
extern "C" int ps4jvm_nio_java_metadata(JNIEnv*, const unsigned char*, size_t,
    const char* expected_sha256, const char* first, const char* second,
    int64_t first_bytes, int64_t second_bytes, Ps4NioJavaReport*,
    void (*trace)(const char*));
extern "C" int ps4jvm_nio_java_format(const Ps4NioJavaReport*, int vm_destroyed,
    char*, size_t);
#endif
