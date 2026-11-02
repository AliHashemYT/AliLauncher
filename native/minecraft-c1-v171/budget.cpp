#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <errno.h>
#include <pthread.h>
#include <orbis/libkernel.h>
#include "orbis_pool_probe.h"
static unsigned allowed=1,chosen=1;
extern "C" int ps4java_experiment_processors(void){
 struct {uint64_t a,mask,b;} value={UINT64_C(0x9012abcd3456ef78),0,UINT64_C(0x9012abcd3456ef78)};
 scePthreadGetaffinity(pthread_self(),&value.mask);
 if(value.a==UINT64_C(0x9012abcd3456ef78)&&value.b==value.a&&value.mask&&!(value.mask&~UINT64_C(255))){allowed=__builtin_popcountll(value.mask);chosen=allowed<4?allowed:4;}
 return chosen;
}
extern "C" unsigned ps4java_experiment_allowed_cores(void){return allowed;}
extern "C" void ps4java_budget_json(FILE* out){
 int saved=errno;Ps4jvmPoolReport p={};int code=ps4jvm_pool_probe(&p);
 fprintf(out,",\"memoryPools\":{\"queryCode\":%d,\"directQueryCode\":%d,\"flexibleQueryCode\":%d,\"canaries\":%s,\"directCapacityBytes\":%llu,\"directLargestFreeBytes\":%llu,\"flexibleAvailableBytes\":%llu,\"chosenProcessors\":%u,\"observedAllowedCores\":%u,\"heapLimitMiB\":1024,\"codeCacheLimitMiB\":64,\"metaspaceLimitMiB\":128,\"javaStackSettingMiB\":8,\"scope\":\"read_only_pool_snapshot_not_total_free_RAM_or_verified_safe_heap_maximum\"}",code,p.direct_code,p.flexible_code,p.canaries_intact?"true":"false",(unsigned long long)p.direct_capacity,(unsigned long long)p.direct_largest_bytes,(unsigned long long)p.flexible_available,chosen,allowed);errno=saved;
}
