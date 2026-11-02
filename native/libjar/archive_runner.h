#ifndef PS4JAVA_ARCHIVE_RUNNER_H
#define PS4JAVA_ARCHIVE_RUNNER_H
#include <jni.h>
#include <stddef.h>
#include <stdint.h>
struct Ps4ArchiveJavaReport {
    int code, stage, exception_stage, input_verified, frame_pushed, frame_popped, exception_cleared;
    int read_attempted, read_returned, read_result, load_attempted, load_returned, load_result;
    uint64_t class_bytes, jar_bytes;
    char class_sha256[65], jar_sha256[65], exception_type[128];
};
// The caller owns this VM and must destroy it even when this probe fails.
extern "C" int ps4jvm_archive_java(JNIEnv*, const unsigned char*, size_t, const char*,
    const char* jar_path, uint64_t jar_bytes, const char* jar_sha256,
    Ps4ArchiveJavaReport*, void (*trace)(const char*));
extern "C" int ps4jvm_archive_java_format(const Ps4ArchiveJavaReport*, int vm_destroyed, char*, size_t);
#endif
