#include <jni.h>
#ifdef __ORBIS__
#include "../../native/ps4/runtime_host.h"
#else
#include <chrono>
#endif
#include <cstdint>

extern "C" JNIEXPORT jlong JNICALL Java_RuntimeProbe_nativeRoundTrip(JNIEnv* env, jclass, jobject buffer, jlong seed) {
    auto* bytes = static_cast<std::uint8_t*>(env->GetDirectBufferAddress(buffer));
    const jlong capacity = env->GetDirectBufferCapacity(buffer);
    if (!bytes || capacity < 1 || capacity > 1024 * 1024) {
        env->ThrowNew(env->FindClass("java/lang/IllegalArgumentException"), "Expected a small direct buffer");
        return 0;
    }
    jlong sum = seed;
    for (jlong i = 0; i < capacity; ++i) sum += bytes[i];
    bytes[0] = 255;
    return sum;
}
extern "C" JNIEXPORT jlong JNICALL Java_RuntimeProbe_nativeClock(JNIEnv* env, jclass) {
#ifdef __ORBIS__
    std::uint64_t value = 0;
    if (ps4j_monotonic_nanos(&value) != 0) {
        jclass error = env->FindClass("java/lang/IllegalStateException");
        if (error) env->ThrowNew(error, "PS4 monotonic clock failed");
        return 0;
    }
    return static_cast<jlong>(value);
#else
    (void)env;
    return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
#endif
}
