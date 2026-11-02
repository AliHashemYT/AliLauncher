#pragma once
#ifdef __cplusplus
#include <jni.h>
extern "C" {
#endif
int orbiscraft_handoff_init(int,const char*const*);
#ifdef __cplusplus
int orbiscraft_handoff_register(JNIEnv*);
#endif
int orbiscraft_handoff_exec(void);
int orbiscraft_handoff_prepare(void);
void orbiscraft_handoff_clear(void);
int orbiscraft_account_verified(void);
int orbiscraft_account_current(void);
#ifdef __cplusplus
}
#endif
