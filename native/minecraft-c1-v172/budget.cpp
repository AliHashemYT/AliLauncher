#include "runtime.h"
#include "orbis_pool_probe.h"
#include <stdint.h>
#include <errno.h>
#include <pthread.h>
#include <orbis/libkernel.h>
static unsigned allowed=1,chosen=1,heap=1024;static int heap_gate;
extern "C" int ps4java_experiment_processors(void){
 struct {uint64_t a,mask,b;} value={UINT64_C(0x9012abcd3456ef78),0,UINT64_C(0x9012abcd3456ef78)};
 scePthreadGetaffinity(pthread_self(),&value.mask);
 if(value.a==UINT64_C(0x9012abcd3456ef78)&&value.b==value.a&&value.mask&&!(value.mask&~UINT64_C(255))){allowed=__builtin_popcountll(value.mask);unsigned want=ps4java_runtime_cpu();chosen=allowed<want?allowed:want;}
 return chosen;
}
extern "C" unsigned ps4java_experiment_allowed_cores(void){return allowed;}
extern "C" int ps4java_select_heap(void){
 Ps4jvmPoolReport p={};heap_gate=ps4jvm_pool_probe(&p);if(heap_gate||!p.canaries_intact)return heap_gate=EPROTO;
 unsigned want=ps4java_runtime_heap_mib();
 // Preserve at least 1 GiB of contiguous direct capacity for graphics/native
 // work. This is a conservative admission gate, not proof of whole-process use.
 while(want>1024&&p.direct_largest_bytes<(uint64_t(want)+1024)*1048576ULL)want=want==2048?1536:1024;
 if(p.direct_largest_bytes<(uint64_t(want)+1024)*1048576ULL||p.flexible_available<96ULL*1048576ULL)return heap_gate=ENOMEM;
 heap=want;return 0;
}
extern "C" uint64_t ps4java_selected_heap_bytes(void){return uint64_t(heap)*1048576ULL;}
extern "C" void ps4java_budget_json(FILE* out){
 int saved=errno;Ps4jvmPoolReport p={};int code=ps4jvm_pool_probe(&p);
 fprintf(out,",\"memoryPools\":{\"queryCode\":%d,\"directQueryCode\":%d,\"flexibleQueryCode\":%d,\"canaries\":%s,\"directCapacityBytes\":%llu,\"directLargestFreeBytes\":%llu,\"flexibleAvailableBytes\":%llu,\"chosenProcessors\":%u,\"observedAllowedCores\":%u,\"heapLimitMiB\":%u,\"heapAdmissionCode\":%d,\"codeCacheLimitMiB\":64,\"metaspaceLimitMiB\":128,\"javaStackSettingMiB\":2,\"terminationSignalReceived\":%d,\"scope\":\"read_only_pool_snapshot_not_total_free_RAM_or_verified_safe_heap_maximum\"}",code,p.direct_code,p.flexible_code,p.canaries_intact?"true":"false",(unsigned long long)p.direct_capacity,(unsigned long long)p.direct_largest_bytes,(unsigned long long)p.flexible_available,chosen,allowed,heap,heap_gate,ps4java_shutdown_signal());
 ps4java_runtime_json(out);ps4java_thread_budget_json(out);ps4java_gpu_budget_json(out);errno=saved;
}
