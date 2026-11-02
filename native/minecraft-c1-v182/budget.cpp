#include <stdio.h>
extern "C" void ps4java_memory_census_json(FILE*);
#include <stdio.h>
extern "C" void ps4java_transitions_json(FILE*);
#include <stdio.h>
extern "C" void ps4java_render_sample_json(FILE*);
#include <stdio.h>
extern "C" {void ps4java_native_alloc_json(FILE*);void ps4java_wsi_json(FILE*);}
#include <stdio.h>
extern "C" {void ps4java_display_json(FILE*);void ps4java_fps_json(FILE*);void ps4java_io_json(FILE*);void ps4java_native_heap_json(FILE*);void ps4java_output_status_json(FILE*);}
#include "runtime.h"
#include "orbis_pool_probe.h"
#include <stdint.h>
#include <errno.h>
#include <pthread.h>
#include <orbis/libkernel.h>
static unsigned allowed=1,chosen=1,heap=0;static int heap_gate;
extern "C" int ps4java_experiment_processors(void){
 struct {uint64_t a,mask,b;} value={UINT64_C(0x9012abcd3456ef78),0,UINT64_C(0x9012abcd3456ef78)};
 scePthreadGetaffinity(pthread_self(),&value.mask);
 if(value.a==UINT64_C(0x9012abcd3456ef78)&&value.b==value.a&&value.mask&&!(value.mask&~UINT64_C(255))){allowed=__builtin_popcountll(value.mask);unsigned want=ps4java_runtime_cpu();chosen=allowed<want?allowed:want;}
 return chosen;
}
extern "C" unsigned ps4java_experiment_allowed_cores(void){return allowed;}
extern "C" int ps4java_select_heap(void){
 heap=0;
 Ps4jvmPoolReport p={};heap_gate=ps4jvm_pool_probe(&p);if(heap_gate||!p.canaries_intact)return heap_gate=EPROTO;
 unsigned want=ps4java_runtime_heap_mib();
 // 1.81: largest span eroded398MiB beyond its1552MiB physical Java backing.
 // Add256MiB uncertainty and64MiB reservation/alignment allowance. Not a GPU cap.
 const uint64_t required=(uint64_t(want)+64+398+256)*1048576ULL;
 if((want!=1024&&want!=1536&&want!=2048)||p.direct_largest_bytes<required||p.flexible_available<96ULL*1048576ULL)return heap_gate=ENOMEM;

 heap=want;return 0;
}
extern "C" uint64_t ps4java_selected_heap_bytes(void){return uint64_t(heap)*1048576ULL;}
extern "C" void ps4java_budget_json(FILE* out){
 int saved=errno;Ps4jvmPoolReport p={};int code=ps4jvm_pool_probe(&p);
 fprintf(out,",\"memoryPools\":{\"queryCode\":%d,\"directQueryCode\":%d,\"flexibleQueryCode\":%d,\"canaries\":%s,\"directCapacityBytes\":%llu,\"directLargestFreeBytes\":%llu,\"flexibleAvailableBytes\":%llu,\"chosenProcessors\":%u,\"observedAllowedCores\":%u,\"heapLimitMiB\":%u,\"heapAdmissionCode\":%d,\"codeCacheLimitMiB\":64,\"metaspaceLimitMiB\":128,\"javaStackSettingMiB\":2,\"terminationSignalReceived\":%d,\"scope\":\"read_only_pool_snapshot;_exact_requested_heap_or_admission_failure;_headroom_is_not_a_GPU_cap\"}",code,p.direct_code,p.flexible_code,p.canaries_intact?"true":"false",(unsigned long long)p.direct_capacity,(unsigned long long)p.direct_largest_bytes,(unsigned long long)p.flexible_available,chosen,allowed,heap,heap_gate,ps4java_shutdown_signal());
 fprintf(out,",\"heapExperiment\":{\"requestedMiB\":%d,\"selectedMiB\":%u,\"silentDowngradeAllowed\":false,\"reservationPaddingAllowanceMiB\":64,\"baselineSpanErosionBeyondJavaMiB\":398,\"uncertaintyMarginMiB\":256,\"gpuCapEnabled\":false}",ps4java_runtime_heap_mib(),heap);
 ps4java_runtime_json(out);ps4java_thread_budget_json(out);ps4java_gpu_budget_json(out);ps4java_display_json(out);ps4java_fps_json(out);ps4java_io_json(out);ps4java_native_heap_json(out);ps4java_output_status_json(out);ps4java_native_alloc_json(out);ps4java_wsi_json(out);ps4java_render_sample_json(out);ps4java_transitions_json(out);ps4java_memory_census_json(out);errno=saved;
}

extern "C" int ps4java_resolution_admit(int w,int h){
 if(w==1280&&h==720)return 0;
 if(!((w==1600&&h==900)||(w==1920&&h==1080)))return EINVAL;
 Ps4jvmPoolReport p={};int e=ps4jvm_pool_probe(&p);
 if(e||!p.canaries_intact)return EPROTO;
 return p.flexible_available>=64ULL*1048576&&p.direct_largest_bytes>=256ULL*1048576?0:ENOMEM;
}
