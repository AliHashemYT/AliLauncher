/* Read-only, bounded public BSD RUSAGE_THREAD clock; unsupported is -1, never fake CPU. */
#include <jni.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <stdatomic.h>
#include "../native-performance-v164/abi.h"
#if defined(PS4JAVA_THREAD_CLOCK_REFERENCE)
extern int clock_reference_rusage(int,void*);
#define current_rusage clock_reference_rusage
#else
#include <sys/resource.h>
_Static_assert(RUSAGE_THREAD==1,"public SDK thread usage selector");
extern int current_rusage(int,void*) __asm__("getrusage");
#endif
static atomic_int disabled;
JNIEXPORT jlong JNICALL Java_org_ps4java_launch_ChunkTimings_threadCpuNanos(JNIEnv* env,jclass cls){
 (void)env;(void)cls;int saved=errno;if(atomic_load_explicit(&disabled,memory_order_relaxed)){errno=saved;return -1;}
 const uint64_t guard=UINT64_C(0xe28364af571b9c20);
 struct {uint64_t before[2];_Alignas(16) unsigned char bytes[512];uint64_t after[2];} box;
 memset(&box,0xa5,sizeof(box));box.before[0]=box.before[1]=box.after[0]=box.after[1]=guard;
 Ps4jPerfRusage r={0};r.user.seconds=r.user.microseconds=r.system.seconds=r.system.microseconds=-1;memcpy(box.bytes,&r,sizeof(r));
 int rc=current_rusage(1,box.bytes),valid=!rc&&box.before[0]==guard&&box.before[1]==guard&&box.after[0]==guard&&box.after[1]==guard;
 for(unsigned i=sizeof(r);i<sizeof(box.bytes);i++)if(box.bytes[i]!=0xa5)valid=0;
 memcpy(&r,box.bytes,sizeof(r));int64_t us=-1;
 if(valid&&r.user.seconds>=0&&r.system.seconds>=0&&r.user.microseconds>=0&&r.user.microseconds<1000000&&r.system.microseconds>=0&&r.system.microseconds<1000000&&r.user.seconds<INT64_MAX/2000000000&&r.system.seconds<INT64_MAX/2000000000){
  int64_t seconds=r.user.seconds+r.system.seconds;int64_t fraction=r.user.microseconds+r.system.microseconds;
  if(seconds<=(INT64_MAX/1000-fraction)/1000000)us=seconds*1000000+fraction;
 }
 if(us<0)atomic_store_explicit(&disabled,1,memory_order_relaxed);errno=saved;return us>=0?(jlong)(us*1000):-1;
}
