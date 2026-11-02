#include "orbis_metadata.h"
#include "sun_nio_fs_UnixNativeDispatcher.h"
extern "C" {
#include "jni_util.h"
}
#include <atomic>
#include <string.h>
namespace {
// Exact pinned UnixNativeDispatcher attribute names, order and descriptors.
const char* const names[] = {"st_mode", "st_ino", "st_dev", "st_rdev", "st_nlink", "st_uid", "st_gid", "st_size",
    "st_atime_sec", "st_atime_nsec", "st_mtime_sec", "st_mtime_nsec", "st_ctime_sec", "st_ctime_nsec"};
const char* const types[] = {"I", "J", "J", "J", "I", "I", "I", "J", "J", "J", "J", "J", "J", "J"};
std::atomic<jfieldID> fields[14];
std::atomic<bool> initialized{false};
void unix_exception(JNIEnv* env, int error) {
    // Preserve the upstream UnixException(int) construction and throw path.
    jobject value = JNU_NewObjectByName(env, "sun/nio/fs/UnixException", "(I)V", error);
    if (value != nullptr) { env->Throw(static_cast<jthrowable>(value)); env->DeleteLocalRef(value); }
}
}
extern "C" JNIEXPORT jint JNICALL Java_sun_nio_fs_UnixNativeDispatcher_init(JNIEnv* env, jclass) {
    if (initialized.load(std::memory_order_acquire)) return 0;
    jclass clazz = env->FindClass("sun/nio/fs/UnixFileAttributes");
    if (!clazz) return 0; // Keep the real pending JNI exception.
    jfieldID selected[14] = {};
    for (unsigned i = 0; i < 14; ++i) {
        selected[i] = env->GetFieldID(clazz, names[i], types[i]);
        if (!selected[i]) { env->DeleteLocalRef(clazz); return 0; }
    }
    for (unsigned i = 0; i < 14; ++i) fields[i].store(selected[i], std::memory_order_relaxed);
    initialized.store(true, std::memory_order_release);
    env->DeleteLocalRef(clazz);
    // No *at, time-changing, xattr or birth-time capability is advertised.
    return 0;
}
extern "C" JNIEXPORT jbyteArray JNICALL Java_sun_nio_fs_UnixNativeDispatcher_getcwd(JNIEnv* env, jclass) {
    char path[PS4JVM_NIO_PATH_BYTES]; size_t bytes = 0;
    const int code = ps4jvm_nio_current_directory(path, sizeof(path), &bytes);
    if (code) { unix_exception(env, code); return nullptr; }
    jbyteArray output = env->NewByteArray(static_cast<jsize>(bytes));
    if (output) env->SetByteArrayRegion(output, 0, static_cast<jsize>(bytes), reinterpret_cast<const jbyte*>(path));
    return output;
}
extern "C" JNIEXPORT void JNICALL Java_sun_nio_fs_UnixNativeDispatcher_stat0(JNIEnv* env, jclass, jlong address, jobject attrs) {
    if (!initialized.load(std::memory_order_acquire)) {
        JNU_ThrowByName(env, "java/lang/IllegalStateException", "Unix metadata fields not initialized"); return;
    }
    if (!attrs) { JNU_ThrowNullPointerException(env, "UnixFileAttributes"); return; }
    Ps4jvmNioMetadata value = {};
    const int code = ps4jvm_nio_read_metadata(reinterpret_cast<const char*>(static_cast<uintptr_t>(address)), &value);
    if (code) { unix_exception(env, code); return; }
    const jlong values[] = {value.mode, value.inode, value.device, value.rdevice, value.links,
        static_cast<jint>(value.uid), static_cast<jint>(value.gid), value.bytes,
        value.access_seconds, value.access_nanoseconds, value.modified_seconds, value.modified_nanoseconds,
        value.changed_seconds, value.changed_nanoseconds};
    for (unsigned i = 0; i < 14; ++i) {
        const jfieldID field = fields[i].load(std::memory_order_relaxed);
        if (types[i][0] == 'I') env->SetIntField(attrs, field, static_cast<jint>(values[i]));
        else env->SetLongField(attrs, field, values[i]);
    }
}
extern "C" JNIEXPORT jbyteArray JNICALL Java_sun_nio_fs_UnixNativeDispatcher_strerror(JNIEnv* env, jclass, jint error) {
    const char* text = ps4jvm_nio_error_message(error);
    const jsize bytes = static_cast<jsize>(strlen(text));
    jbyteArray output = env->NewByteArray(bytes);
    if (output) env->SetByteArrayRegion(output, 0, bytes, reinterpret_cast<const jbyte*>(text));
    return output;
}
