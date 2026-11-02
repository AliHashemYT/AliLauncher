#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include "wsi_layout.h"
extern int ps4java_gpu_wsi_preflight(VkDevice,const VkSwapchainCreateInfoKHR*,const VkAllocationCallbacks*);
static unsigned char device[PS4J_WSI_DEVICE_BYTES],physical[PS4J_WSI_PHYSICAL_WSI+8],wsi[PS4J_WSI_WSI_BYTES],iface[PS4J_WSI_IFACE_BYTES];
static uint32_t surface;static VkSwapchainCreateInfoKHR info;static VkAllocationCallbacks allocator;
static int checks,cases,mode,queries;static char last[96];
#define CHECK(x) do {++checks;if(!(x))abort();}while(0)
static void code(void){}
static void pointer(void* base,size_t off,uintptr_t p){memcpy((char*)base+off,&p,sizeof(p));}
static int owns(uintptr_t p,void* base,size_t n,void** start,void** end){
    if(p<(uintptr_t)base || p>=(uintptr_t)base+n)return 0;
    *start=base;*end=(void*)((uintptr_t)base+n);return 1;
}
int32_t sceKernelQueryMemoryProtection(void* p,void** start,void** end,int32_t* prot){
    ++queries;if(mode==1)return -13;
    *prot=1;
    if((uintptr_t)p==(uintptr_t)&code){*start=p;*end=(char*)p+1;*prot=mode==4?1:5;}
    else if(!owns((uintptr_t)p,device,sizeof(device),start,end)&&!owns((uintptr_t)p,physical,sizeof(physical),start,end)&&
            !owns((uintptr_t)p,wsi,sizeof(wsi),start,end)&&!owns((uintptr_t)p,iface,sizeof(iface),start,end)&&
            !owns((uintptr_t)p,&surface,sizeof(surface),start,end)&&!owns((uintptr_t)p,&info,sizeof(info),start,end)&&
            !owns((uintptr_t)p,&allocator,sizeof(allocator),start,end))return EFAULT;
    if(mode==2){uint64_t bad=0;memcpy((char*)start-8,&bad,8);}
    if(mode==3)*end=(char*)p+1;
    return 0;
}
void ps4java_gpu_trace(const char* name,int stage,int result){CHECK(stage==0);CHECK(strlen(name)<sizeof(last));strcpy(last,name);(void)result;}
static void reset(void){
    memset(device,0,sizeof(device));memset(physical,0,sizeof(physical));memset(wsi,0,sizeof(wsi));memset(iface,0,sizeof(iface));
    memset(&info,0,sizeof(info));memset(&allocator,0,sizeof(allocator));mode=queries=0;surface=PS4J_WSI_HEADLESS_PLATFORM;
    info.sType=VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR;info.surface=(VkSurfaceKHR)(uintptr_t)&surface;
    pointer(device,PS4J_WSI_DEVICE_PHYSICAL,(uintptr_t)physical);pointer(physical,PS4J_WSI_PHYSICAL_WSI,(uintptr_t)wsi);
    pointer(wsi,PS4J_WSI_WSI_INTERFACES+surface*sizeof(uintptr_t),(uintptr_t)iface);
    pointer(iface,PS4J_WSI_IFACE_CREATE_SWAPCHAIN,(uintptr_t)&code);
    pointer(device,PS4J_WSI_DEVICE_ALLOC+PS4J_WSI_ALLOCATOR_ALLOCATION,(uintptr_t)&code);
    pointer(&allocator,PS4J_WSI_ALLOCATOR_ALLOCATION,(uintptr_t)&code);
    const size_t fields[]={PS4J_WSI_CREATE_IMAGE,PS4J_WSI_IMAGE_REQUIREMENTS,PS4J_WSI_IMAGE_LAYOUT,PS4J_WSI_ALLOCATE_MEMORY,PS4J_WSI_BIND_IMAGE_MEMORY,PS4J_WSI_MAP_MEMORY,PS4J_WSI_UNMAP_MEMORY};
    for(unsigned i=0;i<7;++i)pointer(wsi,fields[i],(uintptr_t)&code);
    const size_t targets[]={PS4J_WSI_DEVICE_CREATE_IMAGE,PS4J_WSI_DEVICE_IMAGE_REQUIREMENTS,PS4J_WSI_DEVICE_IMAGE_LAYOUT,
        PS4J_WSI_DEVICE_ALLOCATE_MEMORY,PS4J_WSI_DEVICE_BIND_IMAGE_MEMORY,PS4J_WSI_DEVICE_MAP_MEMORY,PS4J_WSI_DEVICE_UNMAP_MEMORY,
        PS4J_WSI_DEVICE_IMAGE_REQUIREMENTS2,PS4J_WSI_DEVICE_IMAGE_LAYOUT2,PS4J_WSI_DEVICE_BIND_IMAGE_MEMORY2,
        PS4J_WSI_DEVICE_MAP_MEMORY2,PS4J_WSI_DEVICE_UNMAP_MEMORY2};
    for(unsigned i=0;i<12;++i)pointer(device,targets[i],(uintptr_t)&code);
}
static void result(int expected,const char* marker,const VkAllocationCallbacks* a){
    ++cases;CHECK(ps4java_gpu_wsi_preflight((VkDevice)device,&info,a)==expected);CHECK(strcmp(last,marker)==0);
}
int main(void){
    reset();result(0,"wsi-guard-complete",NULL);reset();result(0,"wsi-guard-complete",&allocator);
    reset();pointer(device,PS4J_WSI_DEVICE_PHYSICAL,0);result(ENOSYS,"wsi-guard-device-physical",NULL);
    reset();pointer(physical,PS4J_WSI_PHYSICAL_WSI,0);result(ENOSYS,"wsi-guard-physical-wsi",NULL);
    reset();surface=8;result(ENOTSUP,"wsi-guard-surface-platform",NULL);
    reset();pointer(wsi,PS4J_WSI_WSI_INTERFACES+surface*sizeof(uintptr_t),0);result(ENOSYS,"wsi-guard-interface",NULL);
    reset();pointer(iface,PS4J_WSI_IFACE_CREATE_SWAPCHAIN,0);result(ENOSYS,"wsi-guard-create-swapchain-callback",NULL);
    reset();mode=4;result(EACCES,"wsi-guard-create-swapchain-callback",NULL);
    reset();pointer(&allocator,PS4J_WSI_ALLOCATOR_ALLOCATION,0);result(ENOSYS,"wsi-guard-allocation-callback",&allocator);
    const size_t offsets[]={PS4J_WSI_CREATE_IMAGE,PS4J_WSI_IMAGE_REQUIREMENTS,PS4J_WSI_IMAGE_LAYOUT,PS4J_WSI_ALLOCATE_MEMORY,PS4J_WSI_BIND_IMAGE_MEMORY,PS4J_WSI_MAP_MEMORY,PS4J_WSI_UNMAP_MEMORY};
    const char* names[]={"wsi-guard-CreateImage","wsi-guard-GetImageMemoryRequirements","wsi-guard-GetImageSubresourceLayout","wsi-guard-AllocateMemory","wsi-guard-BindImageMemory","wsi-guard-MapMemory","wsi-guard-UnmapMemory"};
    for(unsigned i=0;i<7;++i){reset();pointer(wsi,offsets[i],0);result(ENOSYS,names[i],NULL);}
    reset();mode=1;result(-13,"wsi-guard-create-info",NULL);
    reset();mode=2;result(EFAULT,"wsi-guard-create-info",NULL);
    reset();mode=3;result(EACCES,"wsi-guard-create-info",NULL);
    reset();pointer(device,PS4J_WSI_DEVICE_PHYSICAL,UINTPTR_MAX);result(EOVERFLOW,"wsi-guard-physical-wsi",NULL);
    reset();pointer(wsi,PS4J_WSI_MAP_MEMORY,(uintptr_t)0x171717);result(EFAULT,"wsi-guard-MapMemory",NULL);
    const size_t targets[]={PS4J_WSI_DEVICE_CREATE_IMAGE,PS4J_WSI_DEVICE_IMAGE_REQUIREMENTS,PS4J_WSI_DEVICE_IMAGE_LAYOUT,
        PS4J_WSI_DEVICE_ALLOCATE_MEMORY,PS4J_WSI_DEVICE_BIND_IMAGE_MEMORY,PS4J_WSI_DEVICE_MAP_MEMORY,PS4J_WSI_DEVICE_UNMAP_MEMORY,
        PS4J_WSI_DEVICE_IMAGE_REQUIREMENTS2,PS4J_WSI_DEVICE_IMAGE_LAYOUT2,PS4J_WSI_DEVICE_BIND_IMAGE_MEMORY2,
        PS4J_WSI_DEVICE_MAP_MEMORY2,PS4J_WSI_DEVICE_UNMAP_MEMORY2};
    const char* names2[]={"wsi-device-CreateImage","wsi-device-GetImageMemoryRequirements","wsi-device-GetImageSubresourceLayout",
        "wsi-device-AllocateMemory","wsi-device-BindImageMemory","wsi-device-MapMemory","wsi-device-UnmapMemory",
        "wsi-device-GetImageMemoryRequirements2","wsi-device-GetImageSubresourceLayout2","wsi-device-BindImageMemory2",
        "wsi-device-MapMemory2","wsi-device-UnmapMemory2"};
    for(unsigned i=0;i<12;++i){reset();pointer(device,targets[i],0);result(ENOSYS,names2[i],NULL);}
    printf("{\"status\":\"passed_actual_wsi_preflight_reference\",\"cases\":%d,\"checks\":%d,\"consoleTested\":false}\n",cases,checks);return 0;
}
