// AliLauncher — created and maintained by AliHashemYT.
// Exact OpenJDK25 inference-verifier ABI; no bytecode verification bypass.
#pragma once
#include <jni.h>
extern "C" jboolean VerifyClassForMajorVersion(JNIEnv*,jclass,char*,jint,jint);
extern "C" jboolean ali237_verify(JNIEnv*,jclass,char*,jint,jint);
extern "C" void ali237_verifier_marker(int stage,int value);
extern "C" void ali237_verifier_counts(unsigned* calls,unsigned* failures);
