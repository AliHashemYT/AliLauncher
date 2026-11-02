#include <jni.h>
extern jboolean VerifyClassForMajorVersion(JNIEnv*, jclass, char*, jint, jint);

JNIEXPORT jint JNICALL Java_VerifierReference_verify(JNIEnv* env, jclass ignored,
                                                    jclass type, jint major) {
    (void)ignored;
    char message[4096] = {0};
    return VerifyClassForMajorVersion(env, type, message, sizeof(message), major);
}
