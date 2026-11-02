/* Test seam only. Production uses the installed OpenOrbis declarations. */
#ifndef PS4JAVA_SELECTOR_REFERENCE_API_H
#define PS4JAVA_SELECTOR_REFERENCE_API_H
#include <stdint.h>
#include <stddef.h>
#include <jni.h>
#include "reference_event.h"
#ifdef __cplusplus
extern "C" {
#endif
struct ReferenceTimespec { int64_t tv_sec, tv_nsec; };
int ref_kqueue(void);
int ref_kevent(int,const struct kevent*,int,struct kevent*,int,const struct ReferenceTimespec*);
int ref_pipe(int*);
int ref_fcntl(int,int,...);
int ref_close(int);
int64_t ref_read(int,void*,size_t);
int64_t ref_write(int,const void*,size_t);
jint fdval(JNIEnv*,jobject);
jint convertReturnVal(JNIEnv*,jint,jboolean);
void initInetAddressIDs(JNIEnv*);
#ifdef __cplusplus
}
#endif
#endif
