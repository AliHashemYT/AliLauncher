/* Host-only syscall seam; production uses the bound public target headers. */
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <errno.h>
#include "jni.h"
#include "jni_util.h"
#include "target_option_types.h"
#include "sun_nio_ch_Net.h"
#ifdef __cplusplus
extern "C" {
#endif
jint fdval(JNIEnv*,jobject);
int NET_GetSockOpt(int,int,int,void*,int*);
int NET_SetSockOpt(int,int,int,const void*,int);
int ref_getsockopt(int,int,int,void*,socklen_t*);
int ref_setsockopt(int,int,int,const void*,socklen_t);
#define getsockopt ref_getsockopt
#define setsockopt ref_setsockopt
#ifdef __cplusplus
}
#endif
