#include <jni.h>
#include <stdint.h>
#include <limits.h>
#include "orbis_modules.h"

/* Native backend for an explicit org.lwjgl.system.orbis Java integration.
 * Never exports Linux dlopen JNI names or reports a desktop OS identity. */
JNIEXPORT jint JNICALL Java_org_lwjgl_system_orbis_OrbisNative_nload(
    JNIEnv *env, jclass clazz, jstring path) {
    const char *utf;
    int32_t result;
    (void)clazz;
    if (!path) return PS4J_LWJGL_INVALID_PATH;
    utf = (*env)->GetStringUTFChars(env, path, NULL);
    if (!utf) return PS4J_LWJGL_INVALID_PATH;
    result = ps4j_lwjgl_module_open(utf, NULL);
    (*env)->ReleaseStringUTFChars(env, path, utf);
    return result;
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_system_orbis_OrbisNative_nsymbol(
    JNIEnv *env, jclass clazz, jint module, jstring symbol) {
    const char *utf;
    void *address = NULL;
    (void)clazz;
    if (!symbol) return 0;
    utf = (*env)->GetStringUTFChars(env, symbol, NULL);
    if (!utf) return 0;
    const int code = ps4j_lwjgl_module_symbol(module, utf, &address);
    (*env)->ReleaseStringUTFChars(env, symbol, utf);
    if (code) {
        jclass error = (*env)->FindClass(env, "java/lang/UnsatisfiedLinkError");
        if (error) (*env)->ThrowNew(env, error, "Orbis native symbol lookup failed");
        return 0;
    }
    return (jlong)(uintptr_t)address;
}
JNIEXPORT jint JNICALL Java_org_lwjgl_system_orbis_OrbisNative_nunload(
    JNIEnv *env, jclass clazz, jint module) {
    (void)env; (void)clazz;
    return ps4j_lwjgl_module_close(module);
}
JNIEXPORT jint JNICALL Java_org_lwjgl_system_SharedLibraryUtil_getLibraryPath(
    JNIEnv *env, jclass clazz, jlong handle, jlong out, jint capacity) {
    (void)env; (void)clazz;
    /* On Orbis the Java library implementation widens an int module handle.
     * Reject dlopen-style pointers and process path requests. */
    if (handle <= 0 || handle > INT32_MAX || capacity < 0) return 0;
    size_t required = ps4j_lwjgl_module_path((int32_t)handle,
        (char *)(uintptr_t)out, (size_t)capacity);
    return required > INT32_MAX ? 0 : (jint)required;
}
