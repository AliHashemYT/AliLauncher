#pragma once
#include <jni.h>
#ifdef __cplusplus
extern "C" {
#endif
// Call in the launcher service JVM after platform module/API initialization.
int orbiscraft_auth_register(JNIEnv*);
// Return0 only when every auth-owned display/input handle is released.
int orbiscraft_auth_close(void);
#ifdef __cplusplus
}
#endif
