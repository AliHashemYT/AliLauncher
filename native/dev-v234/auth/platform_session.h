#pragma once
#if __has_include(<jni.h>)
#include <jni.h>
extern "C" int orbiscraft_platform_session_register(JNIEnv*);
#endif
extern "C" int orbiscraft_platform_session_forget();
extern "C" bool orbiscraft_platform_session_enabled();
extern "C" int orbiscraft_platform_session_preference(bool);
extern "C" int orbiscraft_platform_session_forget_client(const char*client);
