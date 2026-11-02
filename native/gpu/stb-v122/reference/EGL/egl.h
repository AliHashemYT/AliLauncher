#pragma once
/* Test-only public EGL call surface. Values are supplied by observer_reference.cpp. */
typedef void* EGLContext;
typedef unsigned int EGLBoolean;
typedef void (*__eglMustCastToProperFunctionPointerType)(void);
#define EGL_NO_CONTEXT ((EGLContext)0)
extern "C" EGLContext eglGetCurrentContext(void);
extern "C" EGLBoolean eglReleaseThread(void);
extern "C" __eglMustCastToProperFunctionPointerType eglGetProcAddress(const char*);
