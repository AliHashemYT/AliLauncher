#define VK_NO_PROTOTYPES
#include <vulkan/vulkan_core.h>
#include <stdatomic.h>
#include <errno.h>
#include "runtime.h"
extern unsigned long long ps4java_mc_now_us(void);
static atomic_flag lock=ATOMIC_FLAG_INIT;
static struct {VkDeviceMemory memory;uint64_t bytes;} slots[4096];
static uint64_t live,peak,allocated,freed,unknown_frees,overflow,alloc_failures;
static _Atomic uint64_t wait_calls,wait_us,wait_timeouts,submit_calls,submit_us,pipelines,pipeline_us;
static void acquire(void){while(atomic_flag_test_and_set_explicit(&lock,memory_order_acquire))__builtin_ia32_pause();}
static void release(void){atomic_flag_clear_explicit(&lock,memory_order_release);}
extern VkResult __real_radv_AllocateMemory(VkDevice,const VkMemoryAllocateInfo*,const VkAllocationCallbacks*,VkDeviceMemory*);
extern void __real_radv_FreeMemory(VkDevice,VkDeviceMemory,const VkAllocationCallbacks*);
extern VkResult __real_vk_common_WaitForFences(VkDevice,uint32_t,const VkFence*,VkBool32,uint64_t);
extern VkResult __real_vk_common_QueueSubmit2(VkQueue,uint32_t,const VkSubmitInfo2*,VkFence);
extern VkResult __real_radv_CreateGraphicsPipelines(VkDevice,VkPipelineCache,uint32_t,const VkGraphicsPipelineCreateInfo*,const VkAllocationCallbacks*,VkPipeline*);
VkResult __wrap_radv_AllocateMemory(VkDevice d,const VkMemoryAllocateInfo* i,const VkAllocationCallbacks* a,VkDeviceMemory* m){
 VkResult code=__real_radv_AllocateMemory(d,i,a,m);int saved=errno;acquire();
 if(code!=VK_SUCCESS)++alloc_failures;else if(i&&m&&*m){unsigned n=0;for(;n<4096;n++)if(!slots[n].memory)break;if(n==4096)++overflow;else {slots[n].memory=*m;slots[n].bytes=i->allocationSize;live+=i->allocationSize;allocated+=i->allocationSize;if(live>peak)peak=live;}}
 release();errno=saved;return code;
}
void __wrap_radv_FreeMemory(VkDevice d,VkDeviceMemory m,const VkAllocationCallbacks* a){
 if(m){acquire();unsigned n=0;for(;n<4096;n++)if(slots[n].memory==m)break;if(n==4096)++unknown_frees;else{live-=slots[n].bytes;freed+=slots[n].bytes;slots[n].memory=VK_NULL_HANDLE;slots[n].bytes=0;}release();}
 __real_radv_FreeMemory(d,m,a);
}
VkResult __wrap_vk_common_WaitForFences(VkDevice d,uint32_t n,const VkFence* f,VkBool32 all,uint64_t t){uint64_t start=ps4java_mc_now_us();VkResult r=__real_vk_common_WaitForFences(d,n,f,all,t);int saved=errno;atomic_fetch_add(&wait_calls,1);atomic_fetch_add(&wait_us,ps4java_mc_now_us()-start);if(r==VK_TIMEOUT)atomic_fetch_add(&wait_timeouts,1);errno=saved;return r;}
VkResult __wrap_vk_common_QueueSubmit2(VkQueue q,uint32_t n,const VkSubmitInfo2* s,VkFence f){uint64_t start=ps4java_mc_now_us();VkResult r=__real_vk_common_QueueSubmit2(q,n,s,f);int saved=errno;atomic_fetch_add(&submit_calls,1);atomic_fetch_add(&submit_us,ps4java_mc_now_us()-start);errno=saved;return r;}
VkResult __wrap_radv_CreateGraphicsPipelines(VkDevice d,VkPipelineCache c,uint32_t n,const VkGraphicsPipelineCreateInfo* i,const VkAllocationCallbacks* a,VkPipeline* p){uint64_t start=ps4java_mc_now_us();VkResult r=__real_radv_CreateGraphicsPipelines(d,c,n,i,a,p);int saved=errno;atomic_fetch_add(&pipelines,n);atomic_fetch_add(&pipeline_us,ps4java_mc_now_us()-start);errno=saved;return r;}
void ps4java_gpu_budget_json(FILE* f){acquire();fprintf(f,",\"gpuDriverBudget\":{\"vkAllocationLiveBytes\":%llu,\"vkAllocationPeakBytes\":%llu,\"vkAllocatedTotalBytes\":%llu,\"vkFreedTotalBytes\":%llu,\"unknownFrees\":%llu,\"trackingOverflow\":%llu,\"allocationFailures\":%llu,\"fenceWaitCalls\":%llu,\"fenceWaitUs\":%llu,\"fenceTimeouts\":%llu,\"queueSubmitCalls\":%llu,\"queueSubmitCpuWallUs\":%llu,\"graphicsPipelineRequests\":%llu,\"graphicsPipelineCpuWallUs\":%llu,\"gpuBusyPercentAvailable\":false,\"scope\":\"wrapped_RADV_logical_VkAllocations_not_total_resident_GPU_RAM;_overlapping_CPU_call_wall_time_not_GPU_timestamps\"}",(unsigned long long)live,(unsigned long long)peak,(unsigned long long)allocated,(unsigned long long)freed,(unsigned long long)unknown_frees,(unsigned long long)overflow,(unsigned long long)alloc_failures,(unsigned long long)atomic_load(&wait_calls),(unsigned long long)atomic_load(&wait_us),(unsigned long long)atomic_load(&wait_timeouts),(unsigned long long)atomic_load(&submit_calls),(unsigned long long)atomic_load(&submit_us),(unsigned long long)atomic_load(&pipelines),(unsigned long long)atomic_load(&pipeline_us));release();}
