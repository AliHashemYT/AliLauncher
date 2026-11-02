/* Read-only preflight of the pinned public Mesa WSI ABI, never a fallback. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <errno.h>
#include "wsi_layout.h"
extern int32_t sceKernelQueryMemoryProtection(void*,void**,void**,int32_t*);
extern void ps4java_gpu_trace(const char*,int,int);
static int range(uintptr_t address,size_t bytes,int required){
    const uint64_t canary=UINT64_C(0x651b234daa793017);
    struct {uint64_t before;void* start;void* end;int32_t protection;uint32_t padding;uint64_t after;}
        out={canary,NULL,NULL,0,0x213ad661,canary};
    if(address<16384 || !bytes || bytes>UINTPTR_MAX-address)return EINVAL;
    int code=sceKernelQueryMemoryProtection((void*)address,&out.start,&out.end,&out.protection);
    if(out.before!=canary || out.after!=canary || out.padding!=0x213ad661)return EFAULT;
    if(code)return code;
    if((uintptr_t)out.start>address || (uintptr_t)out.end<=address || bytes>(uintptr_t)out.end-address ||
       (out.protection&required)!=required)return EACCES;
    return 0;
}
static int field(uintptr_t base,size_t offset,uintptr_t* result){
    if(offset>UINTPTR_MAX-base)return EOVERFLOW;
    int code=range(base+offset,sizeof(*result),1);if(code)return code;
    memcpy(result,(void*)(base+offset),sizeof(*result));return *result?0:ENOSYS;
}
static int function(uintptr_t base,size_t offset){
    uintptr_t pointer=0;int code=field(base,offset,&pointer);return code?code:range(pointer,1,5);
}
static int mark(const char* name,int code){ps4java_gpu_trace(name,0,code);return code;}
int ps4java_gpu_wsi_preflight(VkDevice device,const VkSwapchainCreateInfoKHR* info,const VkAllocationCallbacks* allocator){
    uintptr_t d=(uintptr_t)device,p=0,wsi=0,iface=0;int code;
    code=range((uintptr_t)info,sizeof(*info),1);if(mark("wsi-guard-create-info",code))return code;
    if(info->sType!=VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR)return mark("wsi-guard-create-info",EINVAL);
    code=field(d,PS4J_WSI_DEVICE_PHYSICAL,&p);if(mark("wsi-guard-device-physical",code))return code;
    code=field(p,PS4J_WSI_PHYSICAL_WSI,&wsi);if(mark("wsi-guard-physical-wsi",code))return code;
    code=range(wsi+PS4J_WSI_FORCE_HEADLESS,1,1);if(mark("wsi-guard-headless-policy",code))return code;
    uint8_t forced=0;memcpy(&forced,(void*)(wsi+PS4J_WSI_FORCE_HEADLESS),1);
    uint32_t platform=PS4J_WSI_HEADLESS_PLATFORM;
    if(!forced){code=range((uintptr_t)info->surface,sizeof(platform),1);if(mark("wsi-guard-surface-platform",code))return code;
        memcpy(&platform,(void*)(uintptr_t)info->surface,sizeof(platform));}
    if(platform!=PS4J_WSI_HEADLESS_PLATFORM)return mark("wsi-guard-surface-platform",ENOTSUP);
    code=field(wsi,PS4J_WSI_WSI_INTERFACES+platform*sizeof(uintptr_t),&iface);if(mark("wsi-guard-interface",code))return code;
    code=function(iface,PS4J_WSI_IFACE_CREATE_SWAPCHAIN);if(mark("wsi-guard-create-swapchain-callback",code))return code;
    if(!allocator){if(PS4J_WSI_DEVICE_ALLOC>UINTPTR_MAX-d)return EOVERFLOW;allocator=(const VkAllocationCallbacks*)(d+PS4J_WSI_DEVICE_ALLOC);}
    code=function((uintptr_t)allocator,PS4J_WSI_ALLOCATOR_ALLOCATION);if(mark("wsi-guard-allocation-callback",code))return code;
    const size_t offsets[]={PS4J_WSI_CREATE_IMAGE,PS4J_WSI_IMAGE_REQUIREMENTS,PS4J_WSI_IMAGE_LAYOUT,
        PS4J_WSI_ALLOCATE_MEMORY,PS4J_WSI_BIND_IMAGE_MEMORY,PS4J_WSI_MAP_MEMORY,PS4J_WSI_UNMAP_MEMORY};
    const char* names[]={"wsi-guard-CreateImage","wsi-guard-GetImageMemoryRequirements","wsi-guard-GetImageSubresourceLayout",
        "wsi-guard-AllocateMemory","wsi-guard-BindImageMemory","wsi-guard-MapMemory","wsi-guard-UnmapMemory"};
    for(unsigned i=0;i<sizeof(offsets)/sizeof(offsets[0]);++i){code=function(wsi,offsets[i]);if(mark(names[i],code))return code;}
    /* WSI callbacks can be valid generic trampolines while the destination
       device slot is missing. Check both layers, including common legacy-to-2
       forwarding used by this pinned Mesa implementation. */
    const size_t targets[]={PS4J_WSI_DEVICE_CREATE_IMAGE,PS4J_WSI_DEVICE_IMAGE_REQUIREMENTS,PS4J_WSI_DEVICE_IMAGE_LAYOUT,
        PS4J_WSI_DEVICE_ALLOCATE_MEMORY,PS4J_WSI_DEVICE_BIND_IMAGE_MEMORY,PS4J_WSI_DEVICE_MAP_MEMORY,PS4J_WSI_DEVICE_UNMAP_MEMORY,
        PS4J_WSI_DEVICE_IMAGE_REQUIREMENTS2,PS4J_WSI_DEVICE_IMAGE_LAYOUT2,PS4J_WSI_DEVICE_BIND_IMAGE_MEMORY2,
        PS4J_WSI_DEVICE_MAP_MEMORY2,PS4J_WSI_DEVICE_UNMAP_MEMORY2};
    const char* slots[]={"wsi-device-CreateImage","wsi-device-GetImageMemoryRequirements","wsi-device-GetImageSubresourceLayout",
        "wsi-device-AllocateMemory","wsi-device-BindImageMemory","wsi-device-MapMemory","wsi-device-UnmapMemory",
        "wsi-device-GetImageMemoryRequirements2","wsi-device-GetImageSubresourceLayout2","wsi-device-BindImageMemory2",
        "wsi-device-MapMemory2","wsi-device-UnmapMemory2"};
    for(unsigned i=0;i<sizeof(targets)/sizeof(targets[0]);++i){code=function(d,targets[i]);if(mark(slots[i],code))return code;}
    return mark("wsi-guard-complete",0);
}
