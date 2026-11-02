#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "orbis_pool_probe.h"
static Ps4jvmPoolReport pool;static int wanted=2048,code;
extern "C" int ps4jvm_pool_probe(Ps4jvmPoolReport* out){*out=pool;return code;}
extern "C" int ps4java_runtime_heap_mib(void){return wanted;}
extern "C" int ps4java_select_heap(void);
extern "C" uint64_t ps4java_selected_heap_bytes(void);
int main(){
 pool.canaries_intact=1;pool.direct_largest_bytes=2926ULL*1048576;pool.flexible_available=325ULL*1048576;
 assert(!ps4java_select_heap()&&ps4java_selected_heap_bytes()==2048ULL*1048576);
 pool.direct_largest_bytes=2765ULL*1048576;assert(ps4java_select_heap()!=0&&ps4java_selected_heap_bytes()==0);
 wanted=1536;assert(!ps4java_select_heap()&&ps4java_selected_heap_bytes()==1536ULL*1048576);
 wanted=2560;pool.direct_largest_bytes=4096ULL*1048576;assert(ps4java_select_heap()!=0&&ps4java_selected_heap_bytes()==0);
 wanted=2048;pool.flexible_available=80ULL*1048576;assert(ps4java_select_heap()!=0);pool.flexible_available=325ULL*1048576;
 pool.canaries_intact=0;assert(ps4java_select_heap()!=0);pool.canaries_intact=1;code=-5;assert(ps4java_select_heap()!=0);
 puts("ADMISSION_REFERENCE_PASS exact2GiB_or_failure_explicit1536_only_no_silent_downgrade_no2560_yet");
}
