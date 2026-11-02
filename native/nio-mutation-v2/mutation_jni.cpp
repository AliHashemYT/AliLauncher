#include "mutation.h"
#include "sun_nio_fs_UnixNativeDispatcher.h"
namespace {
const char* path(jlong value) { return reinterpret_cast<const char*>(static_cast<uintptr_t>(value)); }
void throw_error(JNIEnv* env, int error) {
    if (!error || env->ExceptionCheck()) return;
    jclass clazz = env->FindClass("sun/nio/fs/UnixException");
    if (!clazz) return;
    const jmethodID ctor = env->GetMethodID(clazz, "<init>", "(I)V");
    if (ctor) {
        jobject value = env->NewObject(clazz, ctor, static_cast<jint>(error));
        if (value) { env->Throw(static_cast<jthrowable>(value)); env->DeleteLocalRef(value); }
    }
    env->DeleteLocalRef(clazz);
}
}
extern "C" JNIEXPORT void JNICALL Java_sun_nio_fs_UnixNativeDispatcher_mkdir0(JNIEnv* env, jclass, jlong address, jint mode) {
    if (!env->ExceptionCheck()) throw_error(env, ps4jvm_mut_mkdir(path(address), static_cast<uint32_t>(mode)));
}
extern "C" JNIEXPORT void JNICALL Java_sun_nio_fs_UnixNativeDispatcher_rmdir0(JNIEnv* env, jclass, jlong address) {
    if (!env->ExceptionCheck()) throw_error(env, ps4jvm_mut_rmdir(path(address)));
}
extern "C" JNIEXPORT void JNICALL Java_sun_nio_fs_UnixNativeDispatcher_unlink0(JNIEnv* env, jclass, jlong address) {
    if (!env->ExceptionCheck()) throw_error(env, ps4jvm_mut_unlink(path(address)));
}
extern "C" JNIEXPORT void JNICALL Java_sun_nio_fs_UnixNativeDispatcher_rename0(JNIEnv* env, jclass, jlong source, jlong target) {
    if (!env->ExceptionCheck()) throw_error(env, ps4jvm_mut_rename(path(source), path(target)));
}
extern "C" JNIEXPORT void JNICALL Java_sun_nio_fs_UnixNativeDispatcher_chmod0(JNIEnv* env, jclass, jlong address, jint mode) {
    if (!env->ExceptionCheck()) throw_error(env, ps4jvm_mut_chmod(path(address), static_cast<uint32_t>(mode)));
}
extern "C" JNIEXPORT void JNICALL Java_sun_nio_fs_UnixNativeDispatcher_lstat0(JNIEnv* env, jclass, jlong address, jobject attrs) {
    if (env->ExceptionCheck()) return;
    if (!attrs) {
        jclass clazz = env->FindClass("java/lang/NullPointerException");
        if (clazz) { env->ThrowNew(clazz, "UnixFileAttributes"); env->DeleteLocalRef(clazz); }
        return;
    }
    Ps4jvmNioMetadata value = {};
    const int code = ps4jvm_mut_lstat(path(address), &value);
    if (code) { throw_error(env, code); return; }
    jclass clazz = env->GetObjectClass(attrs);
    if (!clazz) return;
    // Resolve all descriptors before publishing any field, with no stale
    // per-JVM cache or shared partially initialized field-ID array.
    const char* names[] = {"st_mode", "st_ino", "st_dev", "st_rdev", "st_nlink", "st_uid", "st_gid", "st_size",
        "st_atime_sec", "st_atime_nsec", "st_mtime_sec", "st_mtime_nsec", "st_ctime_sec", "st_ctime_nsec"};
    const bool ints[] = {true, false, false, false, true, true, true, false, false, false, false, false, false, false};
    const jlong values[] = {value.mode, value.inode, value.device, value.rdevice, value.links,
        static_cast<jint>(value.uid), static_cast<jint>(value.gid), value.bytes,
        value.access_seconds, value.access_nanoseconds, value.modified_seconds, value.modified_nanoseconds,
        value.changed_seconds, value.changed_nanoseconds};
    jfieldID fields[14] = {};
    for (unsigned i = 0; i < 14; ++i) {
        fields[i] = env->GetFieldID(clazz, names[i], ints[i] ? "I" : "J");
        if (!fields[i]) { env->DeleteLocalRef(clazz); return; }
    }
    for (unsigned i = 0; i < 14; ++i) {
        if (ints[i]) env->SetIntField(attrs, fields[i], static_cast<jint>(values[i]));
        else env->SetLongField(attrs, fields[i], values[i]);
        if (env->ExceptionCheck()) break;
    }
    env->DeleteLocalRef(clazz);
}
