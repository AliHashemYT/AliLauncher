// Desktop test seam only; target units include public OpenOrbis declarations.
#ifndef PS4JVM_NIO_STREAM_REFERENCE_API_H
#define PS4JVM_NIO_STREAM_REFERENCE_API_H
#include <stdint.h>
#include <stddef.h>
#include "jni.h"
#include "orbis_io.h"
typedef struct ReferenceSignalMask { uint32_t words[4]; } ReferenceSignalMask;
struct ReferenceAction { void (*handler)(int); int flags; ReferenceSignalMask mask; uint32_t tail; };
#ifdef __cplusplus
static_assert(sizeof(ReferenceAction)==32 && offsetof(ReferenceAction,mask)==12,"reference BSD action");
extern "C" {
#endif
int64_t ref_read(int,void*,size_t);
int64_t ref_pread(int,void*,size_t,int64_t);
int64_t ref_write(int,const void*,size_t);
int64_t ref_lseek(int,int64_t,int);
int ref_close(int);
int ref_dup2(int,int);
int ref_socketpair(int,int,int,int*);
int ref_sigaction(int,const struct ReferenceAction*,struct ReferenceAction*);
int ref_sigemptyset(ReferenceSignalMask*);
uint64_t ref_pthread_self(void);
int ref_pthread_kill(uint64_t,int);
#ifdef __cplusplus
}
#endif
#endif
