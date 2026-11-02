#include "orbis_fs.h"
#include "../libnio/orbis_metadata.h"
#include "sun_nio_fs_UnixNativeDispatcher.h"
#include <errno.h>

namespace {
const char* path(jlong address) { return reinterpret_cast<const char*>(static_cast<uintptr_t>(address)); }
void fail(JNIEnv* env, int error) {
    // Exact upstream UnixException(int), without libc errno side effects.
    jclass type = env->FindClass("sun/nio/fs/UnixException");
    if (!type) return;
    jmethodID constructor = env->GetMethodID(type, "<init>", "(I)V");
    jobject exception = constructor ? env->NewObject(type, constructor, static_cast<jint>(error)) : nullptr;
    if (exception) { env->Throw(static_cast<jthrowable>(exception)); env->DeleteLocalRef(exception); }
    env->DeleteLocalRef(type);
}
}
extern "C" JNIEXPORT jint JNICALL Java_sun_nio_fs_UnixNativeDispatcher_stat1(JNIEnv*, jclass, jlong address) {
    Ps4jvmNioMetadata value{};
    return ps4jvm_nio_read_metadata(path(address), &value) ? 0 : static_cast<jint>(value.mode);
}
extern "C" JNIEXPORT jboolean JNICALL Java_sun_nio_fs_UnixNativeDispatcher_exists0(JNIEnv*, jclass, jlong address) {
    Ps4jvmNioMetadata value{};
    return ps4jvm_nio_read_metadata(path(address), &value) ? JNI_FALSE : JNI_TRUE;
}
extern "C" JNIEXPORT void JNICALL Java_sun_nio_fs_UnixNativeDispatcher_access0(JNIEnv* env, jclass, jlong address, jint mode) {
    const int error = ps4jvm_fs_access(path(address), mode);
    if (error) fail(env, error);
}
extern "C" JNIEXPORT jint JNICALL Java_sun_nio_fs_UnixNativeDispatcher_open0(JNIEnv* env, jclass, jlong address, jint flags, jint mode) {
    int fd = -1;
    const int error = ps4jvm_fs_open(path(address), flags, mode, &fd);
    if (error) fail(env, error);
    return fd;
}
extern "C" JNIEXPORT void JNICALL Java_sun_nio_fs_UnixNativeDispatcher_close0(JNIEnv* env, jclass, jint fd) {
    const int error = ps4jvm_fs_close(fd);
    // Match the upstream close0 policy: do not retry or throw on EINTR.
    if (error && error != EINTR) fail(env, error);
}
extern "C" JNIEXPORT jint JNICALL Java_sun_nio_fs_UnixNativeDispatcher_read(JNIEnv* env, jclass, jint fd, jlong address, jint count) {
    int done = 0;
    const int error = ps4jvm_fs_read(fd, const_cast<char*>(path(address)), count, &done);
    if (error) { fail(env, error); return -1; }
    return done;
}
extern "C" JNIEXPORT jint JNICALL Java_sun_nio_fs_UnixNativeDispatcher_write(JNIEnv* env, jclass, jint fd, jlong address, jint count) {
    int done = 0;
    const int error = ps4jvm_fs_write(fd, path(address), count, &done);
    if (error) { fail(env, error); return -1; }
    return done;
}
extern "C" JNIEXPORT jlong JNICALL Java_sun_nio_fs_UnixNativeDispatcher_opendir0(JNIEnv* env, jclass, jlong address) {
    uint64_t token = 0;
    const int error = ps4jvm_fs_opendir(path(address), &token);
    if (error) fail(env, error);
    return static_cast<jlong>(token);
}
extern "C" JNIEXPORT jbyteArray JNICALL Java_sun_nio_fs_UnixNativeDispatcher_readdir(JNIEnv* env, jclass, jlong token) {
    char name[PS4JVM_NIO_FS_NAME_BYTES]; size_t bytes = 0;
    const int error = ps4jvm_fs_readdir(static_cast<uint64_t>(token), name, sizeof(name), &bytes);
    if (error) { fail(env, error); return nullptr; }
    if (!bytes) return nullptr;
    jbyteArray result = env->NewByteArray(static_cast<jsize>(bytes));
    if (result) env->SetByteArrayRegion(result, 0, static_cast<jsize>(bytes), reinterpret_cast<jbyte*>(name));
    return result;
}
extern "C" JNIEXPORT void JNICALL Java_sun_nio_fs_UnixNativeDispatcher_closedir(JNIEnv* env, jclass, jlong token) {
    const int error = ps4jvm_fs_closedir(static_cast<uint64_t>(token));
    if (error && error != EINTR) fail(env, error);
}
