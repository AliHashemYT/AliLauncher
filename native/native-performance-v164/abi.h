#ifndef PS4JAVA_NATIVE_PERFORMANCE_ABI_H
#define PS4JAVA_NATIVE_PERFORMANCE_ABI_H
#include <stdint.h>
#include <stddef.h>
/* Wire layout only: FreeBSD9 amd64 resource.h, not the SDK MUSL rusage type. */
typedef struct { int64_t seconds,microseconds; } Ps4jPerfTimeval;
typedef struct {
 Ps4jPerfTimeval user,system;
 int64_t maxrss,ixrss,idrss,isrss,minflt,majflt,nswap,inblock,oublock,msgsnd,msgrcv,nsignals,nvcsw,nivcsw;
} Ps4jPerfRusage;
typedef struct { int64_t seconds,nanoseconds; } Ps4jPerfTimespec;
typedef struct { int32_t opaque;uint32_t tid;Ps4jPerfTimespec user,system; } Ps4jPerfProcStats;
_Static_assert(sizeof(Ps4jPerfRusage)==144,"FreeBSD9 amd64 rusage layout");
_Static_assert(offsetof(Ps4jPerfRusage,inblock)==88,"rusage block-input offset");
_Static_assert(offsetof(Ps4jPerfRusage,nvcsw)==128,"rusage context-switch offset");
_Static_assert(sizeof(Ps4jPerfProcStats)==40,"Public Orbis Proc_Stats layout");
_Static_assert(offsetof(Ps4jPerfProcStats,user)==8&&offsetof(Ps4jPerfProcStats,system)==24,"Orbis thread-time offsets");
#endif
