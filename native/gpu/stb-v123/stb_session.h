#pragma once
#include <jni.h>
#include <stdio.h>
#ifdef __cplusplus
extern "C" {
#endif
int ps4java_gpu_java_stb(JNIEnv*);
int ps4java_gpu_java_stb_verified(void);
void ps4java_gpu_java_stb_json(FILE*);
#ifdef __cplusplus
}
#endif
