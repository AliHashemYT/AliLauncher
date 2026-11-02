#pragma once
#include <jni.h>
extern "C" int orbiscraft_copy_bytes(int destination,int source,volatile jint* cancel);
extern "C" int orbiscraft_copy_register(JNIEnv*);
